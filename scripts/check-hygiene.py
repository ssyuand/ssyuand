#!/usr/bin/env python3
"""Public-repo secret & hygiene scanner for ssyuand/ssyuand (pure stdlib).

Scans tracked repository files (or all non-.git files in a directory without .git)
for:
  1. Leaked Discord / Slack webhook URLs.
  2. Common API tokens & credentials (sk-, ghp_/gho_/ghu_/ghs_/ghr_, github_pat_, AKIA/ASIA).
  3. Private key headers.
  4. Private / CGNAT IPv4 literals (RFC 1918 + RFC 6598).
  5. Stray DEBUG probe tags.

Never echoes matched secret or IP values to stdout/stderr.
"""

from __future__ import annotations

import argparse
import ipaddress
import pathlib
import re
import subprocess
import sys
import tempfile

TEXT_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "webhook_url",
        re.compile(
            r"(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]+"
            r"|hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+"
        ),
    ),
    ("token_sk", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("token_ghp", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("token_github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("token_aws_akia", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "private_key",
        re.compile(r"-----BEGIN " + r"(?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ),
    (
        "debug_tag",
        re.compile(r"\[DE" + r"BUG-(?!\.\.\.\])"),
    ),
)

IPV4_RE = re.compile(r"(?<![0-9.])(\d{1,3}(?:\.\d{1,3}){3})(?![0-9.])")

BLOCKED_IPV4_NETS: tuple[ipaddress.IPv4Network, ...] = (
    ipaddress.IPv4Network("10." + "0.0.0/8"),
    ipaddress.IPv4Network("172." + "16.0.0/12"),
    ipaddress.IPv4Network("192." + "168.0.0/16"),
    ipaddress.IPv4Network("100." + "64.0.0/10"),
)

MAX_BYTES = 5 * 1024 * 1024


def list_target_files(repo_root: pathlib.Path) -> list[pathlib.Path]:
    if (repo_root / ".git").exists():
        res = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files", "-z"],
            check=True,
            capture_output=True,
        )
        return [
            repo_root / raw.decode("utf-8", errors="surrogateescape")
            for raw in res.stdout.split(b"\0")
            if raw
        ]
    files: list[pathlib.Path] = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.relative_to(repo_root).parts:
            continue
        files.append(path)
    return files


def scan_text(rel_path: str, text: str) -> list[str]:
    findings: list[str] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for rule_name, pattern in TEXT_RULES:
            if pattern.search(line):
                findings.append(
                    f"{rule_name}:{rel_path}:{line_no} "
                    "| fix=remove secret/IP/debug tag and rotate if leaked"
                )
        for m in IPV4_RE.finditer(line):
            candidate = m.group(1)
            try:
                addr = ipaddress.IPv4Address(candidate)
            except ipaddress.AddressValueError:
                continue
            if any(addr in net for net in BLOCKED_IPV4_NETS):
                findings.append(
                    f"private_or_cgnat_ipv4:{rel_path}:{line_no} "
                    "| fix=replace private/CGNAT IPv4 literal with placeholder"
                )
                break
    return findings


def scan_files(repo_root: pathlib.Path, paths: list[pathlib.Path]) -> tuple[int, list[str]]:
    scanned = 0
    errors: list[str] = []
    for path in paths:
        if not path.is_file() or path.is_symlink():
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                continue
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\0" in raw[:8192]:
            continue
        text = raw.decode("utf-8", errors="replace")
        try:
            rel = path.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            rel = path.as_posix()
        scanned += 1
        errors.extend(scan_text(rel, text))
    return scanned, errors


def run_selftest() -> int:
    # Build synthetic fixtures dynamically so this file never triggers scanners.
    clean_sample = (
        "# Sample\n"
        "Public DNS 8.8.8.8 and RFC 5737 doc IP 203.0.113.10 are fine.\n"
        "Version v1.10.2.3 and word task-" + ("a" * 24) + " are fine.\n"
        "Discussing a private key concept without a PEM header is fine.\n"
        "Doc placeholder `[DE" + "BUG-...]` is fine.\n"
    )
    neg_cases: list[tuple[str, str]] = [
        (
            "webhook_url",
            "https://discord.com/api/webhooks/1234567890/" + ("x" * 24),
        ),
        (
            "webhook_url",
            "https://hooks.slack.com/services/T00000000/B00000000/" + ("Z" * 24),
        ),
        (
            "token_sk",
            "sk-" + ("a" * 24),
        ),
        (
            "token_ghp",
            "ghp_" + ("B" * 36),
        ),
        (
            "token_github_pat",
            "github_pat_" + ("C" * 28),
        ),
        (
            "token_aws_akia",
            "AKIA" + "0123456789ABCDEF",
        ),
        (
            "private_key",
            "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
        ),
        (
            "private_or_cgnat_ipv4",
            "host=" + "10." + "20.30.40",
        ),
        (
            "private_or_cgnat_ipv4",
            "host=" + "172." + "16.5.4",
        ),
        (
            "private_or_cgnat_ipv4",
            "host=" + "192." + "168.1.1",
        ),
        (
            "private_or_cgnat_ipv4",
            "host=" + "100." + "64.0.1",
        ),
        (
            "debug_tag",
            "note [DE" + "BUG-123] left behind",
        ),
    ]

    with tempfile.TemporaryDirectory(prefix="hygiene-selftest-") as td:
        root = pathlib.Path(td)

        # Positive: clean file passes.
        clean_file = root / "clean.md"
        clean_file.write_text(clean_sample, encoding="utf-8")
        _, errs = scan_files(root, [clean_file])
        if errs:
            print(f"SELFTEST_FAIL pos: {errs}", file=sys.stderr)
            return 1

        # Negative: each rule catches its fixture and never leaks the raw secret/IP.
        for expected_rule, payload in neg_cases:
            f = root / "bad.txt"
            f.write_text(payload + "\n", encoding="utf-8")
            _, errs = scan_files(root, [f])
            if not any(e.startswith(f"{expected_rule}:bad.txt:1 | fix=") for e in errs):
                print(
                    f"SELFTEST_FAIL neg:{expected_rule}: got {errs}",
                    file=sys.stderr,
                )
                return 1
            if any(payload in e for e in errs):
                print(
                    f"SELFTEST_FAIL leak:{expected_rule}: raw value echoed",
                    file=sys.stderr,
                )
                return 1

        # Mutation: inject -> fail, sanitize -> pass.
        mut = root / "mut.md"
        mut.write_text("# clean\n", encoding="utf-8")
        _, errs = scan_files(root, [mut])
        if errs:
            print(f"SELFTEST_FAIL mut_before: {errs}", file=sys.stderr)
            return 1
        mut.write_text("key=" + "ghp_" + ("M" * 36) + "\n", encoding="utf-8")
        _, errs = scan_files(root, [mut])
        if not any(e.startswith("token_ghp:mut.md:1 ") for e in errs):
            print(f"SELFTEST_FAIL mut_injected: {errs}", file=sys.stderr)
            return 1
        mut.write_text("# clean again\n", encoding="utf-8")
        _, errs = scan_files(root, [mut])
        if errs:
            print(f"SELFTEST_FAIL mut_restored: {errs}", file=sys.stderr)
            return 1

    print(f"HYGIENE_SELFTEST_OK positive=1 negative={len(neg_cases)} mutation=1")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan repository files for secrets, private IPs, and debug tags")
    parser.add_argument("--repo", default=str(pathlib.Path(__file__).resolve().parents[1]))
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("files", nargs="*", help="Optional explicit files to scan")
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    repo_root = pathlib.Path(args.repo).resolve()
    paths = [pathlib.Path(p).resolve() for p in args.files] if args.files else list_target_files(repo_root)
    scanned, errors = scan_files(repo_root, paths)
    if errors:
        for e in errors:
            print(e, file=sys.stderr)
        print(f"HYGIENE_FAIL files={scanned} findings={len(errors)}", file=sys.stderr)
        return 1
    print(f"HYGIENE_OK files={scanned} rules={len(TEXT_RULES) + 1}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
