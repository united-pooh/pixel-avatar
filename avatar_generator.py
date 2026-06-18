#!/usr/bin/env python3
"""Generate symmetric 5x5 avatar SVGs.

The app writes two files for the same random avatar:
- a static SVG
- an animated SVG that inverts one row every 0.3 seconds
"""

from __future__ import annotations

import argparse
import colorsys
import html
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Sequence


GRID_SIZE = 5
MIN_FILLED = 5
MAX_FILLED = 13
MIN_SIZE = 5
MAX_SIZE = 256
DEFAULT_SIZE = 256
ANIMATION_SECONDS = 1.5
ROW_SECONDS = 0.3
KEY_TIMES = "0;0.2;0.4;0.6;0.8;1"
HEX_COLOR_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")

Matrix = list[list[int]]
Cell = tuple[int, int]
Group = tuple[Cell, ...]


@dataclass(frozen=True)
class AvatarResult:
    static_path: Path
    dynamic_path: Path
    matrix: Matrix
    color: str
    filled_count: int


def symmetry_groups() -> tuple[Group, ...]:
    """Return the selectable cell groups that preserve left-right symmetry."""
    groups: list[Group] = []
    for row in range(GRID_SIZE):
        for col in range((GRID_SIZE + 1) // 2):
            mirror_col = GRID_SIZE - 1 - col
            if col == mirror_col:
                groups.append(((row, col),))
            else:
                groups.append(((row, col), (row, mirror_col)))
    return tuple(groups)


@lru_cache(maxsize=None)
def candidate_group_sets(target_count: int) -> tuple[tuple[int, ...], ...]:
    """Find every symmetry-preserving group set with the requested cell count."""
    groups = symmetry_groups()
    weights = [len(group) for group in groups]
    candidates: list[tuple[int, ...]] = []

    for mask in range(1 << len(groups)):
        total = 0
        selected: list[int] = []
        for index, weight in enumerate(weights):
            if mask & (1 << index):
                total += weight
                selected.append(index)
        if total == target_count:
            candidates.append(tuple(selected))

    return tuple(candidates)


def filled_count(matrix: Sequence[Sequence[int]]) -> int:
    return sum(sum(row) for row in matrix)


def is_left_right_symmetric(matrix: Sequence[Sequence[int]]) -> bool:
    return all(list(row) == list(reversed(row)) for row in matrix)


def generate_matrix(
    rng: random.Random,
    min_filled: int = MIN_FILLED,
    max_filled: int = MAX_FILLED,
) -> Matrix:
    validate_fill_bounds(min_filled, max_filled)
    target_count = rng.randint(min_filled, max_filled)
    candidates = candidate_group_sets(target_count)
    if not candidates:
        raise ValueError(f"cannot build a symmetric grid with {target_count} cells")

    selected = rng.choice(candidates)
    matrix = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    groups = symmetry_groups()
    for group_index in selected:
        for row, col in groups[group_index]:
            matrix[row][col] = 1
    return matrix


def random_color(rng: random.Random) -> str:
    hue = rng.random()
    lightness = rng.uniform(0.35, 0.55)
    saturation = rng.uniform(0.5, 0.85)
    red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
    return f"#{round(red * 255):02x}{round(green * 255):02x}{round(blue * 255):02x}"


def normalize_color(value: str) -> str:
    if not HEX_COLOR_RE.fullmatch(value):
        raise ValueError("color must be a hex value like #4f8cff")
    return value if value.startswith("#") else f"#{value}"


def validate_size(size: int) -> None:
    if not MIN_SIZE <= size <= MAX_SIZE:
        raise ValueError(f"size must be between {MIN_SIZE} and {MAX_SIZE}")


def validate_fill_bounds(min_filled: int, max_filled: int) -> None:
    if min_filled < 0 or max_filled > GRID_SIZE * GRID_SIZE:
        raise ValueError("fill bounds must fit inside the 5x5 grid")
    if min_filled > max_filled:
        raise ValueError("min-filled cannot be greater than max-filled")
    if min_filled < MIN_FILLED or max_filled > MAX_FILLED:
        raise ValueError(f"fill bounds must stay between {MIN_FILLED} and {MAX_FILLED}")


def matrix_lines(matrix: Sequence[Sequence[int]]) -> list[str]:
    return ["".join(str(cell) for cell in row) for row in matrix]


def _svg_header(size: int, title: str, description: str) -> list[str]:
    escaped_title = html.escape(title)
    escaped_description = html.escape(description)
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" '
            f'height="{size}" viewBox="0 0 {GRID_SIZE} {GRID_SIZE}" '
            'shape-rendering="crispEdges">'
        ),
        f"  <title>{escaped_title}</title>",
        f"  <desc>{escaped_description}</desc>",
    ]


def _rect(row: int, col: int, color: str, extra: str = "", closed: bool = True) -> str:
    suffix = f" {extra}" if extra else ""
    end = "/>" if closed else ">"
    return (
        f'  <rect x="{col}" y="{row}" width="1" height="1" '
        f'fill="{color}"{suffix}{end}'
    )


