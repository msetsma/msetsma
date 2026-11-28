from datetime import UTC, datetime
from xml.etree.ElementTree import Element

from defusedxml.ElementTree import fromstring

from notable.models import RepoSummary
from notable.render import ROWS_TOP, WIDTH, Pill, render_svg


SVG_NS = '{http://www.w3.org/2000/svg}'


def _pill(repo: str, first: int = 2022, last: int = 2022) -> Pill:
    summary = RepoSummary(
        repository=repo,
        owner_avatar_url='u',
        pull_requests=3,
        issues=1,
        first=datetime(first, 1, 1, tzinfo=UTC),
        last=datetime(last, 1, 1, tzinfo=UTC),
    )
    return Pill(summary, 'data:image/png;base64,AAAA')


def _pill_rects(svg: str) -> list[Element]:
    return fromstring(svg).findall(f".//{SVG_NS}rect[@class='pill']")


def test_one_pill_per_repo_with_label_and_tooltip() -> None:
    root = fromstring(render_svg([_pill('org/a', 2022, 2025), _pill('org/b')]))
    labels = [t.text for t in root.iter(f'{SVG_NS}text') if t.get('class') == 'name']
    titles = [t.text or '' for t in root.iter(f'{SVG_NS}title')]
    assert labels == ['@org/a', '@org/b']
    assert titles[0] == 'org/a: 3 pull requests, 1 issues (2022-2025)'
    assert titles[1].endswith('(2022)')


def test_escapes_markup_in_names() -> None:
    svg = render_svg([_pill('o/<&>')])
    fromstring(svg)
    assert '@o/&lt;&amp;&gt;' in svg


def test_wraps_rows_within_width() -> None:
    rects = _pill_rects(render_svg([_pill(f'some-org/repository-{i}') for i in range(6)]))
    assert all(float(r.get('x', '0')) + float(r.get('width', '0')) <= WIDTH for r in rects)
    assert len({r.get('y') for r in rects}) > 1


def test_empty_card_has_only_header() -> None:
    svg = render_svg([])
    assert _pill_rects(svg) == []
    assert int(fromstring(svg).get('height', '0')) >= ROWS_TOP
