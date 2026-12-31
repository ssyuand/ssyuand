# 窮舉模型檢查器（Exhaustive Model Checker）

> 上線前用幾十行 BFS 把所有可達的 `(state, event)` 組合全部跑過一遍；靠數學窮舉找死角，不靠事後祈禱。

> **我的原則（替機器鋪軌）：** 寫給人看的 code review 與抽樣測試很難抓出「第 7 步取消同時逾時」的罕見死鎖，AI 寫程式時更會漏掉冷門交叉路徑。只要狀態空間有限，就交給**確定性 BFS 檢查器**把圖走一遍——這比多跑幾輪人工討論可靠。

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

## 為什麼連小工具也值得做輕量窮舉檢查

- **實務證明形式化檢查抓得到「人眼漏掉的洞」**：Chris Newcombe 等人在 *Communications of the ACM*（2015）發表 [*How Amazon Web Services Uses Formal Methods*](https://www.amazon.science/publications/how-amazon-web-services-uses-formal-methods)（DOI：`10.1145/2699417`），分享 AWS 在分散式系統上使用 TLA+ 提前找出設計層的罕見錯誤——這不是學術炫技，而是避免上線後才用真實事故繳學費。
- **不一定要先學重型工具才能開始**：[Learn TLA+](https://learntla.com/) 展示如何把複雜系統抽象成狀態、轉移與不變量；而在更小的單機工具上，幾十行零相依 Python BFS 就已經能擋住「不可達孤兒狀態」「死鎖」與「非法轉移漏擋」。
- **確定性模擬把時間與故障壓進本機**：FoundationDB 官方文件 [*Simulation and Testing*](https://apple.github.io/foundationdb/testing.html) 將整個分散式叢集與故障注入放進單執行緒確定性模擬器，讓原本要跑幾個月才撞到的邊界條件可以在測試階段穩定重現。

## 在 `pure` 裡的實際落地

- [`coo/scripts/gen-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-fsm.py)：`validate_spec` 在每次生成程式碼與 `--check` 前執行兩道圖不變量檢查——前向 BFS 確認所有狀態皆可從 `initial_state` 到達，反向 BFS 確認所有狀態都能回到 `initial_state`（無死鎖）。
- [`coo/scripts/gen-task-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-task-fsm.py)：`validate_spec` 同樣以 BFS 驗證所有狀態皆可從 `allowed_initial_states` 到達，且每個非終態都有路徑抵達至少一個終態（`done`／`dropped`）。

## 檢查清單

- [ ] 核心轉移邏輯是純函式（沒有隱蔽的 I/O、時鐘或隨機數）。
- [ ] 已對每個可達狀態驗證不變量。
- [ ] 已驗證所有未列出的 `(state, event)` 都會明確拒絕。
- [ ] 已驗證非終態不會出現無出路死鎖，且沒有意外的不可達狀態。
- [ ] 做過突變 sanity check：故意拿掉一個保護條件或漏擋一個非法轉移時，檢查器真的會轉紅失敗。

## 參考來源

- Chris Newcombe 等人（*CACM*，Vol. 58, No. 4，2015）— [*How Amazon Web Services Uses Formal Methods*](https://www.amazon.science/publications/how-amazon-web-services-uses-formal-methods)（DOI：`10.1145/2699417`）
- FoundationDB 官方文件 — [*Simulation and Testing*](https://apple.github.io/foundationdb/testing.html)
- Hillel Wayne — [*Learn TLA+*](https://learntla.com/)
- **`pure` 實作對應**：[`gen-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-fsm.py) · [`gen-task-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-task-fsm.py)
