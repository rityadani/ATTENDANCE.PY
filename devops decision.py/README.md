# RL Decision Layer - Universal DevOps Runtime Intelligence

## Overview
This RL Decision Layer provides conservative, rule-based decisions for DevOps automation. It is designed for production safety with strict boundaries and no learning capabilities.

## Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Run the decision layer
python decision.py

# Launch the advanced dashboard
streamlit run dashboard.py
```

## Dashboard Features
The advanced dashboard provides:
- **Interactive Decision Maker**: Input runtime signals and see live decisions
- **Environment Scopes**: Visual matrix of allowed actions per environment
- **Signal Requirements**: Clear breakdown of required vs optional signals
- **Logs & Metrics**: Real-time monitoring of system behavior and safety metrics
- **Examples**: Before/after behavior demonstrations
- **Safety Status**: Production readiness indicators

### Dashboard Screenshots
- Overview page with system metrics and architecture diagram
- Interactive decision maker with real-time feedback
- Environment scope matrix with visual heatmaps
- Safety metrics and downgrade tracking

## Files
- `decision.py`: Core RL decision logic
- `dashboard.py`: Advanced Streamlit dashboard
- `README.md`: Documentation and usage
- `examples.json`: Test cases and examples
- `requirements.txt`: Python dependencies
- `run_dashboard.bat`: Windows launcher script
- `final_logs.txt`: System logs and test outputs

## RL Action Scope Guarantees
The RL layer enforces strict action boundaries per environment:

- **dev**: noop, scale_up, scale_down, restart
- **stage**: noop, scale_up, scale_down
- **prod**: noop, restart

Any decision that would violate these scopes is automatically downgraded to NOOP with logging.

## No Learning Disclaimer
This RL layer is **decision-only** with **no learning occurs in demo**. The reward loop is explicitly disabled. All decisions are deterministic and rule-based.

## Known Limitations & Why They Are Safe
**Known Risk**: False positives from error thresholds (e.g., temporary error spikes).

**Safety Protections**:
- Orchestrator enforces final execution safety
- Prod guards prevent unsafe actions
- NOOP downgrades ensure conservative behavior
- Required signal validation prevents decisions on insufficient data

## Final Readiness Note
The RL Decision Layer is now aligned with runtime reality, enforces strict production-safe boundaries, and is ready for live demo integration. All corrections implemented:
- ✅ Action scope enforcement with NOOP downgrades
- ✅ Required vs optional signal handling
- ✅ Disabled reward loop and learning claims
- ✅ Conservative behavior with explicit safety measures

## Usage
```python
from decision import RLDecisionLayer

rl = RLDecisionLayer()
decision = rl.make_decision({
    'app': 'web',
    'env': 'prod',
    'state': 'critical'
})
print(decision)  # {'action': 'restart', 'reason': '...', ...}
```

## Signal Requirements
- **REQUIRED**: app, env, state (NOOP if missing)
- **OPTIONAL**: latency_ms, errors_last_min (conservative defaults if missing)