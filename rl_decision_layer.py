# rl_decision_layer.py

import logging
from typing import Dict, Any
from app_spec_validator import validate_app_spec, SpecValidationError
from reward_function import RewardCalculator
from safety_guard import SafetyGuard, SafetyViolationError

logger = logging.getLogger(__name__)

class RLDecisionLayer:
    def __init__(self):
        self.reward_calculator = RewardCalculator()
        self.safety_guard = SafetyGuard()
    
    def process_action_request(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point for RL decision layer.
        Returns validated and safe action spec or fallback.
        """
        try:
            # Step 1: Validate spec format
            validate_app_spec(spec)
            logger.info(f"Spec validated for app: {spec['app_id']}")
            
            # Step 2: Apply safety constraints
            self.safety_guard.validate_action(spec)
            logger.info(f"Safety validation passed for: {spec['app_id']}")
            
            return spec
            
        except SpecValidationError as e:
            logger.error(f"Spec validation failed: {e}")
            raise
            
        except SafetyViolationError as e:
            logger.warning(f"Safety violation, using fallback: {e}")
            return self.safety_guard.get_fallback_action(spec)
    
    def record_action_result(self, action_result: Dict[str, Any]) -> float:
        """Record action result and calculate reward for learning"""
        reward = self.reward_calculator.calculate_reward(action_result)
        logger.info(f"Action result recorded, reward: {reward}")
        return reward