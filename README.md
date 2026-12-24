AI systems engineer building zero-dependency agent infrastructure, reliable systems, and low-latency tooling.

## 偷師表

| Priority | Source | What to steal | Target | Status |
|---|---|---|---|---|
| P1 | [awesome-fsm](https://github.com/leonardomso/awesome-fsm) | Explicit transition table + reject invalid transitions | `pure-watchdog` | Planned |
| P1 | [awesome-sre](https://github.com/dastergon/awesome-sre) | 1 alert = 1 action (symptom + auto-heal + next step) | `pure-watchdog` / `netlogd` | Planned |
| P2 | [system-design-primer](https://github.com/donnemartin/system-design-primer) | Back pressure: queue cap + dedupe + `dropped=N` | `chief-discord` / `netlogd` | Planned |
| P2 | [awesome-observability](https://github.com/goabiaryan/awesome-observability) | 1-line trace per delegated run (model, duration, errors, verdict) | `pure` delegation | Planned |
| P3 | [awesome-o11y](https://github.com/pelekh-o/awesome-o11y) | 1 wide JSONL event per watchdog cycle | `pure-watchdog` | Planned |
| Done | [mattpocock/skills](https://github.com/mattpocock/skills) | Frontier grilling, red-first diagnosis, dual-axis review, anti-staleness handoff | `pure` ([d2d8866](https://github.com/ssyuand/pure/commit/d2d8866)) | Shipped |

## Projects

- **[pure](https://github.com/ssyuand/pure)** — Zero-dependency multi-agent control plane and tmux-native runtime workbench (Python stdlib + Rust `std`) with crash-safe FSM snapshots, append-only event replay, and automated rule-drift checks across Antigravity, Claude Code, and Codex.
- **webtop-relay** *(private)* — Cross-border cloud desktop relay over WebRTC UDP with hardware-encoded streaming (`1.14s` connect, `0` lost frames in real CN→TW testing), `systemd` persistence, and live bandwidth observability.
- **LivePilot** *(private)* — Real-time streaming diagnostics desktop client (Rust / Tauri) with an evidence-grounded AI copilot backend.
- **Lead Radar** *(private)* — Multi-stage lead discovery and human-reviewed triage pipeline with SQLite-backed scoring and Discord review.
