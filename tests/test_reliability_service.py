from app.core.enums import ErrorCategory
from app.services.reliability_service import ReliabilityService


def test_reliability_classifies_timeout_as_retryable() -> None:
    category, retryable = ReliabilityService.classify(TimeoutError("slow"))
    assert category is ErrorCategory.TIMEOUT
    assert retryable is True


def test_reliability_classifies_validation_as_terminal() -> None:
    category, retryable = ReliabilityService.classify(ValueError("bad request"))
    assert category is ErrorCategory.VALIDATION
    assert retryable is False
