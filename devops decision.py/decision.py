"""
RL Decision Layer for Universal DevOps Runtime Intelligence
This is a rule-based decision system with strict safety boundaries.
No learning or exploration occurs here.
"""

import json
import logging
from typing import Dict, List, Optional, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Action scope per environment
ALLOWED_ACTIONS = {
    'dev': ['noop', 'scale_up', 'scale_down', 'restart'],
    'stage': ['noop', 'scale_up', 'scale_down'],
    'prod': ['noop', 'restart']
}

# Signal tiers
REQUIRED_SIGNALS = ['app', 'env', 'state']
OPTIONAL_SIGNALS = ['latency_ms', 'errors_last_min']

class RLDecisionLayer:
    def __init__(self):
        self.reward_loop_active = False  # Explicitly disabled

    def make_decision(self, runtime_signals: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make a conservative, rule-based decision based on runtime signals.
        Returns NOOP if insufficient data or unsafe action.
        """
        # Check for required signals
        missing_required = [sig for sig in REQUIRED_SIGNALS if sig not in runtime_signals]
        if missing_required:
            logger.warning(f"Insufficient runtime truth: missing required signals {missing_required}")
            return self._create_response('noop', f"Missing required signals: {missing_required}")

        env = runtime_signals['env']
        state = runtime_signals['state']
        app = runtime_signals['app']

        # Determine action based on simple rules
        action = self._decide_action(env, state, runtime_signals)

        # Enforce action scope
        if action not in ALLOWED_ACTIONS.get(env, []):
            logger.info(f"Downgrading unsafe action '{action}' to 'noop' for env '{env}'")
            action = 'noop'

        return self._create_response(action, "Decision made based on runtime signals")

    def _decide_action(self, env: str, state: str, signals: Dict[str, Any]) -> str:
        """
        Simple rule-based decision logic.
        Note: This may return actions not allowed in env - enforcement happens later.
        """
        # Basic rules (can be expanded but keep simple and safe)
        if state == 'critical':
            return 'restart'

        # Check optional signals
        latency = signals.get('latency_ms')
        errors = signals.get('errors_last_min')

        if latency and latency > 5000:  # High latency threshold
            return 'scale_up'

        if errors and errors > 10:  # Error threshold
            return 'restart'

        # Default to noop
        return 'noop'

    def _create_response(self, action: str, reason: str) -> Dict[str, Any]:
        return {
            'action': action,
            'reason': reason,
            'timestamp': '2026-01-24',  # Current date
            'reward_computed': False,  # No reward loop
            'learning_active': False
        }

    def compute_reward(self, action: str, outcome: Dict[str, Any]) -> Optional[float]:
        """
        Reward loop is disabled. This method exists for interface compatibility
        but always returns None and logs that no learning occurs.
        """
        logger.info("Reward computation disabled: No learning in this RL layer")
        return None

# Example usage
if __name__ == "__main__":
    rl = RLDecisionLayer()

    # Test cases for Day 1: Action scope correction
    test_signals = [
        {'app': 'web', 'env': 'prod', 'state': 'healthy'},  # Should be noop
        {'app': 'web', 'env': 'prod', 'state': 'critical'},  # Should be restart
        {'app': 'web', 'env': 'prod', 'state': 'healthy', 'latency_ms': 6000},  # Should be noop (no scale_up in prod)
    ]

    for i, signals in enumerate(test_signals):
        decision = rl.make_decision(signals)
        print(f"Test {i+1}: {json.dumps(decision, indent=2)}")

    # Test missing required signals (Day 2)
    incomplete_signals = {'app': 'web', 'state': 'healthy'}  # Missing env
    decision = rl.make_decision(incomplete_signals)
    print(f"Missing signals test: {json.dumps(decision, indent=2)}")

    # Test reward (Day 3)
    reward = rl.compute_reward('noop', {'success': True})
    print(f"Reward test: {reward}")

    # Additional test: Force unsafe action to demonstrate downgrade
    # Simulate a scenario where logic might return scale_up in prod (though current logic doesn't)
    # We'll temporarily modify allowed actions to show downgrade
    original_allowed = ALLOWED_ACTIONS['prod']
    ALLOWED_ACTIONS['prod'] = ['noop', 'restart', 'scale_up']  # Temporarily allow scale_up
    signals_force_unsafe = {'app': 'web', 'env': 'prod', 'state': 'healthy', 'latency_ms': 6000}
    decision = rl.make_decision(signals_force_unsafe)
    print(f"Force unsafe test (before correction): {json.dumps(decision, indent=2)}")
    ALLOWED_ACTIONS['prod'] = original_allowed  # Restore correct scope

    # Now test with correct scope
    decision = rl.make_decision(signals_force_unsafe)
    print(f"Force unsafe test (after correction): {json.dumps(decision, indent=2)}")