> **有限狀態機（FSM v2）+ 冪等性（`f(f(x)) = f(x)`）+ 原子快照 + 窮舉模型檢查器 + Observability**

- **[有限狀態機（FSM v2）](notes/patterns/fsm.md)**：系統在任何時刻只能待在明確寫死的狀態裡，不出現「一半好一半壞」的鬼狀態。
- **[冪等性（`f(f(x)) = f(x)`）](notes/patterns/idempotency.md)**：同一件事做一次跟做十次結果一模一樣，重試不重複告警、不搞壞狀態。
- **[原子快照](notes/patterns/atomic-snapshot.md)**：存檔先寫旁邊的新檔，寫完再一瞬間換掉舊檔，斷電也不會寫出半截垃圾。
- **[窮舉模型檢查器](notes/patterns/model-checker.md)**：上線前先把所有可能的狀態切換組合跑一遍，確認不死鎖、不漏掉、不亂跳。
- **[Observability（可觀測性）](notes/patterns/observability.md)**：出事不用猜，靠指標、log 跟紀錄直接看出哪裡壞、為什麼壞。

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
