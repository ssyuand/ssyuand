> **有限狀態機（FSM v2）+ 冪等性（`f(f(x)) = f(x)`）+ 原子快照 + 窮舉模型檢查器 + Observability**

AI systems engineer building zero-dependency agent infrastructure, reliable systems, and low-latency tooling.

## 偷師表

| Priority | Source | What to steal | Target | Status |
|---|---|---|---|---|
| Done | [mattpocock/skills](https://github.com/mattpocock/skills) | Frontier grilling, red-first diagnosis, dual-axis review, anti-staleness handoff | `pure` ([d2d8866](https://github.com/ssyuand/pure/commit/d2d8866)) | Shipped · [報告](notes/steal-report-20261224.md) |
| Done | [cobusgreyling/loop-engineering](https://github.com/cobusgreyling/loop-engineering) | 3-strike circuit breaker + adversarial verifier | `pure` ([7b021ac](https://github.com/ssyuand/pure/commit/7b021ac)) | Shipped |

## Projects

- **[pure](https://github.com/ssyuand/pure)** — Zero-dependency multi-agent control plane and tmux-native runtime workbench (Python stdlib + Rust `std`) with crash-safe FSM snapshots, append-only event replay, and automated rule-drift checks across Antigravity, Claude Code, and Codex.
- **webtop-relay** *(private)* — Cross-border cloud desktop relay over WebRTC UDP with hardware-encoded streaming (`1.14s` connect, `0` lost frames in real CN→TW testing), `systemd` persistence, and live bandwidth observability.
- **LivePilot** *(private)* — Real-time streaming diagnostics desktop client (Rust / Tauri) with an evidence-grounded AI copilot backend.
- **Lead Radar** *(private)* — Multi-stage lead discovery and human-reviewed triage pipeline with SQLite-backed scoring and Discord review.
