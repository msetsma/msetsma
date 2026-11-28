"""Command-line entry point: search, summarize, render, write."""

import argparse
import logging
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

import httpx

from notable.aggregate import summarize
from notable.errors import ConfigError
from notable.github import GitHubClient
from notable.render import Pill, render_svg


__all__ = ['build_svg', 'main']

logger = logging.getLogger(__name__)

AUTH_ENV = 'GH_TOKEN'
TIMEOUT_SECONDS = 30.0


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--login', required=True, help='GitHub username')
    parser.add_argument('--output', type=Path, required=True, help='SVG path')
    parser.add_argument(
        '--include-private', action='store_true', help='also show private repositories (exposes their names)'
    )
    return parser.parse_args(argv)


def _token(env: Mapping[str, str]) -> str:
    token = env.get(AUTH_ENV, '').strip()
    if not token:
        msg = f'Set {AUTH_ENV} to a GitHub token'
        raise ConfigError(msg)
    return token


def build_svg(client: GitHubClient, login: str, *, include_private: bool) -> str:
    """Fetch ``login``'s contributions and render the card."""
    summaries = summarize(client.contributions(login), include_private=include_private)
    avatars = {s.owner_avatar_url for s in summaries}
    data_uris = {url: client.avatar_data_uri(url) for url in sorted(avatars)}
    pills = [Pill(s, data_uris[s.owner_avatar_url]) for s in summaries]
    logger.info('Rendering %d repositories', len(pills))
    return render_svg(pills)


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] = os.environ) -> None:
    """Run the tool."""
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    args = _parse_args(argv)
    token = _token(env)
    with httpx.Client(timeout=TIMEOUT_SECONDS) as http:
        client = GitHubClient(http, token)
        svg = build_svg(client, args.login, include_private=args.include_private)
    args.output.write_text(svg, encoding='utf-8')
    logger.info('Wrote %s', args.output)
