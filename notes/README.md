# 工程筆記與專案細節

[← 回到首頁](../README.md) · [症狀對照表](symptom-map.md)

## 專案作品

- **[pure](https://github.com/ssyuand/pure)** — 零相依多 Agent 控制平面與 tmux 原生工作台（Python stdlib + Rust `std`），具備防當機 FSM 快照、只增不改事件重播，以及橫跨 Antigravity、Claude Code 與 Codex 的規則飄移自動檢查。內建**除錯與回歸關卡**：[`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md) 通用範本、[`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)（`<500 ms` 歷史踩坑回歸評估套件）、[`check-test-ratchet.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-test-ratchet.py)（測試先行提交棘輪）、[`pure-reply-lint`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-reply-lint)（附 `fix=` 修正提示與簡體漏字守關），以及 [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md)（`HARD-CHECKED` 與 `POLICY-ONLY` 誠實矩陣）。
- **雲端桌面中繼** *（私有）* — 基於 WebRTC UDP 的跨境雲端桌面中繼，支援硬體編碼串流（實測 CN→TW `1.14s` 連線、`0` 丟幀）、`systemd` 常駐守護與即時頻寬觀測。
- **即時串流診斷端** *（私有）* — Rust / Tauri 桌面端與以現場證據為依據的 AI 輔助後端。
- **潛在客戶採集流程** *（私有）* — 多階段採集與人工覆核流程，結合 SQLite 評分追蹤與審核通知。

## 核心工程模式

- **[有限狀態機（FSM v2）](patterns/fsm.md)**：防止做一半／失敗一半的幽靈狀態、守護行程重啟震盪，以及遲到事件覆寫終止狀態。
- **[冪等性（`f(f(x)) = f(x)`）](patterns/idempotency.md)**：防止網路重試導致的重複扣款、重複建單與告警風暴。
- **[確定性／可重現性（Determinism / Repeatability）](patterns/determinism.md)**：防止每次重產結果飄移、diff 充滿噪音，以及故障無法重放與追溯。
- **[原子快照（Atomic Snapshots）](patterns/atomic-snapshot.md)**：防止斷電或 `kill -9` 造成 JSON 設定／狀態檔變 0 位元組或截斷，並避免讀到寫到一半的檔案。
- **[窮舉模型檢查器（Exhaustive Model Checker）](patterns/model-checker.md)**：上線前以 BFS 窮舉狀態圖，提早攔截罕見死鎖、未保護的非法轉移與不變量違反。
- **[可觀測性（Observability）](patterns/observability.md)**：終結「昨天壞了沒人知道原因」的猜測、假綠燈 TCP 檢查，以及無法行動的告警噪音。
- **[工程失效模式與 LLM 退化（Failure Modes）](patterns/failure-modes.md)** *（活文件）*：整理五種典型工程失效與三層迭代式 LLM 退化機制，並持續追蹤對應到 `pure` 的硬守關與待補強缺口。
- **[別靠 Agent 自動記憶與賭命式提問（Agent Memory & Conviction）](patterns/agent-memory-and-conviction.md)**：融合 Takuya Matsuyama、Lauren Tan 與 Linus Torvalds 的實戰觀點與既有「不靠記憶、寫成硬守關」信條，整理規則／腳本／決策三層分放、不一致強制回報、規模化把關與證據分欄紀律。
- **[按真實邊界分波交付（Wave Delivery）](patterns/wave-delivery.md)**：整理跨層大型改動在實戰踩坑後學到的拆波原則——避免一次送審七八十個檔稀釋審查火力、保留各層獨立回退邊界、不對單一內聚功能無腦亂切，並落成 `pure` 的智慧風險守關、任務依賴鎖與 ADR 強制閉環。

## 已採納的工程模式

| 狀態 | 來源 | 採納重點 | 目標 | 備註 |
|---|---|---|---|---|
| 已上線 | [mattpocock/skills](https://github.com/mattpocock/skills) | 邊界追問、紅燈先查、雙軸審查、防過期交接 | `pure` ([d2d8866](https://github.com/ssyuand/pure/commit/d2d8866)) | [報告](steal-report-20261224.md) |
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
- *Why I don't rely on agent memory* — Takuya Matsuyama（`craftzdog`） · [YouTube](https://youtu.be/aDPGBERwoHc) · [Blog](https://www.devas.life/why-i-dont-rely-on-agent-memory/)
- High-conviction recommendation prompt — Lauren Tan（`@poteto`） · [X](https://x.com/poteto/status/2138460115108057535)
- *Keynote: Linus Torvalds in Conversation with Dirk Hohndel*（Open Source Summit India 2026） — The Linux Foundation · [YouTube（`11:20`）](https://www.youtube.com/watch?v=YKkEe-PxW10&t=680s)
