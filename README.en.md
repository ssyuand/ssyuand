[繁體中文](README.md) · **English**

Suckless systems & AI-infra engineer building zero-dependency Rust/Python control planes, crash-safe state machines, and observable multi-agent tooling.

## Projects

- **[pure](https://github.com/ssyuand/pure)** — Zero-dependency multi-agent control plane and tmux-native runtime workbench (Python stdlib + Rust `std`) with crash-safe FSM snapshots, append-only event replay, and automated rule-drift checks across Antigravity, Claude Code, and Codex. Includes built-in **Debugging & Regression Gates**: [`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md) template, [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py) (`<500 ms` historical pitfalls eval suite), [`check-test-ratchet.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-test-ratchet.py) (test-first commit ratchet), [`pure-reply-lint`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-reply-lint) (actionable `fix=` hints + SC leak check), and [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md) (`HARD-CHECKED` vs `POLICY-ONLY` matrix).
- **webtop-relay** *(private)* — Cross-border cloud desktop relay over WebRTC UDP with hardware-encoded streaming (`1.14s` connect, `0` lost frames in real CN→TW testing), `systemd` persistence, and live bandwidth observability.
- **LivePilot** *(private)* — Real-time streaming diagnostics desktop client (Rust / Tauri) with an evidence-grounded AI copilot backend.
- **Lead Radar** *(private)* — Multi-stage lead discovery and human-reviewed triage pipeline with SQLite-backed scoring and Discord review.

## Core Engineering Patterns

- **[Finite State Machine (FSM v2)](notes/patterns/fsm.md)**: Prevents half-done/half-failed ghost states, daemon restart flapping, and late events overwriting terminal states.
- **[Idempotency (`f(f(x)) = f(x)`)](notes/patterns/idempotency.md)**: Prevents duplicate charges, duplicate tickets, and alert storms caused by network retries.
- **[Atomic Snapshots](notes/patterns/atomic-snapshot.md)**: Prevents 0-byte or truncated JSON configs/state files on power loss or `kill -9`, and prevents readers from seeing half-written files.
- **[Exhaustive Model Checker](notes/patterns/model-checker.md)**: Uses BFS before shipping to catch rare edge-case deadlocks, unguarded illegal transitions, and violated invariants.
- **[Observability](notes/patterns/observability.md)**: Ends "it broke yesterday and nobody knows why" guesswork, false-green TCP checks, and unactionable alert noise.

## Symptom Map

Every real incident gets distilled into one reusable loop: **symptom → one-line check → fix/escalate → hard guard**. Sanitized examples below (full generic template in [`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md), automated regressions in [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)):

| Symptom | One-Line Check | Fix / Escalate | Hard Guard |
|---|---|---|---|
| Upstream SSH `:22` silent timeout (non-SSH ports still open) | Check tunnel service restart count and `ControlMaster` socket state; probe non-SSH ports instead of hammering `:22` | Stop auto-reconnect unit first (restart backoff resets cooldown), wait out cooldown with zero `:22` probes, start once and reuse the socket; distinguish upstream burst-block from `fail2ban` (`ESTABLISHED` flows pass firewall first) | Longer `RestartSec` + `ConnectTimeout` + socket reuse |
| SSH hardening lockout safety & rollback check | Check `sshd -T`, `ufw` rules, and `fail2ban-client status sshd` over the existing socket (avoid extra `:22` handshakes) | Enforce key-only auth, explicit port allowlist, and `fail2ban` jail; keep a timed console rollback script armed until live verification passes | Console rollback script + disarm timer only after verify |
| Daemon "false-green" (healthy heartbeat, unread backlog piling up) | Query real listener liveness and cursor lag in health output instead of trusting WebSocket heartbeats alone | Emit out-of-band alerts and flip status presence; never blind-inject terminal input mid-turn | 5s listener liveness loop + regression eval (pos/neg cases) |

## Patterns Adopted

| Status | Source | Pattern Adopted | Target | Notes |
|---|---|---|---|---|
| Shipped | [mattpocock/skills](https://github.com/mattpocock/skills) | Frontier grilling, red-first diagnosis, dual-axis review, anti-staleness handoff | `pure` ([d2d8866](https://github.com/ssyuand/pure/commit/d2d8866)) | [Report](notes/steal-report-20261224.md) |
| Shipped | [cobusgreyling/loop-engineering](https://github.com/cobusgreyling/loop-engineering) | 3-strike circuit breaker + adversarial verifier | `pure` ([7b021ac](https://github.com/ssyuand/pure/commit/7b021ac)) | Shipped |

## Favorites

### People

- **Mitchell Hashimoto** — Co-founder of HashiCorp (Terraform, Vagrant, Vault, Consul), creator of Ghostty
- **ThePrimeagen** — Former Netflix performance engineer, systems & engineering commentary
- **Matt Pocock** — Software engineering fundamentals & TDD in the AI era
- **Gabe Sampson** — Pragmatic takes on AI as a force multiplier for engineers

### Articles & Videos

- *AI bros forget that expert programmers can use AI too* — Gabe Sampson · [YouTube](https://www.youtube.com/watch?v=LubhVJLbEbI)
- *How To Be A Great Engineer In The AI Era* — Mitchell Hashimoto · [YouTube](https://www.youtube.com/watch?v=qHrXR1KYVjg)
- *Software Fundamentals Matter More Than Ever* — Matt Pocock · [YouTube](https://www.youtube.com/watch?v=v4F1gFy-hqg)
