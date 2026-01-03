# safety_guard.py

import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class SafetyViolationError(Exception):
    """Raised when safety constraints are violated"""
    pass

class SafetyGuard:
    def __init__(self):
        self.action_counts = {}
        self.last_reset = datetime.now()
        
        # Safety limits
        self.MAX_ACTIONS_PER_CYCLE = 5
        self.CYCLE_DURATION = timedelta(minutes=10)
        
        # Environment restrictions
        self.ENV_RESTRICTIONS = {
            "prod": {"allowed_actions": {"noop", "restart"}, "max_per_cycle": 2},
            "staging": {"allowed_actions": {"scale_up", "scale_down", "restart", "noop"}, "max_per_cycle": 4},
            "dev": {"allowed_actions": {"scale_up", "scale_down", "restart", "noop"}, "max_per_cycle": 5}
        }
    
    def validate_action(self, spec: Dict[str, Any]) -> None:
        """Validate action against safety constraints"""
        
        self._reset_cycle_if_needed()
        
        env = spec["env"]
        action_type = spec["action"]["type"]
        
        # Check environment restrictions
        env_config = self.ENV_RESTRICTIONS.get(env, {})
        allowed_actions = env_config.get("allowed_actions", set())
        
        if action_type not in allowed_actions:
            error_msg = f"Action '{action_type}' not allowed in '{env}' environment"
            logger.error(error_msg)
            raise SafetyViolationError(error_msg)
        
        # Check cycle limits
        current_count = self.action_counts.get(env, 0)
        max_allowed = env_config.get("max_per_cycle", self.MAX_ACTIONS_PER_CYCLE)
        
        if current_count >= max_allowed:
            error_msg = f"Max actions ({max_allowed}) exceeded for {env} in current cycle"
            logger.error(error_msg)
            raise SafetyViolationError(error_msg)
        
        # Increment counter
        self.action_counts[env] = current_count + 1
        logger.info(f"Action validated: {action_type} in {env} ({self.action_counts[env]}/{max_allowed})")
    
    def get_fallback_action(self, original_spec: Dict[str, Any]) -> Dict[str, Any]:
        """Return safe fallback action when original is blocked"""
        fallback_spec = original_spec.copy()
        fallback_spec["action"] = {"type": "noop"}
        logger.warning(f"Downgraded to fallback action: noop for {original_spec['app_id']}")
        return fallback_spec
    
    def _reset_cycle_if_needed(self):
        """Reset action counts if cycle duration exceeded"""
        if datetime.now() - self.last_reset > self.CYCLE_DURATION:
            self.action_counts.clear()
            self.last_reset = datetime.now()
            logger.info("Safety guard cycle reset")