#!/usr/bin/env python3
r"""Repository linter for EECS 475 LaTeX solutions.

Runs locally via `make lint` and in CI before building PDFs. Checks:
  1. 80-character line limit on .tex, .py, and .c files (skipping verbatim
     environments in .tex files).
  2. Section subfile headers and absence of inline TikZ/pgfplots or
     `mode=buildmissing`.
  3. Standalone figure headers and absence of relative width macros.
  4. Existence of referenced figures, verbatim/data/generated files, scripts,
     and listing range markers (`@@ name_begin` / `@@ name_end`).
  5. Homework-prefixed, globally unique `\label` names across sections.
  6. Absence of tracked build artifacts in Git.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOMEWORK = ROOT / "homework"
SECTIONS_DIR = HOMEWORK / "sections"
FIGURES_DIR = HOMEWORK / "figures"

MAX_LINE_LEN = 80
LINE_CHECK_EXTS = {".tex", ".py", ".c"}
SKIP_DIRS = {".git", ".venv", "build", "__pycache__", "_site"}

VERBATIM_BEGIN_RE = re.compile(r"\\begin\{(verbatim|Verbatim|BVerbatim)\}")
VERBATIM_END_RE = re.compile(r"\\end\{(verbatim|Verbatim|BVerbatim)\}")
STANDALONE_RE = re.compile(r"\\includestandalone(?:\[[^\]]*\])?\{([^}]+)\}")
VERBATIM_INPUT_RE = re.compile(r"\\VerbatimInput(?:\[[^\]]*\])?\{([^}]+)\}")
CODEFILE_RE = re.compile(r"\\codefile\{([^}]+)\}")
LST_INPUT_RE = re.compile(
    r"\\lstinputlisting(?:\[([^\]]*)\])?\{([^}]+)\}", re.DOTALL
)
LINERANGE_RE = re.compile(r"linerange\s*=\s*\{([^}]+)\}")
LST_LABEL_RE = re.compile(r"label\s*=\s*\{?([A-Za-z0-9_:-]+)\}?")
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
HW_PREFIX_RE = re.compile(r"^(hw\d+)")

FORBIDDEN_ARTIFACT_PATTERNS = (
    re.compile(r"^build/"),
    re.compile(r"^homework/solutions\.pdf$"),
    re.compile(r"^homework/figures/.*\.pdf$"),
    re.compile(r"^homework/sections/.*\.pdf$"),
    re.compile(
        r".*\.(aux|log|bbl|blg|bcf|fls|fdb_latexmk|toc|out|synctex\.gz)$"
    ),
    re.compile(r".*-blx\.bib$"),
)


def strip_tex_comment(line: str) -> str:
    """Return the portion of a TeX line before an unescaped `%`."""
    idx = 0
    while idx < len(line):
        if line[idx] == "%":
            # Count preceding backslashes to distinguish \% from \\%.
            bs = 0
            j = idx - 1
            while j >= 0 and line[j] == "\\":
                bs += 1
                j -= 1
            if bs % 2 == 0:
                return line[:idx]
        idx += 1
    return line


def iter_source_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix in LINE_CHECK_EXTS:
            files.append(path)
    return files


def check_line_lengths(errors: list[str]) -> None:
    for path in iter_source_files():
        rel = path.relative_to(ROOT)
        in_verbatim = False
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            if path.suffix == ".tex":
                if VERBATIM_BEGIN_RE.search(line):
                    in_verbatim = True
                    continue
                if VERBATIM_END_RE.search(line):
                    in_verbatim = False
                    continue
                if in_verbatim:
                    continue
            width = len(line.expandtabs(4))
            if width > MAX_LINE_LEN:
                errors.append(
                    f"{rel}:{lineno}: line length {width} > {MAX_LINE_LEN}"
                )


def check_figures(errors: list[str]) -> None:
    for path in sorted(FIGURES_DIR.glob("*.tex")):
        rel = path.relative_to(ROOT)
        lines = path.read_text().splitlines()
        code_lines = [strip_tex_comment(line) for line in lines]
        joined = "\n".join(code_lines)

        if r"\documentclass[tikz]{standalone}" not in joined:
            errors.append(
                f"{rel}:1: figure must use \\documentclass[tikz]{{standalone}}"
            )
        if r"\input{preamble/figures}" not in joined:
            errors.append(
                f"{rel}:1: figure must include \\input{{preamble/figures}}"
            )
        for lineno, code in enumerate(code_lines, 1):
            if r"\textwidth" in code or r"\linewidth" in code:
                errors.append(
                    f"{rel}:{lineno}: use fixed cm dimensions, not "
                    "\\textwidth/\\linewidth, in standalone figures"
                )


def check_sections(errors: list[str]) -> None:
    seen_labels: dict[str, tuple[Path, int]] = {}

    for path in sorted(SECTIONS_DIR.glob("*.tex")):
        rel = path.relative_to(ROOT)
        lines = path.read_text().splitlines()
        code_lines = [strip_tex_comment(line) for line in lines]
        joined = "\n".join(code_lines)

        if r"\documentclass[solutions.tex]{subfiles}" not in joined:
            errors.append(
                f"{rel}:1: section must declare "
                r"\documentclass[solutions.tex]{subfiles}"
            )

        for lineno, code in enumerate(code_lines, 1):
            if r"\setlist[description]" in code:
                errors.append(
                    f"{rel}:{lineno}: do not repeat \\setlist[description] "
                    "(configured globally in preamble/base.tex)"
                )
            if r"\begin{tikzpicture}" in code or r"\begin{axis}" in code:
                errors.append(
                    f"{rel}:{lineno}: extract TikZ/pgfplots to "
                    "homework/figures/ instead of inlining"
                )
            if "mode=buildmissing" in code:
                errors.append(
                    f"{rel}:{lineno}: do not use mode=buildmissing "
                    "(figures are prebuilt via `make figures`)"
                )

            for match in STANDALONE_RE.finditer(code):
                target = match.group(1).strip()
                fig_tex = HOMEWORK / f"{target}.tex"
                if not fig_tex.is_file():
                    errors.append(
                        f"{rel}:{lineno}: missing standalone figure "
                        f"homework/{target}.tex"
                    )

            for match in VERBATIM_INPUT_RE.finditer(code):
                target = match.group(1).strip()
                if not (HOMEWORK / target).is_file():
                    errors.append(
                        f"{rel}:{lineno}: missing \\VerbatimInput file "
                        f"homework/{target}"
                    )

            for match in CODEFILE_RE.finditer(code):
                target = match.group(1).strip()
                if not (HOMEWORK / target).is_file():
                    errors.append(
                        f"{rel}:{lineno}: missing \\codefile target "
                        f"homework/{target}"
                    )

            hw_match = HW_PREFIX_RE.match(path.stem)
            expected_prefix = f"{hw_match.group(1)}:" if hw_match else None
            for match in LABEL_RE.finditer(code):
                label = match.group(1).strip()
                if expected_prefix and expected_prefix not in label:
                    errors.append(
                        f"{rel}:{lineno}: label '{label}' must include "
                        f"prefix '{expected_prefix}'"
                    )
                if label in seen_labels:
                    prev_path, prev_line = seen_labels[label]
                    errors.append(
                        f"{rel}:{lineno}: duplicate label '{label}' "
                        f"(first defined at {prev_path}:{prev_line})"
                    )
                else:
                    seen_labels[label] = (rel, lineno)

        # Multi-line \lstinputlisting check (script existence, labels, markers).
        hw_match = HW_PREFIX_RE.match(path.stem)
        expected_prefix = f"{hw_match.group(1)}:" if hw_match else None
        for match in LST_INPUT_RE.finditer(joined):
            opts = match.group(1) or ""
            target = match.group(2).strip()
            lineno = joined[: match.start()].count("\n") + 1
            lst_label = LST_LABEL_RE.search(opts)
            if lst_label:
                label = lst_label.group(1).strip()
                if expected_prefix and expected_prefix not in label:
                    errors.append(
                        f"{rel}:{lineno}: listing label '{label}' must "
                        f"include prefix '{expected_prefix}'"
                    )
                if label in seen_labels:
                    prev_path, prev_line = seen_labels[label]
                    errors.append(
                        f"{rel}:{lineno}: duplicate label '{label}' "
                        f"(first defined at {prev_path}:{prev_line})"
                    )
                else:
                    seen_labels[label] = (rel, lineno)
            script_path = HOMEWORK / target
            if not script_path.is_file():
                errors.append(
                    f"{rel}:{lineno}: missing \\lstinputlisting file "
                    f"homework/{target}"
                )
                continue

            range_match = LINERANGE_RE.search(opts)
            if range_match:
                script_text = script_path.read_text()
                for part in range_match.group(1).split(","):
                    bounds = part.strip().split("-")
                    if len(bounds) != 2:
                        continue
                    start_m, end_m = bounds[0].strip(), bounds[1].strip()
                    if start_m.isdigit() and end_m.isdigit():
                        errors.append(
                            f"{rel}:{lineno}: use @@ markers instead of line "
                            f"numbers ({start_m}-{end_m}) for {target}"
                        )
                        continue
                    start_idx = script_text.find(f"@@ {start_m}")
                    end_idx = script_text.find(f"@@ {end_m}")
                    if start_idx == -1:
                        errors.append(
                            f"{rel}:{lineno}: marker '@@ {start_m}' not found "
                            f"in homework/{target}"
                        )
                    if end_idx == -1:
                        errors.append(
                            f"{rel}:{lineno}: marker '@@ {end_m}' not found "
                            f"in homework/{target}"
                        )
                    if (
                        start_idx != -1
                        and end_idx != -1
                        and start_idx >= end_idx
                    ):
                        errors.append(
                            f"{rel}:{lineno}: marker '@@ {start_m}' appears "
                            f"after '@@ {end_m}' in homework/{target}"
                        )


def check_tracked_artifacts(errors: list[str]) -> None:
    if not (ROOT / ".git").exists():
        return
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files"],
        capture_output=True,
        text=True,
        check=True,
    )
    for tracked in result.stdout.splitlines():
        for pattern in FORBIDDEN_ARTIFACT_PATTERNS:
            if pattern.match(tracked):
                errors.append(f"{tracked}: build artifact must not be tracked")
                break


def main() -> int:
    errors: list[str] = []
    check_line_lengths(errors)
    check_figures(errors)
    check_sections(errors)
    check_tracked_artifacts(errors)

    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        print(f"\nLint failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print("All lint checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
