[繁體中文](README.md) · **English**

I build small, stubborn systems tools. No bloated frameworks — if the standard library can do it, I don't pull another dependency.

Most of my work is zero-dependency Rust/Python control planes, crash-safe state machines, and observable multi-agent tooling. Once something breaks, I turn it into an automated test or hard guard instead of relying on memory.

## Start Here

- **[pure](https://github.com/ssyuand/pure)** — Zero-dependency multi-agent control plane and tmux-native workbench (Rust `std` + Python stdlib), with regression evals and rule-drift guards.
- **[notes/](notes/README.md)** — Engineering pattern notes, adopted patterns log, and favorite talks/references.
- **[Symptom Map](notes/symptom-map.md)** — Real incidents distilled into "symptom → one-line check → fix → hard guard".

## Principles

- Reproduce first, edit second. A test you haven't seen fail proves nothing.
- Atomic writes for state, idempotency for retries, determinism for generated artifacts and regression checks, and never trust a green heartbeat alone.
- Encode pitfalls as hard checks, not prose reminders.
