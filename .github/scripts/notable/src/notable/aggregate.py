"""Group contributions by repository."""

from collections.abc import Iterable, Sequence
from itertools import groupby
from operator import attrgetter

from notable.models import Contribution, RepoSummary


__all__ = ['summarize']


def _summary(repository: str, items: Sequence[Contribution]) -> RepoSummary:
    dates = [item.created_at for item in items]
    return RepoSummary(
        repository=repository,
        owner_avatar_url=items[0].owner_avatar_url,
        pull_requests=sum(item.kind == 'pull_request' for item in items),
        issues=sum(item.kind == 'issue' for item in items),
        first=min(dates),
        last=max(dates),
    )


def summarize(contributions: Iterable[Contribution], *, include_private: bool = False) -> tuple[RepoSummary, ...]:
    """Return one summary per repository, most recently active first.

    Private repositories are dropped unless ``include_private`` is set, so
    their names never reach a public profile.
    """
    visible = sorted((c for c in contributions if include_private or not c.private), key=attrgetter('repository'))
    summaries = (
        _summary(repository, tuple(items)) for repository, items in groupby(visible, key=attrgetter('repository'))
    )
    return tuple(sorted(summaries, key=attrgetter('last'), reverse=True))
