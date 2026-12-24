# Syuan

AI systems engineer · Python (~75K lines) · Rust (~71K lines) · TypeScript · Linux · systemd · Docker · WebRTC · TLS

## Projects

**[pure](https://github.com/ssyuand/pure)** — Zero-dependency AI agent control plane and multi-agent runtime workbench (Antigravity, Claude Code, Codex).

- Shares one `AGENTS.md` across agent harnesses with automated drift checks; tmux-native runtime.
- **Python stdlib (`chief-discord.py`)** — **40/40** PASS: FSM v2, atomic `0600` snapshots, append-only `state-events.jsonl` replay, self-healing Reconciler, and macOS `launchd` support.
- **Rust `std` (`edition = "2024"`, zero external crates)**:
  - `pure-fsm` (**20/20** unit + **1/1** `compile_fail,E0599` doctest PASS, `797 KB` release binary) — Typestate Pattern (`Machine<S>`), RAII `TaskGuard` (`Drop`), exhaustive BFS model checker (`6` states, `24` edges, `39` two-task interleavings).
  - `pure-discord` (**41/41** PASS, `0` clippy warnings, `1.3 MB` release binary) — RFC 6455 WebSocket codec, SHA-1/Base64, `flock` RAII, `CurlTransport` stdin-auth, `openssl s_client` TLS Gateway v10 daemon (`daemon --dry-run` verified).
- Durable execution by design: `f(f(x)) = f(x)` idempotency, crash-safe atomic snapshots, and observability (`o11y`: logs, metrics/health, correlation).

**webtop-relay** *(Systems Case Study — private)* — Cross-border low-latency cloud desktop relay: Mainland China → HK relay (`Caddy` TLSv1.3 + `coturn` + `sing-box`) → TW host (Docker + **WebRTC UDP** + **Intel VAAPI** zero-copy hardware encoding).

- Verified real CN-to-TW session: **`1.14s`** connect time with **`0` lost frames** over WebRTC UDP.
- Rolling observability dashboard (`2s` polling, byte-exact `/proc/net/dev` TX); persisted via `systemd --user` (`Restart=always`).

**LivePilot** *(private)* — Real-time streaming diagnostics with an evidence-grounded AI copilot. Rust / Tauri client; Python backend with **650** automated tests and **72** diagnostic behavior tests.

**Lead Radar** *(private)* — Multi-stage lead discovery and human-reviewed triage with SQLite-backed scoring and Discord review.

## Stack

`Python (~75K LOC)` · `Rust (~71K LOC)` · `Shell / TypeScript / JS` · `Linux` · `systemd` · `Docker` · `WebRTC` · `TLS` · `SQLite`

## Engineering References

Curated repositories I use as references for systems design, reliability, observability, and state machines:

- [system-design-primer](https://github.com/donnemartin/system-design-primer) — System design fundamentals: caching, queues, fault tolerance, and scaling.
- [awesome-sre](https://github.com/dastergon/awesome-sre) — Site reliability engineering: alerting, incident response, monitoring, and observability.
- [awesome-o11y](https://github.com/pelekh-o/awesome-o11y) — Observability, monitoring, and AIOps resources.
- [awesome-observability](https://github.com/goabiaryan/awesome-observability) — AI / LLM observability: cost tracking, evals, and agent tracing.
- [awesome-fsm](https://github.com/leonardomso/awesome-fsm) — Finite state machines and statecharts.
