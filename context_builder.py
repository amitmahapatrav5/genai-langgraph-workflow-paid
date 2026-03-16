"""
code_to_markdown.py
--------------------
Aggregates source files from a project into a single Markdown file (code.md).

Usage:
    python code_to_markdown.py                        # uses current dir + code.md
    python code_to_markdown.py /path/to/project       # custom source dir
    python code_to_markdown.py /path/to/project out.md  # custom source + output

What gets included:
  - All .py files found recursively under the source directory
  - Any extra files listed in EXTRA_FILES (matched by filename anywhere in the tree,
    or by relative path from the source root)
"""

import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration – add or remove filenames / relative paths as needed
# ---------------------------------------------------------------------------
EXTRA_FILES: list[str] = [
    "Dockerfile.*",
    "docker-compose.yml",
    "langgraph.json",
    "pyproject.toml",
    ".env.example",
    ".python-version",
]
# ---------------------------------------------------------------------------


def get_language(path: Path) -> str:
    """Return a fenced-code language tag for syntax highlighting."""
    mapping = {
        ".py":      "python",
        ".json":    "json",
        ".toml":    "toml",
        ".yaml":    "yaml",
        ".yml":     "yaml",
        ".env":     "dotenv",
        ".txt":     "text",
        ".md":      "markdown",
        ".sh":      "bash",
        ".ts":      "typescript",
        ".js":      "javascript",
    }
    return mapping.get(path.suffix.lower(), "text")


def build_tree(root: Path, exclude_files: set[Path]) -> list[str]:
    """
    Return a list of lines representing the full directory tree under *root*,
    skipping hidden directories (like .git, .venv, __pycache__) and the
    output file itself.
    """
    SKIP_DIRS = {
        ".git", ".venv", "venv", "__pycache__", ".mypy_cache",
        ".pytest_cache", ".ruff_cache", "node_modules", ".tox",
        "dist", "build", "*.egg-info",
    }

    lines: list[str] = [f"{root.name}/"]

    def _walk(directory: Path, prefix: str) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except PermissionError:
            return

        # filter out hidden dirs and known noise dirs
        entries = [
            e for e in entries
            if not (e.is_dir() and (e.name.startswith(".") or e.name in SKIP_DIRS
                                    or e.name.endswith(".egg-info")))
        ]

        for i, entry in enumerate(entries):
            connector = "└── " if i == len(entries) - 1 else "├── "
            if entry.resolve() in exclude_files:
                continue
            lines.append(f"{prefix}{connector}{entry.name}{'/' if entry.is_dir() else ''}")
            if entry.is_dir():
                extension = "    " if i == len(entries) - 1 else "│   "
                _walk(entry, prefix + extension)

    _walk(root, "")
    return lines


def collect_files(root: Path, output_file: Path) -> list[Path]:
    """
    Collect all .py files plus any EXTRA_FILES found under *root*.
    Excludes the output file and this script itself.
    """
    this_script = Path(__file__).resolve()
    excluded = {output_file.resolve(), this_script}

    found: list[Path] = []
    seen: set[Path] = set()

    # --- 1. All Python files ---
    for path in sorted(root.rglob("*.py")):
        resolved = path.resolve()
        if resolved not in excluded and resolved not in seen:
            # skip hidden / noise directories anywhere in the path
            parts = path.relative_to(root).parts
            if any(p.startswith(".") or p in {"__pycache__", "venv", ".venv",
                                               "node_modules"} for p in parts):
                continue
            found.append(path)
            seen.add(resolved)

    # --- 2. Extra files (matched by name or relative path) ---
    for pattern in EXTRA_FILES:
        pattern_path = Path(pattern)
        # Try as a relative path from root first
        candidate = root / pattern_path
        if candidate.exists() and candidate.resolve() not in seen:
            found.append(candidate)
            seen.add(candidate.resolve())
            continue

        # Fall back: search the whole tree by filename
        for path in sorted(root.rglob(pattern_path.name)):
            resolved = path.resolve()
            if resolved not in excluded and resolved not in seen:
                found.append(path)
                seen.add(resolved)

    return found


def write_markdown(source_dir: Path, output_file: Path) -> None:
    files = collect_files(source_dir, output_file)
    excluded_for_tree = {output_file.resolve(), Path(__file__).resolve()}
    tree_lines = build_tree(source_dir, excluded_for_tree)

    with output_file.open("w", encoding="utf-8") as out:
        # ── Project tree ──────────────────────────────────────────────────
        out.write("# Project Structure\n\n")
        out.write("```\n")
        out.write("\n".join(tree_lines))
        out.write("\n```\n\n")

        # ── File contents ─────────────────────────────────────────────────
        out.write("# Source Files\n\n")
        for file_path in files:
            try:
                rel = file_path.relative_to(source_dir)
            except ValueError:
                rel = file_path

            lang = get_language(file_path)
            out.write(f"## `{rel}`\n\n")
            out.write(f"```{lang}\n")
            try:
                out.write(file_path.read_text(encoding="utf-8", errors="replace"))
            except OSError as exc:
                out.write(f"# Could not read file: {exc}\n")
            out.write("\n```\n\n")

    print(f"✅  Written {len(files)} file(s) → {output_file}")
    print(f"    Source : {source_dir}")
    print(f"    Output : {output_file}")


def main() -> None:
    args = sys.argv[1:]

    source_dir  = Path(args[0]).resolve() if len(args) >= 1 else Path.cwd()
    output_file = Path(args[1]).resolve() if len(args) >= 2 else Path.cwd() / "code.md"

    if not source_dir.is_dir():
        print(f"❌  Source directory not found: {source_dir}", file=sys.stderr)
        sys.exit(1)

    write_markdown(source_dir, output_file)


if __name__ == "__main__":
    main()