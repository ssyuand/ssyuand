**English** · [繁體中文](README.zh-TW.md)

## Favorites

### People
- **Mitchell Hashimoto** — Co-founder of HashiCorp (Terraform, Vagrant, Vault, Consul), creator of Ghostty
- **ThePrimeagen** — Former Netflix performance engineer, systems & engineering commentary
- **Matt Pocock** — Software engineering fundamentals & TDD in the AI era
- **Gabe Sampson** — Pragmatic takes on AI as a force multiplier for engineers

### Articles & Videos
- [*AI bros forget that expert programmers can use AI too* — Gabe Sampson](https://github.com/ssyuand/interview-prep/blob/main/favorites/ai-bros-expert-programmers.md) · [Transcript](https://github.com/ssyuand/interview-prep/blob/main/favorites/transcripts/ai-bros-expert-programmers.txt) · [YouTube](https://www.youtube.com/watch?v=LubhVJLbEbI)
- [*How To Be A Great Engineer In The AI Era* — Mitchell Hashimoto](https://github.com/ssyuand/interview-prep/blob/main/favorites/mitchell-hashimoto-ai-era.md) · [Transcript](https://github.com/ssyuand/interview-prep/blob/main/favorites/transcripts/mitchell-hashimoto-ai-era.txt) · [YouTube](https://www.youtube.com/watch?v=qHrXR1KYVjg)
- [*Software Fundamentals Matter More Than Ever* — Matt Pocock](https://github.com/ssyuand/interview-prep/blob/main/favorites/matt-pocock-fundamentals.md) · [Transcript](https://github.com/ssyuand/interview-prep/blob/main/favorites/transcripts/matt-pocock-fundamentals.txt) · [YouTube](https://www.youtube.com/watch?v=v4F1gFy-hqg)

---

> **有限狀態機（FSM v2）+ 冪等性（`f(f(x)) = f(x)`）+ 原子快照 + 窮舉模型檢查器 + Observability**

- **[有限狀態機（FSM v2）](notes/patterns/fsm.md)**：擋掉「一半完成一半失敗」的鬼狀態、守護程式震盪重啟，與延遲事件覆蓋終態。
- **[冪等性（`f(f(x)) = f(x)`）](notes/patterns/idempotency.md)**：擋掉網路重試造成的重複扣款、重複建單，以及同一故障狂發告警洗版。
- **[原子快照](notes/patterns/atomic-snapshot.md)**：擋掉斷電或 `kill -9` 寫出 0 bytes／半截壞掉的 JSON 設定與狀態檔，以及讀取端看到寫一半的檔案。
- **[窮舉模型檢查器](notes/patterns/model-checker.md)**：上線前先用 BFS 抓出罕見邊界死鎖、漏擋的非法轉移與被打破的不變量，不等半夜三點才炸。
- **[Observability（可觀測性）](notes/patterns/observability.md)**：終結「昨天壞了沒人知道為什麼」的猜謎、TCP 假綠燈與沒有下一步的告警噪音。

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