def render_static_svg(matrix: Sequence[Sequence[int]], color: str, size: int) -> str:
    validate_size(size)
    description = "Static 5x5 left-right symmetric avatar. Matrix: " + " ".join(
        matrix_lines(matrix)
    )
    lines = _svg_header(size, "Static avatar", description)
    for row_index, row in enumerate(matrix):
        for col_index, cell in enumerate(row):
            if cell:
                lines.append(_rect(row_index, col_index, color))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def row_animation_values(original_cell: int, active_row: int) -> str:
    values: list[str] = []
    for row_slot in range(GRID_SIZE):
        visible = 1 - original_cell if row_slot == active_row else original_cell
        values.append(str(visible))
    values.append(str(original_cell))
    return ";".join(values)


def render_dynamic_svg(matrix: Sequence[Sequence[int]], color: str, size: int) -> str:
    validate_size(size)
    description = (
        f"Animated 5x5 avatar. One row is inverted every {ROW_SECONDS:g} seconds; "
        f"the five-row cycle lasts {ANIMATION_SECONDS:g} seconds. Matrix: "
        + " ".join(matrix_lines(matrix))
    )
    lines = _svg_header(size, "Animated row-inverting avatar", description)
    for row_index, row in enumerate(matrix):
        for col_index, cell in enumerate(row):
            values = row_animation_values(cell, row_index)
            lines.extend(
                [
                    _rect(
                        row_index,
                        col_index,
                        color,
                        f'opacity="{values.split(";", 1)[0]}"',
                        closed=False,
                    ),
                    (
                        '    <animate attributeName="opacity" '
                        f'dur="{ANIMATION_SECONDS:g}s" repeatCount="indefinite" '
                        f'calcMode="discrete" keyTimes="{KEY_TIMES}" '
                        f'values="{values}"/>'
                    ),
                ]
            )
            lines.append("  </rect>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def build_avatar(
    output_dir: Path,
    name: str,
    size: int = DEFAULT_SIZE,
    seed: str | None = None,
    color: str | None = None,
    min_filled: int = MIN_FILLED,
    max_filled: int = MAX_FILLED,
) -> AvatarResult:
    validate_size(size)
    validate_fill_bounds(min_filled, max_filled)

    rng = random.Random(seed)
    matrix = generate_matrix(rng, min_filled=min_filled, max_filled=max_filled)
    fill_color = normalize_color(color) if color else random_color(rng)
    safe_name = normalize_name(name)

    output_dir.mkdir(parents=True, exist_ok=True)
    static_path = output_dir / f"{safe_name}-static.svg"
    dynamic_path = output_dir / f"{safe_name}-dynamic.svg"
    static_path.write_text(render_static_svg(matrix, fill_color, size), encoding="utf-8")
    dynamic_path.write_text(render_dynamic_svg(matrix, fill_color, size), encoding="utf-8")

    return AvatarResult(
        static_path=static_path,
        dynamic_path=dynamic_path,
        matrix=matrix,
        color=fill_color,
        filled_count=filled_count(matrix),
    )


def normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", name.strip())
    cleaned = cleaned.strip(".-")
    if not cleaned:
        raise ValueError("name must contain at least one filename-safe character")
    return cleaned


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a static SVG and animated SVG avatar."
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("avatars"),
        help="directory for generated SVG files",
    )
    parser.add_argument(
        "-n",
        "--name",
        default="avatar",
        help="base filename for generated SVG files",
    )
    parser.add_argument(
        "-s",
        "--size",
        type=int,
        default=DEFAULT_SIZE,
        help=f"SVG width and height in pixels ({MIN_SIZE}-{MAX_SIZE})",
    )
    parser.add_argument("--seed", help="optional deterministic random seed")
    parser.add_argument("--color", help="optional single fill color, for example #4f8cff")
    parser.add_argument(
        "--min-filled",
        type=int,
        default=MIN_FILLED,
        help=f"minimum filled cells, default {MIN_FILLED}",
    )
    parser.add_argument(
        "--max-filled",
        type=int,
        default=MAX_FILLED,
        help=f"maximum filled cells, default {MAX_FILLED}",
    )
    return parser


def _format_matrix(lines: Iterable[str]) -> str:
    return "\n".join(f"  {line}" for line in lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)
    try:
        result = build_avatar(
            output_dir=args.output_dir,
            name=args.name,
            size=args.size,
            seed=args.seed,
            color=args.color,
            min_filled=args.min_filled,
            max_filled=args.max_filled,
        )
    except ValueError as error:
        parser.error(str(error))

    print("Generated avatar SVGs")
    print(f"  static:  {result.static_path}")
    print(f"  dynamic: {result.dynamic_path}")
    print(f"  color:   {result.color}")
    print(f"  filled:  {result.filled_count}")
    print("  matrix:")
    print(_format_matrix(matrix_lines(result.matrix)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
