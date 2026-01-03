# Universal RL Decision Layer

## Production Safety Guarantees

This RL decision layer provides the following safety guarantees for production deployment:

### Input Validation
- **Contract Enforcement**: All incoming specs are validated against required schema
- **Type Safety**: Field types are strictly enforced (app_id: str, env: str, action: dict)
- **Environment Constraints**: Only allowed environments (dev, staging, prod) are accepted
- **Action Validation**: Only whitelisted action types are permitted

### Safety Constraints
- **Rate Limiting**: Maximum actions per cycle enforced (prod: 2, staging: 4, dev: 5)
- **Environment Restrictions**: Production environment limited to safe actions only (noop, restart)
- **Automatic Fallback**: Unsafe actions are automatically downgraded to noop
- **Cycle Reset**: Action counters reset every 10 minutes

### Error Handling
- **Graceful Degradation**: Invalid specs are rejected with clear error messages
- **Logging**: All validation failures and safety violations are logged
- **No Silent Failures**: All errors are explicitly raised or logged

### Learning Safety
- **Reward Normalization**: All rewards clamped to [-1, 1] range
- **Repeated Action Decay**: Prevents action loops through penalty scaling
- **Latency Awareness**: Rewards consider response time quality

## What This Layer Explicitly Does NOT Do

- **Infrastructure Management**: Does not directly execute actions on infrastructure
- **State Persistence**: Does not maintain long-term state or checkpoints  
- **Multi-App Coordination**: Does not coordinate actions across multiple applications
- **Resource Allocation**: Does not manage compute, memory, or network resources
- **Monitoring Integration**: Does not directly integrate with monitoring systems
- **Rollback Management**: Does not handle rollback or recovery procedures

## Integration Points

- **Input**: Receives validated app specs from orchestration layer
- **Output**: Returns safe, validated action specs or fallback actions
- **Feedback**: Accepts action results for reward calculation and learning

## Usage

```python
from rl_decision_layer import RLDecisionLayer

rl = RLDecisionLayer()

# Process action request
spec = {
    "app_id": "my-app",
    "env": "prod", 
    "action": {"type": "restart"}
}

safe_spec = rl.process_action_request(spec)

# Record result for learning
result = {
    "app_id": "my-app",
    "action_type": "restart",
    "success": True,
    "latency_ms": 150,
    "partial_recovery": False
}

reward = rl.record_action_result(result)
```