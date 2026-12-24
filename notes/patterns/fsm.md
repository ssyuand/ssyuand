# 有限狀態機（FSM v2）

> 任何時刻只能待在明確列舉的狀態裡；不在轉移表上的切換，一律直接拒絕。

適用情境：部署流程、背景任務、連線管理、訂單生命週期、守護程式，只要存在多個狀態與事件切換，就能套用。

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

## 導入檢查清單

- [ ] 所有合法狀態都能列在同一處（沒有隱藏的布林組合）。
- [ ] 合法轉移全部集中在一張表或單一純函式裡。
- [ ] 非法 `(state, event)` 有明確拒絕路徑，並有負向測試驗證它真的被擋下。
- [ ] 讀改寫流程受鎖／CAS 保護，兩個寫入者同時進場不會互相覆蓋。
- [ ] 容易抖動的外部訊號已加 debounce／cooldown。
- [ ] 上線前有搭配 [窮舉模型檢查器](model-checker.md) 掃過整個轉移空間。
