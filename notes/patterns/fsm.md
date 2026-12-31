# 有限狀態機（FSM v2）

> 任何時刻只能待在明確列舉的狀態裡；不在轉移表上的切換，一律直接拒絕。

> **我的原則（替機器鋪軌）：** 非法狀態只要能被型別或結構表達出來，機器（包含 AI Agent 與併發腳本）遲早會不小心走進去。把合法狀態收斂到單一轉移表甚至編譯期型別，比事後寫十條註解提醒「這裡不能同時為 true」有用得多。

適用情境：部署流程、背景任務、連線管理、訂單生命週期、守護程式、AI Agent 狀態追蹤，只要存在多個狀態與事件切換，就能套用。

## 實際能解決什麼問題

- **守護程式無限重啟／震盪（Flapping）**：網路短暫抖動導致健康檢查反覆在 `OK` 與 `FAILED` 間切換，狂重啟服務並洗版告警，把小抖動放大成真正當機。
- **任務或訂單卡在「一半完成、一半失敗」的鬼狀態**：散落多個布林旗標（`is_paid=true`、`is_cancelled=true`），後續程式各自猜測，最後既沒出貨也沒退款。
- **重試時意外覆蓋終態**：已經標記 `DONE` 或 `CANCELLED` 的任務收到延遲的失敗事件，沒有集中轉移表擋下，被靜默改回 `FAILED` 重跑。

## 核心作法

1. **明確列舉狀態與事件**（enum / 字面常數），禁止用散落的布林旗標（`is_running` + `is_failed` + `is_retrying`）拼狀態。
2. **集中式轉移表**：用 `(state, event) -> next_state` 描述所有合法路徑。
3. **非法轉移硬拒絕**：查表找不到就直接回錯／丟例外，禁止靜默忽略或硬覆寫。
4. **副作用與轉移分離**：先驗證並寫下新狀態，再決定要送出的外部動作（發通知、呼叫 API、重啟服務）。

## 最小範例

```python
from enum import Enum

class State(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    FAILED = "failed"
    DONE = "done"

class Event(str, Enum):
    START = "start"
    SUCCEED = "succeed"
    FAIL = "fail"
    RETRY = "retry"

TRANSITIONS = {
    (State.IDLE, Event.START): State.RUNNING,
    (State.RUNNING, Event.SUCCEED): State.DONE,
    (State.RUNNING, Event.FAIL): State.FAILED,
    (State.FAILED, Event.RETRY): State.RUNNING,
}

def step(state: State, event: Event) -> State:
    key = (state, event)
    if key not in TRANSITIONS:
        raise ValueError(f"illegal transition: {state.value} + {event.value}")
    return TRANSITIONS[key]
```

## 實戰四大陷阱

| 陷阱 | 症狀 | 解法 |
|---|---|---|
| **併發競態** | 兩個行程同時讀到 `IDLE`、同時轉進 `RUNNING` | 狀態讀寫包在互斥鎖內（單機用 `flock`，跨機用 DB 交易或 CAS `UPDATE ... WHERE state = ?`） |
| **狀態爆炸** | 新增一個維度就多出幾倍狀態（`running_with_retry_a_and_b`） | 把正交維度拆開：主狀態管生命週期，計數器／重試次數／旗標放到獨立欄位，必要時拆成兩個獨立小 FSM |
| **寫到一半當機** | 記憶體已轉態、磁碟只寫了半截 JSON | 搭配 [原子快照](atomic-snapshot.md) 落地；重啟後永遠從完整快照或事件日誌回復 |
| **震盪（Flapping）** | 網路或服務短暫抖動，在 `OK` ↔ `FAILED` 間秒級來回切換、狂發告警 | 加上 **debounce**（連續 N 次失敗才進 `FAILED`）與 **cooldown**（轉態後冷卻 T 秒內不再反覆觸發） |

## 為什麼把狀態收斂進轉移表與型別最省事

- **Parse, don't validate**：Alexis King 在 [*Parse, don't validate*](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)（2019）指出，與其到處寫散落的布林檢查，不如在邊界就把輸入解析成**不能表達非法狀態**的型別——後面每一層程式與工具呼叫都能直接信任結構不變量。
- **把狀態設計當成系統安全預算**：TigerBeetle 的 [*TigerStyle*](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md) 強調把安全邊界、顯式上限與不變量當成一等公民；限制合法狀態與明確列舉轉移條件，正是讓複雜度不失控的方法。
- **分層而不爆炸**：David Harel 在 *Science of Computer Programming*（1987）提出 *Statecharts: A visual formalism for complex systems*（DOI：`10.1016/0167-6423(87)90035-9`），以階層式與正交區域處理複雜系統，避免用平面笛卡兒積把狀態圖炸開。

## 在 `pure` 裡的實際落地

- [`coo/specs/chat-fsm.v2.json`](https://github.com/ssyuand/pure/blob/main/coo/specs/chat-fsm.v2.json)：單一事實來源定義聊天機器人 6 個狀態（`IDLE`、`RECEIVED`、`WORKING`、`NEED_INPUT`、`WARN`、`DONE`）、`task_priority` 順序與數量上限（如 `active_tasks_max: 32`、`seen_event_ids_max: 128`），由確定性生成器同步產生 Rust 與 Python 程式碼。
- [`coo/rust/pure-fsm/src/typestate.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-fsm/src/typestate.rs)：以 `Machine<S>`（搭配 `Idle`、`Received`、`Working`、`NeedInput`、`Warn`、`Done` 零大小狀態型別）把非法轉移直接擋在編譯期。
- [`coo/specs/task-fsm.v1.json`](https://github.com/ssyuand/pure/blob/main/coo/specs/task-fsm.v1.json)（搭配 [`gen-task-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-task-fsm.py)）：明確定義任務生命週期的 6 個狀態（`backlog`、`open`、`review`、`blocked_owner`、`done`、`dropped`）、`evidence_required_states`（`done`、`dropped` 缺證據拒絕關閉）與 `wip_active_states`（`open`、`review`）。

## 導入檢查清單

- [ ] 所有合法狀態都能列在同一處（沒有隱藏的布林組合）。
- [ ] 合法轉移全部集中在一張表、單一純函式或編譯期 typestate 裡。
- [ ] 非法 `(state, event)` 有明確拒絕路徑，並有負向測試驗證它真的被擋下。
- [ ] 讀改寫流程受鎖／CAS 保護，兩個寫入者同時進場不會互相覆蓋。
- [ ] 容易抖動的外部訊號已加 debounce／cooldown。
- [ ] 上線前有搭配 [窮舉模型檢查器](model-checker.md) 掃過整個轉移空間。

## 參考來源

- Alexis King（2019-11-05）— [*Parse, don't validate*](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)
- TigerBeetle — [*TigerStyle*](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)
- David Harel（*Science of Computer Programming*，1987）— *Statecharts: A visual formalism for complex systems*（DOI：`10.1016/0167-6423(87)90035-9`）
- **`pure` 實作對應**：[`chat-fsm.v2.json`](https://github.com/ssyuand/pure/blob/main/coo/specs/chat-fsm.v2.json) · [`typestate.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-fsm/src/typestate.rs) · [`task-fsm.v1.json`](https://github.com/ssyuand/pure/blob/main/coo/specs/task-fsm.v1.json) · [`gen-task-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-task-fsm.py)
