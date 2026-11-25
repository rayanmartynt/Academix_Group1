"""
Custom exceptions for Academix.
"""


class AcademixError(Exception):
    """Base exception for all Academix errors."""
    pass


class DatabaseError(AcademixError):
    """Exception for database-related errors."""
    pass


class ValidationError(AcademixError):
    """Exception for validation errors."""
    pass


class AuthorizationError(AcademixError):
    """Exception for authorization/permission errors."""
    pass


class NotFoundError(AcademixError):
    """Exception when a resource is not found."""
    pass


class DuplicateError(AcademixError):
    """Exception when a duplicate resource is attempted."""
    pass


class BusinessRuleError(AcademixError):
    """Exception for business rule violations."""
    pass


class ConfigurationError(AcademixError):
    """Exception for configuration errors."""
    pass
