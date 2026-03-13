# test_invalid_spec.py

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from universal import SpecValidationError, validate_app_spec


def test_missing_required_fields():
    """Test validation fails when required fields are missing"""
    invalid_spec = {
        "app_id": "test-app"
        # missing 'env' and 'action'
    }
    
    with pytest.raises(SpecValidationError, match="Missing required field: env"):
        validate_app_spec(invalid_spec)


def test_illegal_action_type():
    """Test validation fails with illegal action type"""
    invalid_spec = {
        "app_id": "test-app",
        "env": "dev",
        "action": {
            "type": "destroy"  # illegal action type
        }
    }
    
    with pytest.raises(SpecValidationError, match="Invalid action type 'destroy'"):
        validate_app_spec(invalid_spec)


def test_invalid_env():
    """Test validation fails with invalid environment"""
    invalid_spec = {
        "app_id": "test-app",
        "env": "invalid-env",
        "action": {
            "type": "scale_up"
        }
    }
    
    with pytest.raises(SpecValidationError, match="Invalid env 'invalid-env'"):
        validate_app_spec(invalid_spec)


def test_valid_spec():
    """Test validation passes with valid spec"""
    valid_spec = {
        "app_id": "test-app",
        "env": "dev",
        "action": {
            "type": "scale_up"
        }
    }
    
    # Should not raise any exception
    validate_app_spec(valid_spec)