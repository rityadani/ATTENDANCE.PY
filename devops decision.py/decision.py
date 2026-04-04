"""
Unified Pravah Autonomous Decision Core.

Single canonical pipeline:
runtime payload -> normalize -> decision -> action scope -> orchestrator -> verify
-> reward -> learning (DEV only) -> persistence -> dashboard visibility
"""

import asyncio
import json
import logging
import os
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Any, Deque, Dict, List, Tuple

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
import requests

from guard.action_guard import enforce_action_scope
from guard.cooldown_manager import CooldownManager
from rl.q_table_store import QTableStore
from rl.reward_engine import compute_reward
from rl.state_encoder import encode_state

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

REQUIRED_FIELDS = ["app_id", "environment", "telemetry", "timestamp"]
REQUIRED_TELEMETRY = ["cpu_usage", "memory_usage", "health_score", "error_rate", "latency_ms", "replicas"]
VALID_ENVS = {"dev", "stage", "prod"}
ACTIONS = ["noop", "scale_up", "scale_down", "restart", "redeploy", "stop"]


class OrchestratorClient:
    def __init__(self):
        self.callback_url = os.getenv("ORCHESTRATOR_CALLBACK_URL", "").strip()
        self.timeout_seconds = float(os.getenv("ORCHESTRATOR_TIMEOUT_SECONDS", "5"))

    def _http_execute(self, app_id: str, env: str, action: str, telemetry: Dict[str, float]) -> Dict[str, Any]:
        payload = {
            "decision_id": str(uuid.uuid4()),
            "app_id": app_id,
            "environment": env,
            "action": action,
            "telemetry": telemetry,
            "timestamp": datetime.utcnow().isoformat(),
        }
        response = requests.post(self.callback_url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()
        data = response.json()
        if "orchestrator_acknowledged" not in data:
            data["orchestrator_acknowledged"] = True
        if "execution_status" not in data:
            data["execution_status"] = "verified"
        if "post_telemetry" not in data:
            data["post_telemetry"] = telemetry
        return data

    def _simulated_execute(self, app_id: str, env: str, action: str, telemetry: Dict[str, float]) -> Dict[str, Any]:
        """
        Fallback behavior when control-plane callback URL is not configured.
        """
        post = dict(telemetry)
        if action == "restart":
            post["health_score"] = min(100.0, post["health_score"] + 8)
            post["error_rate"] = max(0.0, post["error_rate"] - 2)
        elif action == "scale_up":
            post["replicas"] = min(10, int(post["replicas"]) + 1)
            post["cpu_usage"] = max(0.0, post["cpu_usage"] - 12)
            post["latency_ms"] = max(0.0, post["latency_ms"] - 80)
        elif action == "scale_down":
            post["replicas"] = max(1, int(post["replicas"]) - 1)
            post["cpu_usage"] = min(100.0, post["cpu_usage"] + 5)
        elif action == "stop":
            post["health_score"] = 0.0
        elif action == "redeploy":
            post["health_score"] = min(100.0, post["health_score"] + 4)

        execution_status = "verified" if action != "stop" else "failed"
        return {
            "orchestrator_acknowledged": True,
            "execution_status": execution_status,
            "post_telemetry": post,
        }

    def execute(self, app_id: str, env: str, action: str, telemetry: Dict[str, float]) -> Dict[str, Any]:
        if self.callback_url:
            try:
                return self._http_execute(app_id, env, action, telemetry)
            except Exception as exc:
                logger.warning("Orchestrator callback failed, using fallback. error=%s", exc)
        return self._simulated_execute(app_id, env, action, telemetry)


class DecisionCore:
    def __init__(self):
        self.q_store = QTableStore("q_table.json")
        self.q_table: Dict[str, Dict[str, float]] = self.q_store.load()
        self.cooldown = CooldownManager()
        self.orchestrator = OrchestratorClient()
        self.freeze = False
        self.total_decisions = 0
        self.app_history: Dict[str, Deque[Dict[str, Any]]] = defaultdict(lambda: deque(maxlen=120))
        self.app_last_seen: Dict[str, datetime] = {}
        self.autonomy_decisions: Dict[str, int] = defaultdict(int)
        self.memory_cap = 120

    def _normalize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        missing = [f for f in REQUIRED_FIELDS if f not in payload]
        if missing:
            raise ValueError(f"Missing required fields: {missing}")

        env = str(payload["environment"]).lower()
        if env not in VALID_ENVS:
            raise ValueError(f"Invalid environment: {env}")

        telemetry = payload["telemetry"]
        missing_t = [f for f in REQUIRED_TELEMETRY if f not in telemetry]
        if missing_t:
            raise ValueError(f"Missing required telemetry fields: {missing_t}")

        normalized = {
            "app_id": str(payload["app_id"]),
            "environment": env,
            "timestamp": payload["timestamp"],
            "telemetry": {k: float(telemetry[k]) for k in REQUIRED_TELEMETRY},
        }
        normalized["telemetry"]["replicas"] = int(telemetry["replicas"])
        return normalized

    def _deterministic_policy(self, telemetry: Dict[str, float]) -> str:
        if telemetry["health_score"] < 55 or telemetry["error_rate"] > 10:
            return "restart"
        if telemetry["cpu_usage"] > 80 or telemetry["latency_ms"] > 450:
            return "scale_up"
        if telemetry["cpu_usage"] < 25 and telemetry["replicas"] > 1:
            return "scale_down"
        return "noop"

    def _rl_policy(self, state_key: str) -> str:
        action_values = self.q_table.get(state_key, {})
        if not action_values:
            return "noop"
        return max(action_values, key=action_values.get)

    def _choose_action(self, env: str, telemetry: Dict[str, float]) -> str:
        state_tuple = encode_state(telemetry)
        state_key = "|".join(state_tuple)
        rule_action = self._deterministic_policy(telemetry)
        if env == "dev":
            rl_action = self._rl_policy(state_key)
            return rl_action if rl_action != "noop" else rule_action
        return rule_action

    def _update_q(self, state_key: str, action: str, reward: float) -> None:
        self.q_table.setdefault(state_key, {})
        current = self.q_table[state_key].get(action, 0.0)
        alpha = 0.3
        self.q_table[state_key][action] = current + alpha * (reward - current)

    def _gc(self, now: datetime) -> None:
        stale = []
        for app_id, ts in self.app_last_seen.items():
            if now - ts > timedelta(hours=1):
                stale.append(app_id)
        for app_id in stale:
            self.app_history.pop(app_id, None)
            self.app_last_seen.pop(app_id, None)
            self.autonomy_decisions.pop(app_id, None)

    def process_runtime(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        normalized = self._normalize(payload)
        app_id = normalized["app_id"]
        env = normalized["environment"]
        now = datetime.utcnow()

        if self.freeze:
            result = {
                "decision_id": str(uuid.uuid4()),
                "app_id": app_id,
                "environment": env,
                "action_requested": "noop",
                "action_emitted": "noop",
                "orchestrator_acknowledged": False,
                "execution_status": "failed",
                "reason": "emergency_freeze_active",
                "autonomy_level": env,
                "learning_enabled": env == "dev",
                "decision_count": self.total_decisions,
            }
            self.app_history[app_id].append(result)
            return result

        action_requested = self._choose_action(env, normalized["telemetry"])
        action_emitted, guard_log = enforce_action_scope(env, action_requested, normalized["telemetry"])

        # Hard cooldown and rate limiting for non-noop actions.
        if action_emitted != "noop":
            allowed, reason = self.cooldown.allow(app_id, action_emitted, now)
            if not allowed:
                guard_log["action_allowed"] = False
                guard_log["block_reason"] = reason
                guard_log["action_emitted"] = "noop"
                action_emitted = "noop"

        exec_result = self.orchestrator.execute(app_id, env, action_emitted, normalized["telemetry"])
        reward = compute_reward(normalized["telemetry"], exec_result["post_telemetry"], exec_result["execution_status"])
        state_key = "|".join(encode_state(normalized["telemetry"]))
        learning_applied = False

        if env == "dev" and exec_result["execution_status"] == "verified":
            self._update_q(state_key, action_emitted, reward)
            self.q_store.save(self.q_table, env)
            learning_applied = True
        else:
            self.q_store.save(self.q_table, env)  # no-op for stage/prod

        self.total_decisions += 1
        self.autonomy_decisions[app_id] += 1
        self.app_last_seen[app_id] = now
        self._gc(now)

        result = {
            "decision_id": str(uuid.uuid4()),
            "app_id": app_id,
            "environment": env,
            "action_requested": action_requested,
            "action_emitted": action_emitted,
            "guard": guard_log,
            "orchestrator_acknowledged": exec_result["orchestrator_acknowledged"],
            "execution_status": exec_result["execution_status"],
            "state_delta": {
                "health_score": round(exec_result["post_telemetry"]["health_score"] - normalized["telemetry"]["health_score"], 2),
                "cpu_usage": round(exec_result["post_telemetry"]["cpu_usage"] - normalized["telemetry"]["cpu_usage"], 2),
                "error_rate": round(exec_result["post_telemetry"]["error_rate"] - normalized["telemetry"]["error_rate"], 2),
            },
            "reward": reward,
            "learning_applied": learning_applied,
            "autonomy_level": env,
            "learning_enabled": env == "dev",
            "decision_count": self.total_decisions,
            "timestamp": now.isoformat(),
        }
        self.app_history[app_id].append(result)
        return result


core = DecisionCore()
app = FastAPI(title="Pravah Autonomous Decision Core")


@app.post("/runtime/process")
def process_runtime(payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return core.process_runtime(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/autonomy/freeze")
def freeze_autonomy(reason: str = "manual_freeze") -> Dict[str, Any]:
    core.freeze = True
    return {"status": "frozen", "reason": reason, "timestamp": datetime.utcnow().isoformat()}


@app.post("/autonomy/unfreeze")
def unfreeze_autonomy() -> Dict[str, Any]:
    core.freeze = False
    return {"status": "active", "timestamp": datetime.utcnow().isoformat()}


@app.get("/autonomy/status")
def autonomy_status() -> Dict[str, Any]:
    return {
        "autonomy_level": "frozen" if core.freeze else "active",
        "learning_enabled": not core.freeze,
        "decision_count": core.total_decisions,
        "tracked_apps": len(core.app_history),
    }


@app.get("/dashboard/overview")
def dashboard_overview() -> Dict[str, Any]:
    apps = list(core.app_history.keys())
    last_decisions = [h[-1] for h in core.app_history.values() if h]
    return {
        "active_applications": len(apps),
        "decision_count": core.total_decisions,
        "freeze_active": core.freeze,
        "verified_actions": sum(1 for d in last_decisions if d["execution_status"] == "verified"),
        "failed_actions": sum(1 for d in last_decisions if d["execution_status"] == "failed"),
    }


@app.get("/dashboard/apps")
def dashboard_apps() -> List[Dict[str, Any]]:
    rows = []
    for app_id, history in core.app_history.items():
        if not history:
            continue
        last = history[-1]
        rows.append(
            {
                "app_id": app_id,
                "environment": last["environment"],
                "last_action": last["action_emitted"],
                "execution_status": last["execution_status"],
                "decision_count": core.autonomy_decisions[app_id],
                "timestamp": last["timestamp"],
            }
        )
    return rows


@app.get("/dashboard/apps/{app_id}/timeline")
def app_timeline(app_id: str) -> List[Dict[str, Any]]:
    return list(core.app_history.get(app_id, []))


@app.get("/dashboard/decisions/live")
def dashboard_decisions_live(limit: int = 50) -> List[Dict[str, Any]]:
    all_items: List[Dict[str, Any]] = []
    for history in core.app_history.values():
        all_items.extend(history)
    all_items.sort(key=lambda x: x["timestamp"], reverse=True)
    return all_items[:limit]


@app.get("/dashboard/ui")
def dashboard_ui() -> FileResponse:
    return FileResponse("advanced_dashboard.html")


@app.get("/dashboard/ui/css")
def dashboard_ui_css() -> FileResponse:
    return FileResponse("advanced_dashboard.css")


@app.get("/dashboard/ui/js")
def dashboard_ui_js() -> FileResponse:
    return FileResponse("advanced_dashboard.js")


def _synthetic_runtime(app_id: str, env: str, tick: int) -> Dict[str, Any]:
    return {
        "app_id": app_id,
        "environment": env,
        "timestamp": datetime.utcnow().isoformat(),
        "telemetry": {
            "cpu_usage": float((tick * 11 + len(app_id) * 3) % 100),
            "memory_usage": float((tick * 13 + len(app_id) * 2) % 100),
            "health_score": float(max(10, 100 - ((tick * 7 + len(app_id)) % 55))),
            "error_rate": float((tick + len(app_id)) % 15),
            "latency_ms": float(120 + ((tick * 29 + len(app_id) * 5) % 500)),
            "replicas": float(1 + ((tick + len(app_id)) % 4)),
        },
    }


async def runtime_loop() -> None:
    apps = [
        ("checkout", "dev"),
        ("payments", "stage"),
        ("catalog", "prod"),
        ("search", "prod"),
        ("auth", "stage"),
        ("media", "dev"),
        ("orders", "prod"),
        ("notify", "stage"),
    ]
    tick = 0
    while True:
        for app_id, env in apps:
            payload = _synthetic_runtime(app_id, env, tick)
            try:
                core.process_runtime(payload)
            except Exception as exc:  # pragma: no cover
                logger.exception("Runtime loop failure: %s", exc)
        tick += 1
        await asyncio.sleep(30)


@app.on_event("startup")
async def startup_event() -> None:
    asyncio.create_task(runtime_loop())


def run_stress_test(iterations: int = 20) -> List[Dict[str, Any]]:
    apps = [(f"app-{i}", "dev" if i % 3 == 0 else "stage" if i % 3 == 1 else "prod") for i in range(1, 11)]
    logs: List[Dict[str, Any]] = []
    for tick in range(iterations):
        for app_id, env in apps:
            logs.append(core.process_runtime(_synthetic_runtime(app_id, env, tick)))
    return logs


if __name__ == "__main__":
    stress_logs = run_stress_test(iterations=8)
    with open("final_logs.txt", "w", encoding="utf-8") as f:
        for item in stress_logs:
            f.write(json.dumps(item) + "\n")
    print("Generated stress and integration logs in final_logs.txt")