## syuan

**AI Systems & Agent Infrastructure Engineer** · Rust · Python · TypeScript · Linux

I build dependable infrastructure for AI agents: multi-agent runtimes, real-time observability, and diagnostics grounded in measured evidence.

[![Rust](https://img.shields.io/badge/Rust-cba6f7?style=flat-square&logo=rust&logoColor=cdd6f4&labelColor=1e1e2e)](https://www.rust-lang.org/) [![Python](https://img.shields.io/badge/Python-cba6f7?style=flat-square&logo=python&logoColor=cdd6f4&labelColor=1e1e2e)](https://www.python.org/) [![TypeScript](https://img.shields.io/badge/TypeScript-cba6f7?style=flat-square&logo=typescript&logoColor=cdd6f4&labelColor=1e1e2e)](https://www.typescriptlang.org/) [![Linux](https://img.shields.io/badge/Linux-89b4fa?style=flat-square&logo=linux&logoColor=cdd6f4&labelColor=1e1e2e)](https://www.kernel.org/)

---

### Featured Open Source

**[pure](https://github.com/ssyuand/pure)** · Multi-agent engineering harness and Discord command center for Antigravity, Claude Code, and Codex.

- One `AGENTS.md` shared across four agent harnesses, with automated drift checks.
- A standard-library Discord gateway with interactive controls and live, zero-LLM progress updates.
- **28/28** offline positive and negative self-tests; zero third-party runtime dependencies.

### Selected Systems

**LivePilot** · Private production system for real-time streaming diagnostics with an evidence-grounded AI copilot.

- Rust / Tauri desktop client and telemetry engine; Python backend with **650** automated test cases.
- Diagnostic behavior checked by **72** tests; updates signed with Ed25519.

**Lead Radar** · Private production system for multi-stage lead discovery and human-reviewed triage.

- SQLite-backed discovery, deduplication, scoring, and queueing.
- Precision gates, copy-compliance checks, and one-tap Discord review.

---

### Engineering Principles

- **Ground claims in evidence:** agents report measured telemetry and say when something is unknown.
- **Verify both sides:** test that safeguards accept valid input and reject bad or edge-case input.
- **Keep systems understandable:** favor standard libraries, plain text, and Unix primitives where they fit.
- **Ship deliberately:** deploy committed and tested code with a rehearsed rollback path.
