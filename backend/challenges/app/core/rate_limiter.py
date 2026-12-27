"""Limitadores de challenges-service sobre la implementación compartida de kronlearn-shared."""

from kronlearn_shared.security import SlidingWindowRateLimiter

challenge_send_limiter = SlidingWindowRateLimiter()
challenge_score_limiter = SlidingWindowRateLimiter()


def reset_rate_limiters() -> None:
    challenge_send_limiter.reset()
    challenge_score_limiter.reset()
