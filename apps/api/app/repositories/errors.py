class IdempotencyConflictError(Exception):
    """An idempotency key was reused for a different request."""
