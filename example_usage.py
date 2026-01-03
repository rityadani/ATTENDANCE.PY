# example_usage.py - Demonstrates safety guard in action

from rl_decision_layer import RLDecisionLayer
import logging

# Setup logging to see safety violations
logging.basicConfig(level=logging.INFO)

rl = RLDecisionLayer()

# Example 1: Unsafe action in prod gets downgraded
print("=== Example 1: Unsafe Action in Prod ===")
unsafe_spec = {
    "app_id": "critical-app",
    "env": "prod",
    "action": {"type": "scale_up"}  # Not allowed in prod
}

try:
    result = rl.process_action_request(unsafe_spec)
    print(f"Result: {result['action']['type']}")  # Will be 'noop'
except Exception as e:
    print(f"Error: {e}")

# Example 2: Too many actions in cycle
print("\n=== Example 2: Rate Limiting ===")
safe_spec = {
    "app_id": "test-app", 
    "env": "prod",
    "action": {"type": "noop"}
}

# First two should work (prod limit is 2)
for i in range(3):
    try:
        result = rl.process_action_request(safe_spec)
        print(f"Action {i+1}: {result['action']['type']}")
    except Exception as e:
        print(f"Action {i+1} blocked: {e}")

# Example 3: Record rewards for learning
print("\n=== Example 3: Reward Calculation ===")
action_results = [
    {"app_id": "app1", "action_type": "restart", "success": True, "latency_ms": 50},
    {"app_id": "app2", "action_type": "scale_up", "success": True, "latency_ms": 300, "partial_recovery": True},
    {"app_id": "app1", "action_type": "restart", "success": True, "latency_ms": 60}  # Repeated action
]

for result in action_results:
    reward = rl.record_action_result(result)
    print(f"Action: {result['action_type']}, Reward: {reward:.2f}")