"""Per-user rate limiting for LLM-hitting endpoints."""
from fastapi import HTTPException, status

from database.repositories import RateLimitRepository

# Limits per day per user
RATE_LIMITS = {
    "workouts/generate": 20,
    "workouts/parse": 50,
    "dev/simulate": 5,
}


def check_rate_limit(user_id: int, endpoint: str) -> None:
    """Check if user has exceeded their daily rate limit for this endpoint.

    Raises HTTPException 429 if exceeded. Records the hit if within limits.
    """
    limit = RATE_LIMITS.get(endpoint)
    if limit is None:
        return

    repo = RateLimitRepository(user_id=user_id)
    count = repo.count_today(endpoint)

    if count >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily limit of {limit} requests for this endpoint exceeded. Try again tomorrow.",
        )

    repo.record_hit(endpoint)
