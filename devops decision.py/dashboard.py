import json
from typing import Any, Dict, List

import pandas as pd
import requests
import streamlit as st

API_BASE = st.sidebar.text_input("Decision API URL", value="http://127.0.0.1:8000")
st.set_page_config(page_title="Pravah Advanced Dashboard", page_icon="🧠", layout="wide")


def _fetch(path: str) -> Any:
    try:
        return requests.get(f"{API_BASE}{path}", timeout=5).json()
    except Exception:
        return None


def _post(path: str, payload: Dict[str, Any]) -> Any:
    try:
        return requests.post(f"{API_BASE}{path}", json=payload, timeout=5).json()
    except Exception:
        return None


def overview() -> None:
    st.header("Overview")
    data = _fetch("/dashboard/overview") or {}
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Applications", data.get("active_applications", 0))
    c2.metric("Decision Count", data.get("decision_count", 0))
    c3.metric("Verified Actions", data.get("verified_actions", 0))
    c4.metric("Failed Actions", data.get("failed_actions", 0))
    st.caption(f"Freeze active: {data.get('freeze_active', False)}")


def live_decision_injector() -> None:
    st.header("Runtime Injection")
    app_id = st.text_input("App ID", value="checkout")
    env = st.selectbox("Environment", ["dev", "stage", "prod"])
    col1, col2, col3 = st.columns(3)
    cpu = col1.slider("CPU Usage", 0, 100, 72)
    memory = col2.slider("Memory Usage", 0, 100, 65)
    health = col3.slider("Health Score", 0, 100, 74)
    col4, col5, col6 = st.columns(3)
    error_rate = col4.slider("Error Rate", 0, 30, 9)
    latency = col5.slider("Latency ms", 0, 1000, 440)
    replicas = col6.slider("Replicas", 1, 10, 2)

    payload = {
        "app_id": app_id,
        "environment": env,
        "timestamp": pd.Timestamp.utcnow().isoformat(),
        "telemetry": {
            "cpu_usage": cpu,
            "memory_usage": memory,
            "health_score": health,
            "error_rate": error_rate,
            "latency_ms": latency,
            "replicas": replicas,
        },
    }

    if st.button("Process Runtime", type="primary"):
        result = _post("/runtime/process", payload)
        st.json(result or {"error": "API unavailable"})


def app_grid() -> None:
    st.header("Application Grid")
    rows: List[Dict[str, Any]] = _fetch("/dashboard/apps") or []
    if not rows:
        st.info("No app data yet.")
        return
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True)


def decision_timeline() -> None:
    st.header("Decision Timeline")
    rows = _fetch("/dashboard/decisions/live") or []
    if not rows:
        st.info("No decision timeline available.")
        return
    st.dataframe(pd.DataFrame(rows), use_container_width=True)


def autonomy_panel() -> None:
    st.header("Autonomy Controls")
    status = _fetch("/autonomy/status") or {}
    st.json(status)
    col1, col2 = st.columns(2)
    if col1.button("Emergency Freeze"):
        out = requests.post(f"{API_BASE}/autonomy/freeze", params={"reason": "manual_dashboard_freeze"}).json()
        st.success(json.dumps(out))
    if col2.button("Unfreeze"):
        out = requests.post(f"{API_BASE}/autonomy/unfreeze").json()
        st.success(json.dumps(out))


def main() -> None:
    st.title("Pravah Advanced Unified Dashboard")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Overview", "Runtime Injector", "App Grid", "Decision Timeline", "Autonomy"]
    )
    with tab1:
        overview()
    with tab2:
        live_decision_injector()
    with tab3:
        app_grid()
    with tab4:
        decision_timeline()
    with tab5:
        autonomy_panel()


if __name__ == "__main__":
    main()