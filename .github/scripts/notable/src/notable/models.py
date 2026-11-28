"""Internal domain records."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal


__all__ = ['Contribution', 'ContributionKind', 'RepoSummary']

ContributionKind = Literal['pull_request', 'issue']


@dataclass(frozen=True)
class Contribution:
    """One pull request or issue the user opened in a repository."""

    repository: str
    owner_avatar_url: str
    kind: ContributionKind
    created_at: datetime
    private: bool


@dataclass(frozen=True)
class RepoSummary:
    """All of the user's contributions to one repository."""

    repository: str
    owner_avatar_url: str
    pull_requests: int
    issues: int
    first: datetime
    last: datetime
