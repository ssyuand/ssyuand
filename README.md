## syuan

**AI Systems & Agent Infrastructure Engineer** · Rust · Python · TypeScript · Linux

![Rust](https://img.shields.io/badge/Rust-cba6f7?style=flat-square&logo=rust&logoColor=cdd6f4&labelColor=1e1e2e) ![Python](https://img.shields.io/badge/Python-cba6f7?style=flat-square&logo=python&logoColor=cdd6f4&labelColor=1e1e2e) ![TypeScript](https://img.shields.io/badge/TypeScript-cba6f7?style=flat-square&logo=typescript&logoColor=cdd6f4&labelColor=1e1e2e) ![Tauri](https://img.shields.io/badge/Tauri-89b4fa?style=flat-square&logo=tauri&logoColor=cdd6f4&labelColor=1e1e2e) ![Linux](https://img.shields.io/badge/Linux-89b4fa?style=flat-square&logo=linux&logoColor=cdd6f4&labelColor=1e1e2e) ![tmux](https://img.shields.io/badge/tmux-89b4fa?style=flat-square&logo=tmux&logoColor=cdd6f4&labelColor=1e1e2e) ![SQLite](https://img.shields.io/badge/SQLite-94e2d5?style=flat-square&logo=sqlite&logoColor=cdd6f4&labelColor=1e1e2e) ![Discord](https://img.shields.io/badge/Discord-94e2d5?style=flat-square&logo=discord&logoColor=cdd6f4&labelColor=1e1e2e)

I build the infrastructure that makes AI agents dependable in production: evidence-grounded diagnostic agents, multi-agent harnesses, real-time telemetry pipelines, and the verification that keeps all of it honest.

---

### Selected Production Systems

**[`pure`](https://github.com/ssyuand/pure)** — *Open source* \
Multi-agent AI harness and real-time Discord command center for Antigravity, Claude Code and Codex.
- One `AGENTS.md` rulebook symlinked into every agent CLI, drift-checked `4/4` on every run
- Pure-stdlib Discord gateway (hand-rolled RFC 6455 WebSocket): native buttons, selects, modals, voice, and zero-LLM live progress cards (1.5 s poll / 2.0 s throttled PATCH)
- `fcntl.flock` cross-process locking, HTTP 429 `Retry-After` backoff, TOCTOU-safe no-clobber card updates
- `28/28` offline positive + negative self-tests; zero third-party runtime dependencies

**LivePilot** — *Production system · private* \
End-to-end real-time streaming diagnostics with an evidence-grounded AI copilot.
- Rust / Tauri Windows desktop client and a Rust `netlogd` telemetry engine (`121` Rust tests)
- Anti-hallucination diagnostic agent grounded in measured telemetry, guarded by `72` behavioral tests
- Python backend with `650` automated test cases; Ed25519-signed auto-updater
- Cloud VPS lifecycle and quota automation through provider APIs

**Lead Radar** — *Production system · private* \
Autonomous multi-stage lead acquisition with human-in-the-loop triage.
- SQLite state machine for discovery, dedup, scoring and queueing (stdlib only, read-only against sources)
- Multi-stage precision gates against noise and spam, automated copy-compliance checks (`19` unit tests)
- One-tap Discord interactive triage for the final human decision

---

### Engineering Principles

- **Evidence-honest AI** — agents report what was measured, never interpolated telemetry; unknown is stated as unknown.
- **Positive + negative verification** — every guard is proven to accept valid input *and* to reject tampered or edge-case input.
- **Suckless minimalism** — standard library, plain text, Unix primitives; no framework where a pipe will do.
- **Git-first production** — deploy only from committed, tested, pushed state, with a rehearsed rollback path.
