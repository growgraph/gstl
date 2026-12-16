# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Build the site that serves the JSON Schemas at their identifiers.

``https://w3id.org/gstl/<path>`` redirects to this site, so ``<path>`` is a
path in it:

- ``<tag>/<file>``: the schema files as tagged, one directory per tag, never
  changed once published;
- ``<line>/<file>``: the files of the newest tag of a specification line, so
  ``1.0/schema.json`` is the ``$id`` of every 1.0 draft and of 1.0 itself.

A tag is ``<major>.<minor>`` or ``<major>.<minor>-draft.<n>``; other tags are
ignored. A release is newer than every draft of its line.

Run from the repository with every tag fetched:
``uv run --script tools/build_site.py OUT``.
"""

import argparse
import html
import re
import subprocess
from pathlib import Path

SCHEMAS = ("schema/gstl-1.0.json", "schema/gstl-1.0-normal.json")
#: The file name a schema is served under, as its ``$id`` names it.
SERVED = {
    "schema/gstl-1.0.json": "schema.json",
    "schema/gstl-1.0-normal.json": "schema-normal.json",
}
TAG = re.compile(r"^(\d+)\.(\d+)(?:-draft\.(\d+))?$")


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def _order(tag: str) -> tuple[int, int, int, int]:
    """Major, minor, then drafts by number before the release."""
    match = TAG.match(tag)
    assert match is not None
    major, minor, draft = match.groups()
    final = draft is None
    return int(major), int(minor), int(final), int(draft or 0)


def _line(tag: str) -> str:
    return ".".join(str(part) for part in _order(tag)[:2])


def _files(tag: str) -> dict[str, str]:
    """The served name and text of each schema file the tag holds."""
    held = set(_git("ls-tree", "-r", "--name-only", tag, "schema").split())
    return {
        SERVED[path]: _git("show", f"{tag}:{path}") for path in SCHEMAS if path in held
    }


def _write(directory: Path, files: dict[str, str]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (directory / name).write_text(text, encoding="utf-8")


def _index(lines: dict[str, str], tags: list[str]) -> str:
    def items(names: list[str], label: dict[str, str] | None = None) -> str:
        return "\n".join(
            f'<li><a href="{html.escape(n)}/schema.json">{html.escape(n)}</a>'
            + (f" ({html.escape(label[n])})" if label else "")
            + "</li>"
            for n in names
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>GSTL JSON Schemas</title></head>
<body>
<h1>GSTL JSON Schemas</h1>
<p>The JSON Schemas of the Graph Schema &amp; Transformation Language, served at
their identifiers <code>https://w3id.org/gstl/&lt;line&gt;/schema.json</code> and
<code>schema-normal.json</code>. The specification:
<a href="https://github.com/growgraph/gstl">github.com/growgraph/gstl</a>.</p>
<h2>Specification lines</h2>
<ul>
{items(sorted(lines), lines)}
</ul>
<h2>Tags</h2>
<ul>
{items(tags)}
</ul>
</body>
</html>
"""


def build(out: Path) -> None:
    tags = sorted(
        (tag for tag in _git("tag", "--list").split() if TAG.match(tag)), key=_order
    )
    newest: dict[str, str] = {}
    for tag in tags:
        files = _files(tag)
        if not files:
            continue
        _write(out / tag, files)
        newest[_line(tag)] = tag
    for line, tag in newest.items():
        _write(out / line, _files(tag))
    published = [tag for tag in tags if (out / tag).is_dir()]
    (out / "index.html").write_text(_index(newest, published), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path, help="Directory to write the site to.")
    build(parser.parse_args().out)


if __name__ == "__main__":
    main()
