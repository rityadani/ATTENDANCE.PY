# reward_function.py

import logging
import json
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Latency bands (ms)
LATENCY_BANDS = {
    "fast": (0, 100),
    "degraded": (100, 500), 
    "critical": (500, float('inf'))
}

# Reward weights
REWARDS = {
    "success": 1.0,
    "failure": -1.0,
    "latency_fast": 0.2,
    "latency_degraded": -0.1,
    "latency_critical": -0.5,
    "partial_recovery": -0.3,
    "repeated_action": -0.1
}

class RewardCalculator:
    def __init__(self):
        self.action_history = {}
    
    def calculate_reward(self, action_result: Dict[str, Any]) -> float:
        """Calculate normalized reward (-1 to +1) based on action result"""
        
        base_reward = REWARDS["success"] if action_result.get("success") else REWARDS["failure"]
        
        # Latency penalty/bonus
        latency = action_result.get("latency_ms", 0)
        latency_reward = self._get_latency_reward(latency)
        
        # Partial recovery penalty
        partial_penalty = 0
        if action_result.get("partial_recovery"):
            partial_penalty = REWARDS["partial_recovery"]
        
        # Repeated action decay
        action_key = f"{action_result.get('app_id')}_{action_result.get('action_type')}"
        repeat_penalty = self._get_repeat_penalty(action_key)
        
        total_reward = base_reward + latency_reward + partial_penalty + repeat_penalty
        
        # Normalize to [-1, 1]
        return max(-1.0, min(1.0, total_reward))
    
    def _get_latency_reward(self, latency_ms: float) -> float:
        """Get reward/penalty based on latency band"""
        if latency_ms <= LATENCY_BANDS["fast"][1]:
            return REWARDS["latency_fast"]
        elif latency_ms <= LATENCY_BANDS["degraded"][1]:
            return REWARDS["latency_degraded"]
        else:
            return REWARDS["latency_critical"]
    
    def _get_repeat_penalty(self, action_key: str) -> float:
        """Apply decay for repeated actions"""
        count = self.action_history.get(action_key, 0)
        self.action_history[action_key] = count + 1
        return REWARDS["repeated_action"] * min(count, 3)  # Cap at 3x penalty