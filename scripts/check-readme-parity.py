#!/usr/bin/env python3
"""README parity & public-link hygiene checker for ssyuand/ssyuand (pure stdlib).

Checks between README.md (primary Traditional Chinese) and README.en.md (secondary English):
  1. Exact same H2/H3 heading level sequence (same count & nesting order).
  2. Exact same set of external URLs and relative links (excluding the zh-TW/EN toggle).
  3. Zero broken relative file links (every local path exists on disk).
  4. Zero links pointing to private `ssyuand/interview-prep`.
  5. Emits actionable ` | fix=` hints on every failure.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tempfile

HEADING_RE = re.compile(r"^(#{2,3})\s+.+$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
TOGGLE_TARGETS = {"README.md", "README.en.md"}
PRIVATE_REPO_SUBSTR = "github.com/ssyuand/interview-prep"


def strip_inline_code(line: str) -> str:
    """Replace inline backtick spans with spaces while preserving line text."""
    out: list[str] = []
    n = len(line)
    i = 0
    while i < n:
        if line[i] != "`":
            out.append(line[i])
            i += 1
            continue
        j = i
        while j < n and line[j] == "`":
            j += 1
        tick_len = j - i
        needle = line[i:j]
        search_from = j
        close = -1
        while True:
            pos = line.find(needle, search_from)
            if pos == -1:
                break
            after = pos + tick_len
            if after < n and line[after] == "`":
                while after < n and line[after] == "`":
                    after += 1
                search_from = after
                continue
            close = pos
            break
        if close != -1:
            out.append(" " * (close + tick_len - i))
            i = close + tick_len
        else:
            out.append(needle)
            i = j
    return "".join(out)


def strip_markdown_code(text: str) -> list[str]:
    """Strip fenced code blocks (tracking exact opening fence length) and inline code."""
    result: list[str] = []
    fence_len = 0
    for line in text.splitlines():
        lead = len(line) - len(line.lstrip(" "))
        if fence_len > 0:
            if lead <= 3:
                after = line[lead:]
                run = len(after) - len(after.lstrip("`"))
                if run >= fence_len and after[run:].strip() == "":
                    fence_len = 0
            result.append("")
            continue
        if lead <= 3:
            after = line[lead:]
            run = len(after) - len(after.lstrip("`"))
            if run >= 3 and "`" not in after[run:]:
                fence_len = run
                result.append("")
                continue
        result.append(strip_inline_code(line))
    return result


def extract_heading_levels(text: str) -> list[str]:
    levels: list[str] = []
    for line in strip_markdown_code(text):
        m = HEADING_RE.match(line)
        if m:
            levels.append(m.group(1))
    return levels


def extract_links(text: str) -> list[str]:
    links: list[str] = []
    for line in strip_markdown_code(text):
        for url in MD_LINK_RE.findall(line):
            clean = url.split("#", 1)[0] if not url.startswith("http") else url
            if clean in TOGGLE_TARGETS or not clean:
                continue
            links.append(clean)
    return links


def check_parity(repo_root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    zh_path = repo_root / "README.md"
    en_path = repo_root / "README.en.md"

    if not zh_path.is_file():
        return [f"missing README.md at {zh_path} | fix=restore README.md"]
    if not en_path.is_file():
        return [f"missing README.en.md at {en_path} | fix=restore README.en.md"]

    zh_text = zh_path.read_text(encoding="utf-8")
    en_text = en_path.read_text(encoding="utf-8")

    # 1. Heading structure parity (exact H2/H3 sequence).
    zh_h = extract_heading_levels(zh_text)
    en_h = extract_heading_levels(en_text)
    if zh_h != en_h:
        errors.append(
            f"heading_mismatch: README.md={zh_h} README.en.md={en_h} "
            "| fix=align H2/H3 section count and order across both READMEs"
        )

    # 2. Link set parity.
    zh_links = extract_links(zh_text)
    en_links = extract_links(en_text)
    zh_set = set(zh_links)
    en_set = set(en_links)
    only_zh = sorted(zh_set - en_set)
    only_en = sorted(en_set - zh_set)
    if only_zh:
        errors.append(
            f"links_only_in_zh: {only_zh} "
            "| fix=add matching links to README.en.md or remove from README.md"
        )
    if only_en:
        errors.append(
            f"links_only_in_en: {only_en} "
            "| fix=add matching links to README.md or remove from README.en.md"
        )

    # 3 & 4. Check private repo links and relative link existence in both files.
    for fname, links in (("README.md", zh_links), ("README.en.md", en_links)):
        for link in sorted(set(links)):
            if PRIVATE_REPO_SUBSTR in link.lower():
                errors.append(
                    f"private_repo_link:{fname}:{link} "
                    "| fix=replace private interview-prep link with public URL or remove it"
                )
            elif not link.startswith(("http://", "https://", "mailto:", "#")):
                target = (repo_root / link).resolve()
                if not target.exists():
                    errors.append(
                        f"broken_relative_link:{fname}:{link} "
                        "| fix=fix path or create the referenced file"
                    )

    return errors


def run_selftest() -> int:
    def mk_base(td: pathlib.Path, zh: str, en: str, create_note: bool = True) -> None:
        if create_note:
            (td / "notes").mkdir(parents=True, exist_ok=True)
            (td / "notes/a.md").write_text("# a\n", encoding="utf-8")
        (td / "README.md").write_text(zh, encoding="utf-8")
        (td / "README.en.md").write_text(en, encoding="utf-8")

    ok_zh = (
        "**繁體中文** · [English](README.en.md)\n\n"
        "## 專案\n- [pure](https://github.com/ssyuand/pure)\n\n"
        "## 筆記\n- [A](notes/a.md)\n\n"
        "### 演講\n- [YT](https://www.youtube.com/watch?v=abc)\n"
    )
    ok_en = (
        "[繁體中文](README.md) · **English**\n\n"
        "## Projects\n- [pure](https://github.com/ssyuand/pure)\n\n"
        "## Notes\n- [A](notes/a.md)\n\n"
        "### Talks\n- [YT](https://www.youtube.com/watch?v=abc)\n"
    )

    # Positive: synced pair passes.
    with tempfile.TemporaryDirectory(prefix="parity-pos-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_zh, ok_en)
        errs = check_parity(p)
        if errs:
            print(f"SELFTEST_FAIL pos: {errs}", file=sys.stderr)
            return 1

    # Negative 1: missing section in en.
    with tempfile.TemporaryDirectory(prefix="parity-neg-sec-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_zh, "[繁體中文](README.md) · **English**\n\n## Projects\n- [pure](https://github.com/ssyuand/pure)\n")
        errs = check_parity(p)
        if not any(e.startswith("heading_mismatch:") and " | fix=" in e for e in errs):
            print(f"SELFTEST_FAIL neg_section: {errs}", file=sys.stderr)
            return 1

    # Negative 2: drifted URL.
    with tempfile.TemporaryDirectory(prefix="parity-neg-url-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_zh, ok_en.replace("v=abc", "v=xyz"))
        errs = check_parity(p)
        if not any(e.startswith("links_only_in_zh:") for e in errs) or not any(e.startswith("links_only_in_en:") for e in errs):
            print(f"SELFTEST_FAIL neg_url: {errs}", file=sys.stderr)
            return 1

    # Negative 3: private interview-prep link.
    with tempfile.TemporaryDirectory(prefix="parity-neg-priv-") as td:
        p = pathlib.Path(td)
        priv_line = "\n- [Leak](https://github.com/ssyuand/interview-prep/blob/main/x.md)\n"
        mk_base(p, ok_zh + priv_line, ok_en + priv_line)
        errs = check_parity(p)
        if not any(e.startswith("private_repo_link:") for e in errs):
            print(f"SELFTEST_FAIL neg_priv: {errs}", file=sys.stderr)
            return 1

    # Negative 4: broken relative link.
    with tempfile.TemporaryDirectory(prefix="parity-neg-rel-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_zh, ok_en, create_note=False)
        errs = check_parity(p)
        if not any(e.startswith("broken_relative_link:") for e in errs):
            print(f"SELFTEST_FAIL neg_rel: {errs}", file=sys.stderr)
            return 1

    # Positive 2: inline backticked example link and 4-backtick nested fence ignored.
    with tempfile.TemporaryDirectory(prefix="parity-pos-code-") as td:
        p = pathlib.Path(td)
        zh_code = ok_zh + (
            "\n範例：`[leak](https://github.com/ssyuand/interview-prep/blob/main/x.md)`\n"
            "````md\n```bash\necho hi\n```\n## Not A Heading\n````\n"
        )
        mk_base(p, zh_code, ok_en)
        errs = check_parity(p)
        if errs:
            print(f"SELFTEST_FAIL pos_code: {errs}", file=sys.stderr)
            return 1

    print("SELFTEST_OK positive=2 negative=4")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify zh-TW / EN README parity and link hygiene")
    parser.add_argument("--repo", default=str(pathlib.Path(__file__).resolve().parents[1]))
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    errors = check_parity(pathlib.Path(args.repo).resolve())
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        print(f"README_PARITY FAIL errors={len(errors)}", file=sys.stderr)
        return 1
    print("README_PARITY PASS errors=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
