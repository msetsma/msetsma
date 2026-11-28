"""Render repository summaries as a pill-style SVG card.

Styling mirrors the lowlighter/metrics ``notable`` plugin so the card looks
the same as before. Layout is computed here because GitHub renders README
SVGs as plain images: no foreignObject reflow, no external resources.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from xml.sax.saxutils import escape, quoteattr

from notable.models import RepoSummary


__all__ = ['Pill', 'render_svg']

WIDTH = 480
MARGIN_X = 8
ROWS_TOP = 32
PILL_HEIGHT = 22
PILL_GAP = 4
AVATAR = 16
TEXT_LEFT = 24
TEXT_RIGHT = 6
# Average glyph width of 12px system sans-serif, rounded up so text never clips.
CHAR_WIDTH = 7.0

_STYLE = (
    'text{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,'
    'Arial,sans-serif;fill:#777}'
    '.title{font-size:16px;fill:#0366d6}.name{font-size:12px}'
    '.pill{fill:#959da520;stroke:#959da5}'
)
_ICON = (
    'M1 2.5A2.5 2.5 0 013.5 0h8.75a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0'
    'V1.5h-8a1 1 0 00-1 1v6.708A2.492 2.492 0 013.5 9h3.25a.75.75 0 010 1.5'
    'H3.5a1 1 0 100 2h5.75a.75.75 0 010 1.5H3.5A2.5 2.5 0 011 11.5v-9zm13.23'
    ' 7.79a.75.75 0 001.06-1.06l-2.505-2.505a.75.75 0 00-1.06 0L9.22 9.229a'
    '.75.75 0 001.06 1.061l1.225-1.224v6.184a.75.75 0 001.5 0V9.066l1.224'
    ' 1.224z'
)


@dataclass(frozen=True)
class Pill:
    """A repository summary paired with its embedded owner avatar."""

    summary: RepoSummary
    avatar: str


@dataclass(frozen=True)
class _Placed:
    pill: Pill
    x: float
    y: float
    width: float


def _label(pill: Pill) -> str:
    return f'@{pill.summary.repository}'


def _tooltip(summary: RepoSummary) -> str:
    years = f'{summary.first.year}'
    if summary.last.year != summary.first.year:
        years = f'{years}-{summary.last.year}'
    return f'{summary.repository}: {summary.pull_requests} pull requests, {summary.issues} issues ({years})'


def _pill_width(pill: Pill) -> float:
    return TEXT_LEFT + len(_label(pill)) * CHAR_WIDTH + TEXT_RIGHT


def _layout(pills: Sequence[Pill]) -> tuple[tuple[_Placed, ...], int]:
    placed: tuple[_Placed, ...] = ()
    x, row = float(MARGIN_X), 0
    for pill in pills:
        width = _pill_width(pill)
        if x > MARGIN_X and x + width > WIDTH - MARGIN_X:
            x, row = float(MARGIN_X), row + 1
        y = ROWS_TOP + row * (PILL_HEIGHT + PILL_GAP)
        placed = (*placed, _Placed(pill, x, y, width))
        x += width + PILL_GAP
    return placed, (row + 1 if pills else 0)


def _pill_svg(index: int, item: _Placed) -> str:
    ax, ay = item.x + 4, item.y + (PILL_HEIGHT - AVATAR) / 2
    clip = f'a{index}'
    return (
        f'<g><title>{escape(_tooltip(item.pill.summary))}</title>'
        f'<rect class="pill" x="{item.x}" y="{item.y + 0.5}" '
        f'width="{item.width}" height="{PILL_HEIGHT - 1}" rx="6"/>'
        f'<clipPath id="{clip}"><rect x="{ax}" y="{ay}" width="{AVATAR}" '
        f'height="{AVATAR}" rx="2.4"/></clipPath>'
        f'<image href={quoteattr(item.pill.avatar)} x="{ax}" y="{ay}" '
        f'width="{AVATAR}" height="{AVATAR}" clip-path="url(#{clip})"/>'
        f'<text class="name" x="{item.x + TEXT_LEFT}" y="{item.y + 15}">'
        f'{escape(_label(item.pill))}</text></g>'
    )


def render_svg(pills: Sequence[Pill]) -> str:
    """Return the full SVG document for ``pills``, in the given order."""
    placed, rows = _layout(pills)
    height = ROWS_TOP + rows * (PILL_HEIGHT + PILL_GAP) + PILL_GAP
    body = ''.join(_pill_svg(i, item) for i, item in enumerate(placed))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{height}" viewBox="0 0 {WIDTH} {height}">'
        f'<style>{_STYLE}</style>'
        f'<path transform="translate(5 8)" fill="#0366d6" d="{_ICON}"/>'
        f'<text class="title" x="29" y="21">Notable contributions</text>'
        f'{body}</svg>\n'
    )
