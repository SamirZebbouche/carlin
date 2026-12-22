"""The specification's map: the diagram and the table of docs/spec.md reach every specification file."""

import re
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import pytest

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


def sections_of(text: str) -> str:
    """The section numbers a specification file declares under its title."""
    declared = re.search(r"^Sections? ([\d ,and]+) of the \[specification\]", text, re.MULTILINE)
    return ", ".join(re.findall(r"\d+", declared[1])) if declared else ""


def map_problems(entry: str, files: Mapping[str, str]) -> list[str]:
    """What keeps the map from matching the files, given with the sections each one declares."""
    diagram = diagram_of(entry)
    clicks = re.findall(r'^\s*click (\w+) (?:href )?"([^"]*)"', diagram, re.MULTILINE)
    edges = re.findall(r"^\s*(\w+)\b.*-->\s*(\w+)", diagram, re.MULTILINE)
    linked = {box for box, _ in clicks}
    drawn = {*re.findall(r'^\s*(\w+)\["', diagram, re.MULTILINE), *(box for edge in edges for box in edge)}
    roots = {box for box, url in clicks if url == PUBLISHED_DOCS + ENTRY}
    in_diagram = Counter(url.removeprefix(PUBLISHED_DOCS) for _, url in clicks)
    rows = re.findall(r"^\| ([\d, ]+) \| \[[^\]]*\]\(([^)]+)\) \|$", entry, re.MULTILINE)
    in_table = Counter(file for _, file in rows)
    problems = [f"not an absolute link: {url}" for _, url in clicks if not url.startswith(PUBLISHED_DOCS)]
    problems += [f"box without a link: {box}" for box in drawn - linked]
    problems += [f"link without a box: {box}" for box in linked - drawn]
    problems += [f"box no arrow reaches: {box}" for box in drawn - roots - {end for _, end in edges}]
    problems += [f"missing from the diagram: {file}" for file in files.keys() - in_diagram.keys()]
    problems += [f"the diagram links to a missing file: {file}" for file in in_diagram.keys() - files.keys()]
    problems += [f"linked twice in the diagram: {file}" for file, count in in_diagram.items() if count > 1]
    problems += [f"missing from the table: {file}" for file in files.keys() - {ENTRY} - in_table.keys()]
    problems += [f"the table links to a missing file: {file}" for file in in_table.keys() - files.keys()]
    problems += [f"listed twice in the table: {file}" for file, count in in_table.items() if count > 1]
    problems += [
        f"wrong sections in the table: {file}"
        for numbers, file in rows
        if files.get(file, numbers) != numbers
    ]
    return sorted(problems)


def entry_linking(*files: str) -> str:
    """An entry file whose map holds the entry file and the given ones, all in section 1."""
    lines = [f'n0["{ENTRY}"]', f'click n0 href "{PUBLISHED_DOCS}{ENTRY}"']
    for number, file in enumerate(files, start=1):
        lines += [
            f'n{number}["{file}"]',
            f"n0 --> n{number}",
            f'click n{number} href "{PUBLISHED_DOCS}{file}"',
        ]
    diagram = "".join(f"    {line}\n" for line in lines)
    rows = "".join(f"| 1 | [{file}]({file}) |\n" for file in files)
    return f"# Spec\n\n```mermaid\nflowchart LR\n{diagram}```\n\n| Section | File |\n|---|---|\n{rows}"


NIGHT = "spec/night.md"
FILES = {ENTRY: "", NIGHT: "1"}


def test_the_map_reaches_every_specification_file_and_nothing_else() -> None:
    files = {file: sections_of((DOCS / file).read_text(encoding="utf-8")) for file in spec_files(DOCS)}
    assert map_problems((DOCS / ENTRY).read_text(encoding="utf-8"), files) == []


def test_a_map_that_matches_the_files_has_no_problem() -> None:
    assert map_problems(entry_linking(NIGHT), FILES) == []


def test_a_file_missing_from_the_map_is_a_problem() -> None:
    assert map_problems(entry_linking(), FILES) == [
        f"missing from the diagram: {NIGHT}",
        f"missing from the table: {NIGHT}",
    ]


def test_a_link_to_a_missing_file_is_a_problem() -> None:
    assert map_problems(entry_linking(NIGHT), {ENTRY: ""}) == [
        f"the diagram links to a missing file: {NIGHT}",
        f"the table links to a missing file: {NIGHT}",
    ]


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        (f'click n1 href "{PUBLISHED_DOCS}', 'click n1 href "', f"not an absolute link: {NIGHT}"),
        ("n0 --> n1\n", "\n", "box no arrow reaches: n1"),
        ("n0 --> n1\n", "n0 --> n1\n    n0 --> ghost\n", "box without a link: ghost"),
        ("n0 --> n1\n", 'n0 --> n1\n    n0 --> extra("Extra")\n', "box without a link: extra"),
        ("| 1 | [", "| 3 | [", f"wrong sections in the table: {NIGHT}"),
        (
            f"| 1 | [{NIGHT}]({NIGHT}) |\n",
            f"| 1 | [{NIGHT}]({NIGHT}) |\n" * 2,
            f"listed twice in the table: {NIGHT}",
        ),
    ],
)
def test_a_map_that_misleads_is_a_problem(old: str, new: str, problem: str) -> None:
    entry = entry_linking(NIGHT)
    assert old in entry
    assert map_problems(entry.replace(old, new), FILES) == [problem]


def test_a_link_written_without_href_is_read_too() -> None:
    entry = entry_linking(NIGHT).replace("click n1 href", "click n1")
    assert map_problems(entry, FILES) == []
