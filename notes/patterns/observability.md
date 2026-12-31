# 最小可觀測性（Minimal Observability）

> 不必先架整套肥重監控平台，用「單行結構化 JSONL 事件＋只發可行動告警」就能讓系統出事時不用猜。

> **我的原則（替機器鋪軌）：** 以前 log 是寫給值班工程師用眼睛掃的；現在第一線讀 log、判斷要不要升級告警的，常常是**監控腳本與 AI Agent**。單行合法 JSONL、固定欄位與明確的 `fix=`／下一步動作，讓「人」和「機器」都不用靠猜。

適用情境：CLI 工具、背景排程、單機服務、小型叢集、AI Agent 自動巡檢，需要快速定位「什麼時候壞、哪裡壞、為什麼壞、下一步做什麼」。

## 實際能解決什麼問題

- **「昨天壞過但沒人知道為什麼」的猜謎遊戲**：只有純文字碎片 log、沒有 `trace_id` 與固定欄位，事後查不到是哪一步卡住、耗時多久、哪個上游逾時。
- **TCP 活著但應用早已死鎖的假綠燈**：只看埠有沒有開就當正常，實際請求早就全數失敗或逾時，直到使用者回報才發現。
- **告警疲勞（Alert Fatigue）**：發出一堆只有錯誤碼、沒寫系統已做什麼處理與下一步該查哪裡的噪音通知，久了大家都直接滑掉不看。

## 我用什麼解決間歇性故障（Heisenbug）

> 看著它、跑測試時一切正常；一關掉終端機、沒人盯著就原地爆炸，事後還重現不出來。

| 現象 | 我用什麼解決 |
|---|---|
| 只有肉眼盯著才看得到，關掉就沒證據 | **單行 JSONL＋`trace_id` 常駐紀錄**：事後直接 `jq` 重播現場，不用靠記憶猜。 |
| 假綠燈（埠開著／握手通了，實際早就卡死） | **真端到端探測（HTTP/TLS 狀態碼＋逾時）**：拒絕只做表面的裸 TCP 檢查。 |
| 測試正常、上線遇到奇怪條件才炸 | 搭配 [FSM](fsm.md) 鎖死狀態轉換、[窮舉模型檢查器](model-checker.md) 先把所有邊界跑一遍、[原子快照](atomic-snapshot.md) 防止寫一半壞檔。 |

## 三個核心原則

1. **事件日誌寫單行 JSONL**：一行一筆合法 JSON，寫進 append-only 檔案或 stdout。機器好搜（`jq` / `grep` / Python），人也看得懂。
2. **只發可行動告警（Actionable Only）**：每則告警必須包含三件事——**症狀**、**系統已嘗試的自動修復**、**人工下一步動作**。沒有人需要採取行動的訊息，只寫 log，不吵人。
3. **不靠肥重堆疊起步**：先有最小可用的指標、日誌、追蹤欄位，真的超過單機規模再接時序資料庫或分散式追蹤系統，欄位格式完全不用重寫。

## 單行 JSONL 事件格式

```json
{"ts":"2026-12-24T10:00:00Z","trace_id":"req-9f3a","service":"worker","event":"job.retry","state":"failed->running","attempt":2,"latency_ms":412,"ok":false,"err":"timeout"}
```

建議固定欄位（保持少而穩定）：

| 欄位 | 用途 |
|---|---|
| `ts` | ISO-8601 UTC 時間戳 |
| `trace_id` | 串起同一次請求／任務跨步驟的紀錄（Trace） |
| `service` / `event` | 是哪個元件發生什麼事（Log） |
| `ok` / `latency_ms` | 結果與耗時，直接用來統計錯誤率與延遲分位數（Metrics） |
| `state` / `err` | 狀態轉移或簡短錯誤原因（搭配 [FSM](fsm.md) 更好查） |

> 安全底線：絕不把密鑰、Token、密碼或個人身分資料寫進 JSONL。

## 可行動告警範本

壞告警（噪音）：
> `[WARN] check_job returned non-zero at 10:02`

