"""The specification's map: the diagram and the table of docs/spec.md reach every specification file."""

import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

DOCS = Path(__file__).parents[1] / "docs"
ENTRY = "spec.md"
# GitHub draws a diagram in a frame of its own, where a relative link leads nowhere: its links are absolute.
PUBLISHED_DOCS = "https://github.com/SamirZebbouche/carlin/blob/main/docs/"


def spec_files(docs: Path) -> set[str]:
    """The specification's files, relative to the documentation folder."""
    return {ENTRY, *(path.relative_to(docs).as_posix() for path in (docs / "spec").rglob("*.md"))}


def diagram_of(entry: str) -> str:
    diagrams = re.findall(r"^```mermaid\n(.*?)^```", entry, re.MULTILINE | re.DOTALL)
    assert len(diagrams) == 1, "the entry file holds one Mermaid diagram"
    return str(diagrams[0])


def map_problems(entry: str, files: Iterable[str]) -> list[str]:
    """What keeps the map from matching the files: a file it misses, or a link to a file that is not there."""
    diagram = diagram_of(entry)
    links: dict[str, str] = dict(re.findall(r'^\s*click (\w+) href "([^"]*)"', diagram, re.MULTILINE))
    drawn = set(re.findall(r'^\s*(\w+)\["', diagram, re.MULTILINE))
    in_diagram = Counter(url.removeprefix(PUBLISHED_DOCS) for url in links.values())
    in_table = Counter(re.findall(r"^\|.*\]\(([^)]+)\) \|$", entry, re.MULTILINE))
    expected = set(files)
    problems = [f"box without a link: {box}" for box in drawn - links.keys()]
    problems += [f"link without a box: {box}" for box in links.keys() - drawn]
    problems += [f"missing from the diagram: {file}" for file in expected - in_diagram.keys()]
    problems += [f"the diagram links to a missing file: {file}" for file in in_diagram.keys() - expected]
    problems += [f"linked twice in the diagram: {file}" for file, count in in_diagram.items() if count > 1]
    problems += [f"missing from the table: {file}" for file in expected - {ENTRY} - in_table.keys()]
    problems += [f"the table links to a missing file: {file}" for file in in_table.keys() - expected]
    return sorted(problems)


def entry_linking(*files: str) -> str:
    boxes = "".join(f'    n{number}["{file}"]\n' for number, file in enumerate(files))
    clicks = "".join(
        f'    click n{number} href "{PUBLISHED_DOCS}{file}"\n' for number, file in enumerate(files)
    )
    rows = "".join(f"| 1 | [{file}]({file}) |\n" for file in files if file != ENTRY)
    return f"# Spec\n\n```mermaid\nflowchart LR\n{boxes}{clicks}```\n\n| Section | File |\n|---|---|\n{rows}"


def test_the_map_reaches_every_specification_file_and_nothing_else() -> None:
    assert map_problems((DOCS / ENTRY).read_text(encoding="utf-8"), spec_files(DOCS)) == []


def test_a_map_that_matches_the_files_has_no_problem() -> None:
    assert map_problems(entry_linking(ENTRY, "spec/night.md"), {ENTRY, "spec/night.md"}) == []


def test_a_file_missing_from_the_map_is_a_problem() -> None:
    assert map_problems(entry_linking(ENTRY), {ENTRY, "spec/night.md"}) == [
        "missing from the diagram: spec/night.md",
        "missing from the table: spec/night.md",
    ]


def test_a_link_to_a_missing_file_is_a_problem() -> None:
    assert map_problems(entry_linking(ENTRY, "spec/gone.md"), {ENTRY}) == [
        "the diagram links to a missing file: spec/gone.md",
        "the table links to a missing file: spec/gone.md",
    ]


def test_a_box_without_a_link_is_a_problem() -> None:
    entry = entry_linking(ENTRY).replace(
        "```mermaid\nflowchart LR\n", '```mermaid\nflowchart LR\n    x["X"]\n'
    )
    assert map_problems(entry, {ENTRY}) == ["box without a link: x"]
