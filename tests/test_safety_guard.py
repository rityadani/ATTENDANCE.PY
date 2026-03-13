# test_safety_guard.py

import pytest
import sys
import os
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from safety_guard import SafetyGuard, SafetyViolationError


def test_prod_environment_restrictions():
    """Test that production environment only allows safe actions"""
    guard = SafetyGuard()
    
    # Safe action should pass
    safe_spec = {
        "app_id": "prod-app",
        "env": "prod",
        "action": {"type": "restart"}
    }
    guard.validate_action(safe_spec)  # Should not raise
    
    # Unsafe action should fail
    unsafe_spec = {
        "app_id": "prod-app", 
        "env": "prod",
        "action": {"type": "scale_up"}
    }
    
    with pytest.raises(SafetyViolationError, match="not allowed in 'prod' environment"):
        guard.validate_action(unsafe_spec)


def test_rate_limiting_per_environment():
    """Test that rate limiting works per environment"""
    guard = SafetyGuard()
    
    spec = {
        "app_id": "test-app",
        "env": "prod", 
        "action": {"type": "noop"}
    }
    
    # First two actions should pass (prod limit is 2)
    guard.validate_action(spec)
    guard.validate_action(spec)
    
    # Third action should fail
    with pytest.raises(SafetyViolationError, match="Max actions .* exceeded"):
        guard.validate_action(spec)


def test_fallback_action_generation():
    """Test that fallback actions are properly generated"""
    guard = SafetyGuard()
    
    original_spec = {
        "app_id": "test-app",
        "env": "prod",
        "action": {"type": "scale_up"}
    }
    
    fallback = guard.get_fallback_action(original_spec)
    
    assert fallback["app_id"] == "test-app"
    assert fallback["env"] == "prod" 
    assert fallback["action"]["type"] == "noop"


def test_cycle_reset():
    """Test that action counts reset after cycle duration"""
    guard = SafetyGuard()
    guard.CYCLE_DURATION = timedelta(seconds=1)  # Short duration for testing
    
    spec = {
        "app_id": "test-app",
        "env": "prod",
        "action": {"type": "noop"}
    }
    
    # Use up the limit
    guard.validate_action(spec)
    guard.validate_action(spec)
    
    # Should fail now
    with pytest.raises(SafetyViolationError):
        guard.validate_action(spec)
    
    # Wait for cycle reset
    import time
    time.sleep(1.1)
    
    # Should work again after reset
    guard.validate_action(spec)  # Should not raise


def test_different_env_limits():
    """Test that different environments have different limits"""
    guard = SafetyGuard()
    
    # Dev environment should allow more actions
    dev_spec = {
        "app_id": "dev-app",
        "env": "dev", 
        "action": {"type": "scale_up"}
    }
    
    # Should allow 5 actions in dev
    for i in range(5):
        guard.validate_action(dev_spec)
    
    # 6th should fail
    with pytest.raises(SafetyViolationError):
        guard.validate_action(dev_spec)