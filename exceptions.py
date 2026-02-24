class LPGTestingError(Exception):
    """Base exception for LPG Testing System"""
    pass

class InvalidStageTransition(LPGTestingError):
    """Raised when an invalid stage transition is attempted"""
    pass

class BusinessRuleViolation(LPGTestingError):
    """Raised when a business rule is violated (e.g., failed inspection)"""
    pass

class CylinderNotFoundError(LPGTestingError):
    """Raised when a cylinder is not found in the database"""
    pass
