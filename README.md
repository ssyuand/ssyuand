**繁體中文** · [English](README.en.md)

專注極簡（Suckless）系統與 AI 基礎設施工程師，建構零相依 Rust／Python 控制平面、防當機狀態機與可觀測多 Agent 工作流。

## 專案作品

- **[pure](https://github.com/ssyuand/pure)** — 零相依多 Agent 控制平面與 tmux 原生工作台（Python stdlib + Rust `std`），具備防當機 FSM 快照、只增不改事件重播，以及橫跨 Antigravity、Claude Code 與 Codex 的規則飄移自動檢查。內建**除錯與回歸關卡**：[`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md) 通用範本、[`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)（`<500 ms` 歷史踩坑回歸評估套件）、[`check-test-ratchet.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-test-ratchet.py)（測試先行提交棘輪）、[`pure-reply-lint`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-reply-lint)（附 `fix=` 修正提示與簡體漏字守關），以及 [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md)（`HARD-CHECKED` 與 `POLICY-ONLY` 誠實矩陣）。
- **webtop-relay** *（私有）* — 基於 WebRTC UDP 的跨境雲端桌面中繼，支援硬體編碼串流（實測 CN→TW `1.14s` 連線、`0` 丟幀）、`systemd` 常駐守護與即時頻寬觀測。
- **LivePilot** *（私有）* — 即時串流診斷桌面端（Rust / Tauri）與以現場證據為依據的 AI 輔助後端。
- **Lead Radar** *（私有）* — 多階段潛在客戶採集與人工覆核流程，結合 SQLite 評分追蹤與 Discord 審核。

## 核心工程模式

- **[有限狀態機（FSM v2）](notes/patterns/fsm.md)**：防止做一半／失敗一半的幽靈狀態、守護行程重啟震盪，以及遲到事件覆寫終止狀態。
- **[冪等性（`f(f(x)) = f(x)`）](notes/patterns/idempotency.md)**：防止網路重試導致的重複扣款、重複建單與告警風暴。
- **[原子快照（Atomic Snapshots）](notes/patterns/atomic-snapshot.md)**：防止斷電或 `kill -9` 造成 JSON 設定／狀態檔變 0 位元組或截斷，並避免讀到寫到一半的檔案。
- **[窮舉模型檢查器（Exhaustive Model Checker）](notes/patterns/model-checker.md)**：上線前以 BFS 窮舉狀態圖，提早攔截罕見死鎖、未保護的非法轉移與不變量違反。
- **[可觀測性（Observability）](notes/patterns/observability.md)**：終結「昨天壞了沒人知道原因」的猜測、假綠燈 TCP 檢查，以及無法行動的告警噪音。

## 症狀對照表

每次真實事故都收斂成一條可重用規則：**症狀 → 一條指令查證 → 處置／升級 → 硬檢查守關**。以下為去識別化範例（完整通用範本見 [`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md)，回歸驗證見 [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)）：

| 症狀 | 一條指令查證 | 處置／升級 | 硬檢查守關 |
|---|---|---|---|
| 上游 SSH `:22` 靜默逾時（非 SSH 連接埠仍通） | 檢查隧道服務重啟計數與 `ControlMaster` socket 是否存在，並探測非 SSH 連接埠而非猛撞 `:22` | 先停止自動重連服務（避免重啟退避重置冷卻），零探測等待冷卻結束後單次啟動並複用既有 socket；先區分 `fail2ban`（`ESTABLISHED` 連線會被防火牆放行）與上游突發封鎖 | 放寬 `RestartSec` + `ConnectTimeout` 與連線複用 |
| SSH 硬化後防鎖死與回滾驗證 | 透過既有 socket 檢查 `sshd -T`、`ufw` 規則與 `fail2ban-client status sshd`（避免多餘 `:22` 握手） | 僅允許金鑰登入、明確放行服務連接埠與 `fail2ban` 保護；驗證完成前保留定時 console 回滾腳本，確認可用後再解除 | 預備 console 回滾腳本 + 雙端驗收後才撤除計時器 |
| 守護行程「假綠燈」（心跳正常但訊息堆積未讀） | 查詢 `/health` 中真實監聽進程存活與游標延遲，不單信 WebSocket 心跳 | 改由帶外（out-of-band）告警並切換狀態燈號；避免在 Agent 忙碌回合盲目注入終端指令 | 5s 監聽存活巡檢 + 回歸評測套件自動覆蓋（正反例） |

## 已採納的工程模式

| 狀態 | 來源 | 採納重點 | 目標 | 備註 |
|---|---|---|---|---|
| 已上線 | [mattpocock/skills](https://github.com/mattpocock/skills) | 邊界追問、紅燈先查、雙軸審查、防過期交接 | `pure` ([d2d8866](https://github.com/ssyuand/pure/commit/d2d8866)) | [報告](notes/steal-report-20261224.md) |
| 已上線 | [cobusgreyling/loop-engineering](https://github.com/cobusgreyling/loop-engineering) | 3-strike 斷路器 + 對抗式驗證者 | `pure` ([7b021ac](https://github.com/ssyuand/pure/commit/7b021ac)) | 已上線 |

## 常看與參考

### 追蹤人物

- **Mitchell Hashimoto** — HashiCorp 共同創辦人（Terraform、Vagrant、Vault、Consul）、Ghostty 創辦人
- **ThePrimeagen** — 前 Netflix 效能工程師，系統與工程評論
- **Matt Pocock** — AI 時代的軟體基本功與 TDD 實戰
- **Gabe Sampson** — 將 AI 視為工程師倍增器的務實觀點

### 文章與影片

- *AI bros forget that expert programmers can use AI too* — Gabe Sampson · [YouTube](https://www.youtube.com/watch?v=LubhVJLbEbI)
- *How To Be A Great Engineer In The AI Era* — Mitchell Hashimoto · [YouTube](https://www.youtube.com/watch?v=qHrXR1KYVjg)
- *Software Fundamentals Matter More Than Ever* — Matt Pocock · [YouTube](https://www.youtube.com/watch?v=v4F1gFy-hqg)
