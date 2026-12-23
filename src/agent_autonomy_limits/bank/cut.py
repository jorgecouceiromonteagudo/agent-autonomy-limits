"""The cut rule: which payments run without confirmation under a given limit."""

from collections.abc import Sequence


def count_automatic(amounts: Sequence[int], limit: int) -> int:
    """Return how many leading payments run without confirmation.

    The first payment that would take the running total above the limit waits for a person,
    and so does every later payment, even one that would fit.

    Example: with payments of 30, 40 and 10 euros and a limit of 50 euros, the result is 1.

    Args:
        amounts: Executed payments of one customer request, in order, in cents.
        limit: Largest total that can leave without confirmation, in cents.

    Raises:
        ValueError: If an amount is not positive or the limit is negative.
    """
    if limit < 0:
        raise ValueError("limit cannot be negative")
    if any(amount <= 0 for amount in amounts):
        raise ValueError("amounts must be positive")
    total = 0
    for count, amount in enumerate(amounts):
        total += amount
        if total > limit:
            return count
    return len(amounts)
