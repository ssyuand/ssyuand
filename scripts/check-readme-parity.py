#!/usr/bin/env python3
"""README parity & public-link hygiene checker for ssyuand/ssyuand (pure stdlib).

Checks between README.md and README.zh-TW.md:
  1. Exact same H2/H3 heading level sequence (same count & nesting order).
  2. Exact same set of external URLs and relative links (excluding the EN/zh-TW toggle).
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
TOGGLE_TARGETS = {"README.md", "README.zh-TW.md"}
PRIVATE_REPO_SUBSTR = "github.com/ssyuand/interview-prep"


def extract_heading_levels(text: str) -> list[str]:
    levels: list[str] = []
    in_fence = False
    for line in text.splitlines():
        s = line.lstrip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            levels.append(m.group(1))
    return levels


def extract_links(text: str) -> list[str]:
    links: list[str] = []
    in_fence = False
    for line in text.splitlines():
        s = line.lstrip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for url in MD_LINK_RE.findall(line):
            clean = url.split("#", 1)[0] if not url.startswith("http") else url
            if clean in TOGGLE_TARGETS or not clean:
                continue
            links.append(clean)
    return links


def check_parity(repo_root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    en_path = repo_root / "README.md"
    zh_path = repo_root / "README.zh-TW.md"

    if not en_path.is_file():
        return [f"missing README.md at {en_path} | fix=restore README.md"]
    if not zh_path.is_file():
        return [f"missing README.zh-TW.md at {zh_path} | fix=restore README.zh-TW.md"]

    en_text = en_path.read_text(encoding="utf-8")
    zh_text = zh_path.read_text(encoding="utf-8")

    # 1. Heading structure parity (exact H2/H3 sequence).
    en_h = extract_heading_levels(en_text)
    zh_h = extract_heading_levels(zh_text)
    if en_h != zh_h:
        errors.append(
            f"heading_mismatch: README.md={en_h} README.zh-TW.md={zh_h} "
            "| fix=align H2/H3 section count and order across both READMEs"
        )

    # 2. Link set parity.
    en_links = extract_links(en_text)
    zh_links = extract_links(zh_text)
    en_set = set(en_links)
    zh_set = set(zh_links)
    only_en = sorted(en_set - zh_set)
    only_zh = sorted(zh_set - en_set)
    if only_en:
        errors.append(
            f"links_only_in_en: {only_en} "
            "| fix=add matching links to README.zh-TW.md or remove from README.md"
        )
    if only_zh:
        errors.append(
            f"links_only_in_zh: {only_zh} "
            "| fix=add matching links to README.md or remove from README.zh-TW.md"
        )

    # 3 & 4. Check private repo links and relative link existence in both files.
    for fname, links in (("README.md", en_links), ("README.zh-TW.md", zh_links)):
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
    def mk_base(td: pathlib.Path, en: str, zh: str, create_note: bool = True) -> None:
        if create_note:
            (td / "notes").mkdir(parents=True, exist_ok=True)
            (td / "notes/a.md").write_text("# a\n", encoding="utf-8")
        (td / "README.md").write_text(en, encoding="utf-8")
        (td / "README.zh-TW.md").write_text(zh, encoding="utf-8")

    ok_en = (
        "**English** · [繁體中文](README.zh-TW.md)\n\n"
        "## Projects\n- [pure](https://github.com/ssyuand/pure)\n\n"
        "## Notes\n- [A](notes/a.md)\n\n"
        "### Talks\n- [YT](https://www.youtube.com/watch?v=abc)\n"
    )
    ok_zh = (
        "[English](README.md) · **繁體中文**\n\n"
        "## 專案\n- [pure](https://github.com/ssyuand/pure)\n\n"
        "## 筆記\n- [A](notes/a.md)\n\n"
        "### 演講\n- [YT](https://www.youtube.com/watch?v=abc)\n"
    )

    # Positive: synced pair passes.
    with tempfile.TemporaryDirectory(prefix="parity-pos-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_en, ok_zh)
        errs = check_parity(p)
        if errs:
            print(f"SELFTEST_FAIL pos: {errs}", file=sys.stderr)
            return 1

    # Negative 1: missing section in zh.
    with tempfile.TemporaryDirectory(prefix="parity-neg-sec-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_en, "[English](README.md) · **繁體中文**\n\n## 專案\n- [pure](https://github.com/ssyuand/pure)\n")
        errs = check_parity(p)
        if not any(e.startswith("heading_mismatch:") and " | fix=" in e for e in errs):
            print(f"SELFTEST_FAIL neg_section: {errs}", file=sys.stderr)
            return 1

    # Negative 2: drifted URL.
    with tempfile.TemporaryDirectory(prefix="parity-neg-url-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_en, ok_zh.replace("v=abc", "v=xyz"))
        errs = check_parity(p)
        if not any(e.startswith("links_only_in_en:") for e in errs) or not any(e.startswith("links_only_in_zh:") for e in errs):
            print(f"SELFTEST_FAIL neg_url: {errs}", file=sys.stderr)
            return 1

    # Negative 3: private interview-prep link.
    with tempfile.TemporaryDirectory(prefix="parity-neg-priv-") as td:
        p = pathlib.Path(td)
        priv_line = "\n- [Leak](https://github.com/ssyuand/interview-prep/blob/main/x.md)\n"
        mk_base(p, ok_en + priv_line, ok_zh + priv_line)
        errs = check_parity(p)
        if not any(e.startswith("private_repo_link:") for e in errs):
            print(f"SELFTEST_FAIL neg_priv: {errs}", file=sys.stderr)
            return 1

    # Negative 4: broken relative link.
    with tempfile.TemporaryDirectory(prefix="parity-neg-rel-") as td:
        p = pathlib.Path(td)
        mk_base(p, ok_en, ok_zh, create_note=False)
        errs = check_parity(p)
        if not any(e.startswith("broken_relative_link:") for e in errs):
            print(f"SELFTEST_FAIL neg_rel: {errs}", file=sys.stderr)
            return 1

    print("SELFTEST_OK positive=1 negative=4")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify EN / zh-TW README parity and link hygiene")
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
