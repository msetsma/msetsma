from pathlib import Path

import httpx
import pytest
from conftest import github_handler, node, page

from notable import cli
from notable.errors import ConfigError
from notable.github import GitHubClient


def test_build_svg_hides_private_and_dedupes_avatars(requests_seen: list[httpx.Request]) -> None:
    pages = {None: page([node('org/a'), node('org/b'), node('org/secret', private=True)])}
    transport = httpx.MockTransport(github_handler(pages, requests_seen))
    client = GitHubClient(httpx.Client(transport=transport), 't')

    svg = cli.build_svg(client, 'me', include_private=False)

    assert '@org/a' in svg
    assert '@org/b' in svg
    assert 'secret' not in svg
    assert sum(r.url.host == 'avatars.example' for r in requests_seen) == 1


def test_main_requires_token(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        cli.main(['--login', 'me', '--output', str(tmp_path / 'o.svg')], env={})


def test_main_writes_svg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, requests_seen: list[httpx.Request]) -> None:
    transport = httpx.MockTransport(github_handler({None: page([node('org/a')])}, requests_seen))
    real_client = httpx.Client
    monkeypatch.setattr(cli.httpx, 'Client', lambda **kw: real_client(transport=transport, **kw))
    out = tmp_path / 'card.svg'

    cli.main(['--login', 'me', '--output', str(out)], env={'GH_TOKEN': 't'})

    assert '@org/a' in out.read_text(encoding='utf-8')
