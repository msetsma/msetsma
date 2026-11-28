import httpx
import pytest
from conftest import AVATAR_BYTES, Handler, github_handler, node, page

from notable.errors import GitHubApiError
from notable.github import GitHubClient


def _client(handler: Handler) -> GitHubClient:
    return GitHubClient(httpx.Client(transport=httpx.MockTransport(handler)), 'tok')


def test_follows_pagination_and_maps_kinds(requests_seen: list[httpx.Request]) -> None:
    pages = {None: page([node('a/x', 'PullRequest')], cursor='c1'), 'c1': page([node('b/y', 'Issue', private=True)])}
    found = _client(github_handler(pages, requests_seen)).contributions('me')

    assert [(c.repository, c.kind, c.private) for c in found] == [
        ('a/x', 'pull_request', False),
        ('b/y', 'issue', True),
    ]
    assert len(requests_seen) == 2
    assert b'author:me -user:me' in requests_seen[0].content
    assert requests_seen[0].headers['authorization'] == 'Bearer tok'


@pytest.mark.parametrize(
    'response',
    [
        httpx.Response(502),
        httpx.Response(200, json={'errors': [{'message': 'bad'}]}),
        httpx.Response(200, json={'data': {'search': {'nodes': 'nope'}}}),
    ],
    ids=['http-error', 'graphql-errors', 'bad-shape'],
)
def test_bad_responses_raise(response: httpx.Response) -> None:
    with pytest.raises(GitHubApiError):
        _client(lambda _: response).contributions('me')


def test_avatar_is_embedded_without_token(requests_seen: list[httpx.Request]) -> None:
    uri = _client(github_handler({}, requests_seen)).avatar_data_uri('https://avatars.example/a')

    assert uri.startswith('data:image/png;base64,')
    assert AVATAR_BYTES not in uri.encode()
    assert 'authorization' not in requests_seen[0].headers


def test_avatar_http_error_raises() -> None:
    with pytest.raises(GitHubApiError):
        _client(lambda _: httpx.Response(404)).avatar_data_uri('https://avatars.example/a')
