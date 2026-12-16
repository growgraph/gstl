# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Check that every cross-reference in the repository resolves.

- ``§N`` or ``§N.M`` names a numbered heading of ``spec/gstl-1.0.md``.
- An appendix cited by its letter names a file ``spec/appendix/<letter>-*.md``.
- A vector's ``section`` is a numbered heading (``6.8``) or the id of a row of
  an appendix table (``F D1``: the row ``D1`` of Appendix F).
- A relative Markdown link or image, or an HTML image source, names a file or
  directory of the repository.

Run from anywhere: ``uv run --script tools/check_refs.py``. Prints each
reference that does not resolve and exits with status 1 if there is one.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "spec" / "gstl-1.0.md"
APPENDIX = ROOT / "spec" / "appendix"
SKIP_DIRS = {".git", ".ruff_cache", ".venv", "__pycache__"}
SUFFIXES = {".md", ".py", ".json"}

HEADING = re.compile(r"^#{1,6} (\d+(?:\.\d+)*)\.? ", re.MULTILINE)
TABLE_ROW_ID = re.compile(r"^\| *([A-Z]+\d+) *\|", re.MULTILINE)
SECTION = re.compile(r"§ ?(\d+(?:\.\d+)*)")
APPENDIX_REF = re.compile(r"\bAppendix ([A-Z])\b")
# link and image targets, badges' outer targets included, and HTML image sources
LINK = re.compile(r"\]\(([^)\s]+)\)|<img\b[^>]*\bsrc=\"([^\"]+)\"")
SECTION_FIELD = re.compile(r"^(?:(\d+(?:\.\d+)*)|([A-Z]) ([A-Z]+\d+))$")


def _files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.suffix in SUFFIXES
        and not SKIP_DIRS.intersection(path.relative_to(ROOT).parts)
    )


def _appendices() -> dict[str, Path]:
    return {path.name[0]: path for path in APPENDIX.glob("[A-Z]-*.md")}


def _line(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def check() -> list[str]:
    sections = set(HEADING.findall(SPEC.read_text(encoding="utf-8")))
    appendices = _appendices()
    rows = {
        letter: set(TABLE_ROW_ID.findall(path.read_text(encoding="utf-8")))
        for letter, path in appendices.items()
    }
    problems: list[str] = []
    for path in _files():
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(ROOT)
        for match in SECTION.finditer(text):
            if match.group(1) not in sections:
                line = _line(text, match.start())
                problems.append(f"{where}:{line}: no section §{match.group(1)}")
        for match in APPENDIX_REF.finditer(text):
            if match.group(1) not in appendices:
                line = _line(text, match.start())
                problems.append(f"{where}:{line}: no Appendix {match.group(1)}")
        if path.suffix == ".md":
            problems.extend(_check_links(path, text))
        if path.parent.name == "vectors" and path.suffix == ".json":
            problems.extend(_check_vectors(path, sections, rows))
    return problems


def _check_links(path: Path, text: str) -> list[str]:
    problems = []
    for match in LINK.finditer(text):
        target = match.group(1) or match.group(2)
        if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            continue
        if not (path.parent / target.split("#", 1)[0]).exists():
            line = _line(text, match.start())
            where = path.relative_to(ROOT)
            problems.append(f"{where}:{line}: broken link {target}")
    return problems


def _check_vectors(
    path: Path, sections: set[str], rows: dict[str, set[str]]
) -> list[str]:
    problems = []
    where = path.relative_to(ROOT)
    for vector in json.loads(path.read_text(encoding="utf-8"))["vectors"]:
        section = vector.get("section", "")
        match = SECTION_FIELD.match(section)
        if match is None:
            resolved = False
        elif match.group(1):
            resolved = match.group(1) in sections
        else:
            resolved = match.group(3) in rows.get(match.group(2), set())
        if not resolved:
            problems.append(f"{where}: vector {vector['id']}: no section {section!r}")
    return problems


def main() -> None:
    problems = check()
    for problem in problems:
        print(problem)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
