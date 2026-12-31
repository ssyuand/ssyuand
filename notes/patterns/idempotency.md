# 冪等性（`f(f(x)) = f(x)`）

> 同一個操作跑一次跟跑十次，最終狀態完全一致；重試不會重複扣款、重複建立資料或重複告警。

> **我的原則（替機器鋪軌）：** 以前寫介面預設呼叫端是人，按兩次會自己發現；現在第一線呼叫端常常是**會自動重試、還會並發派工的腳本與 AI Agent**。所以去重鍵與冪等邊界必須內建在工具與事件層，不靠「拜託呼叫端別重送」。

適用情境：Webhook、排程重跑、佇列消費者、通知發送、設定同步、部署腳本、AI Agent 工具呼叫，任何可能遇到逾時重試或重複投遞的流程。

## 實際能解決什麼問題

- **Webhook／網路逾時重試導致重複扣款或重複建單**：對方其實已收到請求只是回應慢了，呼叫端一重試就扣兩次錢、寫兩筆紀錄。
- **同一場故障狂發重複告警**：排程每分鐘掃到同一個異常就推送一次通知，頻道被洗爆後真正關鍵的告警反而被靜音無視。
- **崩潰重跑留下半套資料**：寫入資料庫做到一半進程掛掉，重跑時沒有穩定的去重鍵與交易保護，產生重複列或前後不一致的殘渣。

## 核心作法

1. **每個請求／事件帶穩定鍵值（Dedupe Key / Event ID）**：例如 `event_id`、`(resource_id, action, version)` 或內容雜湊，不要用「當下時間」當 key。
2. **先查後寫或原生 Upsert**：寫入前確認該 key 是否已處理，或直接用 DB `UNIQUE` 約束 + `INSERT ... ON CONFLICT DO NOTHING / DO UPDATE` 讓資料庫保證唯一性。
3. **區分「已完成」與「處理中」**：只有原子提交完成後才把 key 標成已處理；失敗要能安全重試。
4. **通知與副作用也帶去重鍵**：發告警、送訊息、建立外部資源時，記錄 `(target, issue_key, state_version)`，相同狀態不重複轟炸。

## 最小範例

```python
import sqlite3

def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_events (
            event_id TEXT PRIMARY KEY,
            result   TEXT NOT NULL
        )
        """
    )

def handle_event(conn: sqlite3.Connection, event_id: str, apply_fn) -> bool:
    """回傳 True 表示本次實際執行，False 表示重複事件已略過。"""
    with conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO processed_events (event_id, result) VALUES (?, ?)",
            (event_id, "applied"),
        )
        if cur.rowcount == 0:
            return False
        apply_fn(conn)
        return True
```

> 關鍵細節：`INSERT` 去重紀錄與 `apply_fn(conn)` 必須在同一個交易裡；如果副作用在外部系統（例如 HTTP API），要改用兩階段標記（`pending` → `done`）或傳遞 `Idempotency-Key` 給對方。

## 常見反模式

- **先 `SELECT` 再 `INSERT` 但沒加交易／唯一約束**：兩個併發請求同時查不到，結果寫入兩筆。
- **「寫完才記 event_id」且中間可能崩潰**：副作用做了、紀錄沒寫到，重試會再做一次。
- **用自增 ID 或隨機 UUID 當去重鍵**：重試換了一個新 UUID，等於完全沒有去重。
- **告警只看「當下壞了」沒看「狀態有沒有變」**：每分鐘健康檢查都發一次通知，很快就被靜音無視。

## 為什麼給機器／Agent 用的介面更不能省冪等性

- **分散式世界沒有「剛好只跑一次」**：Pat Helland 在 *ACM Queue*（2012）*Idempotence Is Not a Medical Condition* 點出，只要網路會斷、行程會重啟，訊息與呼叫就可能重複抵達——與其賭「只送一次」，不如讓接收端本身能安全承受重送。
- **Stripe 與 AWS 的工程標準做法**：Stripe 在 [*Designing robust and predictable APIs with idempotency*](https://stripe.com/blog/idempotency) 以客戶端產生的 `Idempotency-Key` 搭配資料庫原子狀態記錄，讓重試回放同一筆結果；AWS Builders' Library 的 [*Making retries safe with idempotent APIs*](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) 同樣主張用穩定 client token 讓「逾時後重試」不再產生重複副作用。
- **AI Agent 比人類更常盲目重試**：Anthropic 在 [*Writing Effective Tools for AI Agents*](https://www.anthropic.com/engineering/writing-tools-for-agents) 提醒，工具是給非確定性的 Agent 呼叫的，必須透過明確契約、有限範圍與可回復設計降低誤呼叫成本——把冪等鍵與穩定指紋做在工具裡，比在 prompt 裡叮嚀「不要重複執行」可靠得多。

## 在 `pure` 裡的實際落地

- [`coo/rust/pure-common/src/events.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-common/src/events.rs)：`resolve_patrol_fingerprint` 優先使用產生端提供的穩定 `"fingerprint"`（避免 `samples`、`age_min` 等會變動的顯示欄位破壞去重），舊資料則退回 `patrol_issues_fnv1a` 做確定性 16-char FNV-1a 雜湊；`append_chief_event` 在 symlink 解析後的 `flock(LOCK_EX)` 下以 `0600`＋`sync_all()` 追加單行 JSONL。
- [`coo/rust/pure-watch/src/lib.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-watch/src/lib.rs)：對 `PATROL_ALERT` 套用 `last_patrol_fp` 去重與 `UNLOGGED_DEDUP_SECS`（`6 * 3600` 秒）冷卻視窗，並加上時鐘偏移與過期防呆（`*seen_ts <= now_ts.saturating_add(60)` 且 `now_ts.saturating_sub(*seen_ts) < UNLOGGED_DEDUP_SECS`），防止壞時間戳把告警永久靜音；讀取未讀事件時亦以 `id_field` 去重。

## 重試安全檢查清單

- [ ] Dedupe Key 由業務事實決定（重試時保持不變，不含 `age_min` 等易變顯示欄位）。
- [ ] 有硬約束（DB `UNIQUE`、檔案存在檢查或鎖）防止併發重複執行。
- [ ] 正向測試：執行兩次，回傳結果與最終資料跟執行一次相同。
- [ ] 負向測試：模擬「做到一半失敗後重試」與異常／未來時間戳，不會留下重複資料、半成品或永久抑制告警。
- [ ] 去重表與冷卻紀錄有明確保留期限或清理機制，不會無限膨脹。

## 參考來源

- Stripe Engineering — [*Designing robust and predictable APIs with idempotency*](https://stripe.com/blog/idempotency)
- AWS Builders' Library — [*Making retries safe with idempotent APIs*](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/)
- Pat Helland（*ACM Queue*，Vol. 10, No. 4，2012-04）— *Idempotence Is Not a Medical Condition*（DOI：`10.1145/2181796.2187821`）
- Anthropic Engineering — [*Writing Effective Tools for AI Agents*](https://www.anthropic.com/engineering/writing-tools-for-agents)
- **`pure` 實作對應**：[`pure-common/src/events.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-common/src/events.rs) · [`pure-watch/src/lib.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-watch/src/lib.rs)
