"""GitHub API access: contribution search and avatar download."""

import base64
import logging
from datetime import datetime
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from notable.errors import GitHubApiError
from notable.models import Contribution


__all__ = ['GitHubClient']

logger = logging.getLogger(__name__)

GRAPHQL_URL = 'https://api.github.com/graphql'

_SEARCH_QUERY = """
query($q: String!, $after: String) {
  search(type: ISSUE, query: $q, first: 100, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes {
      __typename
      ... on PullRequest { createdAt repository { ...Repo } }
      ... on Issue { createdAt repository { ...Repo } }
    }
  }
}
fragment Repo on Repository {
  nameWithOwner
  isPrivate
  owner { avatarUrl(size: 32) }
}
"""

_KINDS: dict[str, Literal['pull_request', 'issue']] = {'PullRequest': 'pull_request', 'Issue': 'issue'}


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class _Owner(_Model):
    avatar_url: str = Field(alias='avatarUrl')


class _Repository(_Model):
    name_with_owner: str = Field(alias='nameWithOwner')
    is_private: bool = Field(alias='isPrivate')
    owner: _Owner


class _Node(_Model):
    typename: Literal['PullRequest', 'Issue'] = Field(alias='__typename')
    created_at: datetime = Field(alias='createdAt')
    repository: _Repository


class _PageInfo(_Model):
    has_next_page: bool = Field(alias='hasNextPage')
    end_cursor: str | None = Field(alias='endCursor')


class _Search(_Model):
    page_info: _PageInfo = Field(alias='pageInfo')
    nodes: tuple[_Node, ...]


class _Data(_Model):
    search: _Search


class _Response(_Model):
    data: _Data | None = None
    errors: tuple[dict[str, object], ...] = ()


def _to_contribution(node: _Node) -> Contribution:
    return Contribution(
        repository=node.repository.name_with_owner,
        owner_avatar_url=node.repository.owner.avatar_url,
        kind=_KINDS[node.typename],
        created_at=node.created_at,
        private=node.repository.is_private,
    )


class GitHubClient:
    """Thin GitHub client over an injected ``httpx.Client``.

    The token goes only on GraphQL requests, never to the avatar host.
    """

    def __init__(self, http: httpx.Client, token: str) -> None:
        self._http = http
        self._auth = {'Authorization': f'Bearer {token}'}

    def _search_page(self, query: str, after: str | None) -> _Search:
        response = self._http.post(
            GRAPHQL_URL, json={'query': _SEARCH_QUERY, 'variables': {'q': query, 'after': after}}, headers=self._auth
        )
        if response.is_error:
            msg = f'GraphQL request failed with HTTP {response.status_code}'
            raise GitHubApiError(msg)
        try:
            parsed = _Response.model_validate_json(response.content)
        except ValidationError as exc:
            msg = 'Unexpected GraphQL response shape'
            raise GitHubApiError(msg) from exc
        if parsed.errors or parsed.data is None:
            msg = f'GraphQL returned errors: {parsed.errors}'
            raise GitHubApiError(msg)
        return parsed.data.search

    def contributions(self, login: str) -> tuple[Contribution, ...]:
        """Every PR and issue ``login`` opened outside their own repositories.

        GitHub search returns at most 1000 results per query.
        """
        query = f'author:{login} -user:{login}'
        found: tuple[Contribution, ...] = ()
        after: str | None = None
        while True:
            page = self._search_page(query, after)
            found = (*found, *(_to_contribution(node) for node in page.nodes))
            if not page.page_info.has_next_page:
                break
            after = page.page_info.end_cursor
        logger.info('Found %d contributions for %s', len(found), login)
        return found

    def avatar_data_uri(self, url: str) -> str:
        """Download an avatar and return it as a ``data:`` URI.

        GitHub serves README SVGs as images, which cannot load external URLs.
        """
        response = self._http.get(url, follow_redirects=True)
        if response.is_error:
            msg = f'Avatar download failed with HTTP {response.status_code}: {url}'
            raise GitHubApiError(msg)
        mime = response.headers.get('content-type', 'image/png').split(';')[0]
        encoded = base64.b64encode(response.content).decode('ascii')
        return f'data:{mime};base64,{encoded}'
