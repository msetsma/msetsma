from datetime import UTC, datetime

from notable.aggregate import summarize
from notable.models import Contribution, ContributionKind


def _c(repo: str, kind: ContributionKind, day: int, *, private: bool = False) -> Contribution:
    return Contribution(
        repository=repo,
        owner_avatar_url=f'https://a/{repo}',
        kind=kind,
        created_at=datetime(2020, 1, day, tzinfo=UTC),
        private=private,
    )


def test_groups_counts_and_date_range_per_repo() -> None:
    items = [_c('a/x', 'pull_request', 1), _c('a/x', 'issue', 9), _c('a/x', 'pull_request', 5)]
    (only,) = summarize(items)
    assert (only.pull_requests, only.issues) == (2, 1)
    assert (only.first.day, only.last.day) == (1, 9)


def test_orders_most_recent_activity_first() -> None:
    items = [_c('old/r', 'issue', 1), _c('new/r', 'issue', 20), _c('mid/r', 'issue', 10)]
    assert [s.repository for s in summarize(items)] == ['new/r', 'mid/r', 'old/r']


def test_drops_private_repos_by_default() -> None:
    items = [_c('pub/r', 'issue', 1), _c('secret/r', 'issue', 2, private=True)]
    assert [s.repository for s in summarize(items)] == ['pub/r']
    shown = {s.repository for s in summarize(items, include_private=True)}
    assert shown == {'pub/r', 'secret/r'}


def test_empty_input_gives_empty_tuple() -> None:
    assert summarize([]) == ()