好告警（可行動）：
> **症狀**：`sync-worker` 連續 3 次失敗（`timeout`，影響最後成功時間停在 `09:47Z`）。
> **已自動修復**：已完成退避重試 2 次與連線重建，仍未恢復。
> **下一步**：檢查上游連線狀態或執行 `journalctl -u sync-worker -n 50` 確認 `trace_id=req-9f3a`。

## 零依賴寫入範例

```python
import json
import sys
from datetime import datetime, timezone

def emit(event: str, **fields) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "event": event,
        **fields,
    }
    sys.stdout.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()
```

常用查詢（零額外工具）：

```bash
# 看最近失敗事件
jq -c 'select(.ok == false)' events.jsonl | tail -n 20

# 依 trace_id 追完整鏈路
jq -c 'select(.trace_id == "req-9f3a")' events.jsonl
```

## 經典原則怎麼對接單機與 AI 巡檢

- **Four Golden Signals（延遲、流量、錯誤、飽和度）**：Google SRE Book 第 6 章 [*Monitoring Distributed Systems*](https://sre.google/sre-book/monitoring-distributed-systems/) 主張監控優先聚焦這四個訊號，而不是堆滿沒人看的低價值圖表。
- **依症狀與 SLO 告警，拒絕告警疲勞**：Google SRE Workbook 第 5 章 [*Alerting on SLOs*](https://sre.google/workbook/alerting-on-slos/) 區分「會真的傷到使用者的燃燒率異常」與「背景噪音」——搭配[冪等去重](idempotency.md)與冷卻視窗，讓告警真的代表需要動作。
- **USE Method（使用率、飽和度、錯誤）**：Brendan Gregg 的 [*The USE Method*](https://www.brendangregg.com/usemethod.html) 提供查核 CPU、記憶體、磁碟與網路資源瓶頸的固定清單，不用臨場瞎猜該查哪個指令。

## 在 `pure` 裡的實際落地

- [`coo/rust/pure-discord/src/daemon.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-discord/src/daemon.rs)：健康狀態明確追蹤 `listener_alive` 與 `listener_missing_s`，拒絕只看 WebSocket 心跳綠燈就誤判系統活著。
- [`coo/scripts/audit-routines.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/audit-routines.py)：純標準庫唯讀盤點使用者 `systemd` 排程、重疊／飄移、限期豁免摘要與狀態檔健康；刻意跳過 `Environment=`／`EnvironmentFile=`，避免診斷過程洩漏密鑰。
- [`coo/scripts/render-ops-page.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/render-ops-page.py)：複用 `audit-routines.py` 與任務帳本重播，輸出零 `<script>`、零外部 URL、嚴格 CSP 且自動脫敏的靜態 HTML 總覽頁（原子寫入 `0600`），讓「人」看一眼就掌握待拍板項目與真實異常。

## 檢查清單

- [ ] 關鍵動作與錯誤都輸出單行合法 JSONL（不含多行堆疊破壞解析）。
- [ ] 同一次操作共用一個 `trace_id`，跨函式／跨進程都能串起來。
- [ ] 有記錄 `ok` 與 `latency_ms`，能直接算出成功率與延遲。
- [ ] 告警必須滿足「症狀＋已自動修復＋下一步」，且搭配 [冪等性](idempotency.md) 與冷卻機制避免重複轟炸。
- [ ] 健康檢查同時涵蓋「真實業務消費／監聽存活」，不單靠表面心跳或裸 TCP 埠檢查。
- [ ] 已確認日誌與診斷頁不洩漏憑證、金鑰或敏感個資，且有 rotation／容量上限。

## 參考來源

- Google SRE Book（Ch. 6）— [*Monitoring Distributed Systems*](https://sre.google/sre-book/monitoring-distributed-systems/)
- Google SRE Workbook（Ch. 5）— [*Alerting on SLOs*](https://sre.google/workbook/alerting-on-slos/)
- Brendan Gregg — [*The USE Method*](https://www.brendangregg.com/usemethod.html)
- **`pure` 實作對應**：[`pure-discord/src/daemon.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-discord/src/daemon.rs) · [`audit-routines.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/audit-routines.py) · [`render-ops-page.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/render-ops-page.py)
