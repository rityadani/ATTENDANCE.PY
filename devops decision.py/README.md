# Pravah Autonomous Decision Core

This folder now contains the unified decision brain integrated with a single canonical control loop:

`Observe -> Decide -> Enforce -> Execute -> Verify -> Reward -> Learn (DEV) -> Persist -> Display`

## What was hardened

- Single runtime entrypoint: `process_runtime(payload)` in `decision.py`
- Canonical required payload and telemetry validation
- Hard action scope enforcement via `guard/action_guard.py`
- Cooldown + rate limiting via `guard/cooldown_manager.py`
- Deterministic state encoding via `rl/state_encoder.py`
- Automated reward engine via `rl/reward_engine.py`
- Q-table persistence via `rl/q_table_store.py`
- DEV-only learning, STAGE/PROD read-only behavior
- Dashboard wired to live FastAPI endpoints (no simulated dashboard loop)

## Runtime contract (required fields)

Payload fields:
- `app_id`
- `environment` (`dev|stage|prod`)
- `timestamp`
- `telemetry`

Telemetry fields:
- `cpu_usage`
- `memory_usage`
- `health_score`
- `error_rate`
- `latency_ms`
- `replicas`

## Environment gates

- `DEV`: decisions + learning + Q-table write
- `STAGE`: decisions only + reward logs (no learning write)
- `PROD`: frozen learning + strict destructive-action blocking

Blocked in `PROD`:
- `stop`
- `redeploy`
- out-of-bounds scaling

## API endpoints

- `POST /runtime/process`
- `POST /autonomy/freeze`
- `POST /autonomy/unfreeze`
- `GET /autonomy/status`
- `GET /dashboard/overview`
- `GET /dashboard/apps`
- `GET /dashboard/apps/{app_id}/timeline`
- `GET /dashboard/decisions/live`

## Quick start

```bash
pip install -r requirements.txt
uvicorn decision:app --reload --port 8000
```

In another terminal:

```bash
streamlit run dashboard.py
```

Or open HTML/CSS/JS advanced dashboard served by FastAPI:

```text
http://127.0.0.1:8000/dashboard/ui
```

To wire real control-plane execution:

```bash
set ORCHESTRATOR_CALLBACK_URL=http://<shivam-control-plane>/decision/callback
set ORCHESTRATOR_TIMEOUT_SECONDS=5
uvicorn decision:app --reload --port 8000
```

## Stress and integration logs

Run:

```bash
python decision.py
```

This generates:
- `final_logs.txt` (multi-app stress + decision pipeline logs)
- `q_table.json` (persisted DEV learning values)

## 60-minute stability run

Run:

```bash
python stability_runner.py
```

This creates:
- `stability_60min.log` with cycle logs and final summary