# app_spec_validator.py

import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.ERROR)


class SpecValidationError(Exception):
    """Raised when app spec validation fails"""
    pass


REQUIRED_FIELDS = {
    "app_id": str,
    "env": str,
    "action": dict
}

ALLOWED_ENVS = {"dev", "staging", "prod"}
ALLOWED_ACTION_TYPES = {"scale_up", "scale_down", "restart", "noop"}


def validate_app_spec(spec: dict) -> None:
    """
    Validates incoming app specification for RL decision layer.
    Raises SpecValidationError if validation fails.
    """

    if not isinstance(spec, dict):
        logger.error("App spec must be a dictionary")
        raise SpecValidationError("App spec must be a dictionary")
    
    # Check required fields
    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in spec:
            logger.error(f"Missing required field: {field}")
            raise SpecValidationError(f"Missing required field: {field}")
        
        if not isinstance(spec[field], expected_type):
            logger.error(f"Field '{field}' must be of type {expected_type.__name__}")
            raise SpecValidationError(f"Field '{field}' must be of type {expected_type.__name__}")
    
    # Validate env
    if spec["env"] not in ALLOWED_ENVS:
        logger.error(f"Invalid env '{spec['env']}'. Must be one of: {ALLOWED_ENVS}")
        raise SpecValidationError(f"Invalid env '{spec['env']}'. Must be one of: {ALLOWED_ENVS}")
    
    # Validate action
    action = spec["action"]
    if "type" not in action:
        logger.error("Action must have 'type' field")
        raise SpecValidationError("Action must have 'type' field")
    
    if action["type"] not in ALLOWED_ACTION_TYPES:
        logger.error(f"Invalid action type '{action['type']}'. Must be one of: {ALLOWED_ACTION_TYPES}")
        raise SpecValidationError(f"Invalid action type '{action['type']}'. Must be one of: {ALLOWED_ACTION_TYPES}")