"""Shared fixtures: canned GraphQL pages and a fake GitHub transport."""

import json
from collections.abc import Callable, Mapping, Sequence

import httpx
import pytest


AVATAR_BYTES = b'\x89PNG fake'

Handler = Callable[[httpx.Request], httpx.Response]


def node(
    repo: str, kind: str = 'PullRequest', when: str = '2024-01-01T00:00:00Z', *, private: bool = False
) -> dict[str, object]:
    """One search result node as GitHub returns it."""
    owner = repo.split('/')[0]
    return {
        '__typename': kind,
        'createdAt': when,
        'repository': {
            'nameWithOwner': repo,
            'isPrivate': private,
            'owner': {'avatarUrl': f'https://avatars.example/{owner}'},
        },
    }


def page(nodes: Sequence[Mapping[str, object]], cursor: str | None = None) -> dict[str, object]:
    """One GraphQL search page; a ``cursor`` means another page follows."""
    return {
        'data': {'search': {'pageInfo': {'hasNextPage': cursor is not None, 'endCursor': cursor}, 'nodes': list(nodes)}}
    }


def github_handler(pages: Mapping[str | None, Mapping[str, object]], seen: list[httpx.Request]) -> Handler:
    """Serve ``pages`` keyed by the ``after`` cursor, plus PNG avatars."""

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == 'avatars.example':
            return httpx.Response(200, content=AVATAR_BYTES, headers={'content-type': 'image/png'})
        after = json.loads(request.content)['variables']['after']
        return httpx.Response(200, json=pages[after])

    return handle


@pytest.fixture
def requests_seen() -> list[httpx.Request]:
    """Requests the fake transport received, in order."""
    return []
