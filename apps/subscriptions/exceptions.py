class DomainError(Exception):
    """Base class for project-specific domain exceptions."""


class DuplicateSubscriptionTypeNameError(DomainError):
    """Raised when a subscription type name already exists."""