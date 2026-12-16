# Syuan

AI systems engineer building agent infrastructure and evidence-grounded diagnostics.  
Rust · Python · TypeScript · Linux

I build systems that make coding agents observable and steerable, and diagnostics that rely on measured telemetry.

## Open source

**[pure](https://github.com/ssyuand/pure)** · My personal multi-agent engineering assistant for Antigravity, Claude Code, and Codex.

- Shares one `AGENTS.md` across four agent harnesses, with automated drift checks.
- Runs a tmux-native agent runtime with a standard-library Discord control center.
- **28/28** offline positive and negative self-tests; zero third-party runtime dependencies.

[Architecture](https://github.com/ssyuand/pure#architecture) · [Quick start](https://github.com/ssyuand/pure#quick-start) · [CI](https://github.com/ssyuand/pure/actions)

## Selected production systems

**LivePilot** · Real-time streaming diagnostics with an evidence-grounded AI copilot. Rust / Tauri client and telemetry engine; Python backend with **650** automated tests and **72** diagnostic behavior tests.

**Lead Radar** · Multi-stage lead discovery and triage with SQLite-backed scoring and human review through Discord.
