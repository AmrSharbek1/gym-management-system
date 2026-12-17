
class DomainError(Exception):
    """Base class for project-specific domain exceptions."""


class TrainerNotFoundError(DomainError):
    """Raised when the requested trainer does not exist."""


class SubscriptionTypeNotFoundError(DomainError):
    """Raised when the requested subscription type does not exist."""


class TrainerInactiveError(DomainError):
    """Raised when the selected trainer is inactive."""


class SubscriptionTypeInactiveError(DomainError):
    """Raised when the selected subscription type is inactive."""


class PaymentAmountMismatchError(DomainError):
    """Raised when the payment amount does not match the subscription price."""
class DuplicateResourceError(DomainError):
    """Raised when a unique resource already exists."""

class AccountStateConflictError(DomainError):
        """Raised when the account is already in the requested state."""

class TraineeNotFoundError(DomainError):
    """Raised when the requested trainee does not exist."""


class UpcomingSubscriptionExistsError(DomainError):
    """Raised when the trainee already has an upcoming subscription."""


class InvalidRenewalStateError(DomainError):
    """Raised when the trainee has no valid subscription state for renewal."""