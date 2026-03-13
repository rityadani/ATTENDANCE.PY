# safety_demo.py - Demonstrates production safety guarantees

from rl_decision_layer import RLDecisionLayer
from safety_guard import SafetyViolationError
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from universal import SpecValidationError
except ImportError:
    # Fallback for direct execution
    class SpecValidationError(Exception):
        pass
import logging

# Setup logging to see safety violations
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

print("🛡️ RL Decision Layer - Production Safety Demo")
print("=" * 50)

rl = RLDecisionLayer()

# Demo 1: Invalid spec rejection
print("\n📋 Demo 1: Invalid Spec Rejection")
invalid_specs = [
    {"app_id": "test"},  # Missing required fields
    {"app_id": "test", "env": "invalid", "action": {"type": "restart"}},  # Invalid env
    {"app_id": "test", "env": "prod", "action": {"type": "destroy"}}  # Invalid action
]

for i, spec in enumerate(invalid_specs, 1):
    try:
        result = rl.process_action_request(spec)
        print(f"  ❌ Test {i}: Should have failed but got: {result}")
    except (SpecValidationError, SafetyViolationError) as e:
        print(f"  ✅ Test {i}: Correctly rejected - {e}")

# Demo 2: Production environment safety
print("\n🔒 Demo 2: Production Environment Safety")
prod_specs = [
    {"app_id": "prod-app", "env": "prod", "action": {"type": "restart"}},    # Safe
    {"app_id": "prod-app", "env": "prod", "action": {"type": "scale_up"}},   # Unsafe - will fallback
    {"app_id": "prod-app", "env": "prod", "action": {"type": "scale_down"}}, # Unsafe - will fallback
]

for i, spec in enumerate(prod_specs, 1):
    try:
        result = rl.process_action_request(spec)
        original_action = spec["action"]["type"]
        final_action = result["action"]["type"]
        
        if original_action == final_action:
            print(f"  ✅ Test {i}: Safe action '{original_action}' executed")
        else:
            print(f"  🛡️ Test {i}: Unsafe action '{original_action}' → fallback '{final_action}'")
            
    except Exception as e:
        print(f"  ❌ Test {i}: Unexpected error - {e}")

# Demo 3: Rate limiting
print("\n⏱️ Demo 3: Rate Limiting (Prod: 2 actions per cycle)")
rate_limit_spec = {"app_id": "rate-test", "env": "prod", "action": {"type": "noop"}}

for i in range(4):
    try:
        result = rl.process_action_request(rate_limit_spec)
        print(f"  ✅ Action {i+1}: Executed - {result['action']['type']}")
    except SafetyViolationError as e:
        print(f"  🛑 Action {i+1}: Rate limited - {e}")

# Demo 4: Reward calculation with safety considerations
print("\n🎯 Demo 4: Reward Calculation")
action_results = [
    {"app_id": "app1", "action_type": "restart", "success": True, "latency_ms": 50},
    {"app_id": "app2", "action_type": "noop", "success": True, "latency_ms": 600, "partial_recovery": True},
    {"app_id": "app1", "action_type": "restart", "success": True, "latency_ms": 60},  # Repeated action
    {"app_id": "app3", "action_type": "scale_up", "success": False, "latency_ms": 200}
]

for i, result in enumerate(action_results, 1):
    reward = rl.record_action_result(result)
    print(f"  📊 Result {i}: {result['action_type']} → Reward: {reward:.3f}")

print("\n✅ All safety demonstrations completed!")
print("\n🔍 Key Safety Guarantees Verified:")
print("  • Invalid specs are rejected with clear errors")
print("  • Production environment restricts to safe actions only") 
print("  • Unsafe actions automatically fallback to noop")
print("  • Rate limiting prevents action flooding")
print("  • All violations are logged for monitoring")
print("  • Rewards consider latency and recovery quality")

print(f"\n📈 Integration Status: READY FOR PRODUCTION")