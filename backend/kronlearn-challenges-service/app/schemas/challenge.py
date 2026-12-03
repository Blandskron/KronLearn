"""Esquemas Pydantic v2 para Retos Universales (basados en contratos compartidos)."""

from kronlearn_shared.contracts import (
    AvailableChallengesContract as AvailableChallengesOut,
    ChallengeDuelScoreContract as ChallengeDuelScoreOut,
    ChallengeOutContract as ChallengeOut,
    ChallengeRoleFilterLiteral,
    ChallengeScoreSubmitContract as ChallengeScoreSubmitIn,
    ChallengeSendContract as ChallengeSendIn,
    ChallengeStatusLiteral,
    ChallengeStatusUpdateContract as ChallengeStatusIn,
    WeeklyLeagueEntryContract as WeeklyLeagueEntryOut,
)

__all__ = [
    "AvailableChallengesOut",
    "ChallengeDuelScoreOut",
    "ChallengeOut",
    "ChallengeRoleFilterLiteral",
    "ChallengeScoreSubmitIn",
    "ChallengeSendIn",
    "ChallengeStatusIn",
    "ChallengeStatusLiteral",
    "WeeklyLeagueEntryOut",
]
