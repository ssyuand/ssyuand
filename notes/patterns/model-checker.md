# 窮舉模型檢查器（Exhaustive Model Checker）

> 上線前用幾十行 BFS 把所有可達的 `(state, event)` 組合全部跑過一遍；靠數學窮舉找死角，不靠事後祈禱。

適用情境：只要核心邏輯能抽成純函式 `step(state, event) -> next_state`（通常對應 [有限狀態機](fsm.md)），而且狀態空間有限（數十到數十萬個節點），就能在毫秒到秒級完成驗證。

## 實際能解決什麼問題

- **半夜三點才炸出的罕見死鎖**：某條平常人工測不到的邊界組合（例如「重試中同時取消＋逾時」）讓狀態卡死在非終態，永遠沒有合法出路。
- **漏擋的非法狀態轉移**：改了轉移邏輯或加了新事件後，沒人記得補手動測試，結果不該被接受的切換靜默通過並搞壞狀態。
- **不變量被悄悄打破**：某條冷門路徑讓重試次數超過上限、或讓 `DONE` 狀態缺少必要產出，靠人眼 review 極容易漏掉。

## 檢查什麼

1. **合法轉移後的不變量（Invariants）**：例如「`DONE` 狀態不能沒有產出」、「重試次數不得超過上限」、「互斥資源不能同時被兩邊佔有」。
2. **非法轉移必須被拒絕**：未在轉移表內的 `(state, event)` 呼叫 `step` 時一定要丟錯／回失敗，不可靜默吞掉。
3. **無意外死鎖（Deadlock）**：除了明確標記的終態（terminal states）之外，每個可達狀態至少要有一條合法出路。
4. **無孤兒不可達狀態**（選用）：列舉出的所有狀態都應能從初始狀態到達，避免殘留死碼。

## 最小範例

```python
from collections import deque

def check_model(initial, all_states, all_events, terminal_states, transitions, step, check_invariants):
    seen = {initial}
    queue = deque([initial])

    while queue:
        state = queue.popleft()
        check_invariants(state)

        outgoing = 0
        for event in all_events:
            if (state, event) in transitions:
                outgoing += 1
                next_state = step(state, event)
                assert next_state == transitions[(state, event)], (
                    f"mismatch: {state} + {event} -> {next_state}"
                )
                if next_state not in seen:
                    seen.add(next_state)
                    queue.append(next_state)
            else:
                # 負向驗證：非法事件必須被拒絕
                try:
                    step(state, event)
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"illegal transition accepted: {state} + {event}")

        if state not in terminal_states:
            assert outgoing > 0, f"deadlock at non-terminal state: {state}"

    unreachable = set(all_states) - seen
    assert not unreachable, f"unreachable states: {unreachable}"
    return len(seen)
```

## 防止空間爆炸的原則

- **把業務資料抽象掉**：模型檢查只保留會影響轉移與不變量的欄位（例如 `retries ∈ {0, 1, 2, 3}`，而不是整段 HTTP 回應或真實時間戳）。
- **把重試／冷卻上限設小**：上限從 100 改成 3，狀態數掉兩個數量級，結構錯誤一樣會被抓到。
- **直接放進 CI／單元測試**：跑完只需幾毫秒，每次改轉移表或新增事件都會自動擋住回歸。

## 檢查清單

- [ ] 核心轉移邏輯是純函式（沒有隱蔽的 I/O、時鐘或隨機數）。
- [ ] 已對每個可達狀態驗證不變量。
- [ ] 已驗證所有未列出的 `(state, event)` 都會明確拒絕。
- [ ] 已驗證非終態不會出現無出路死鎖。
- [ ] 做過突變 sanity check：故意拿掉一個保護條件或漏擋一個非法轉移時，檢查器真的會轉紅失敗。
