# 確定性與可重現性（Determinism / Repeatability）

> 同一份輸入、同一個版本，跑一百次都得到位元級相同的產出與可追溯的結果；不靠「這次運氣好」或「再跑一次試試看」。

> **我的原則（替機器鋪軌）：** 以前寫文件、建置腳本與輸出格式大多只服務人眼；現在這些產物常常直接餵給**其他程式、CI 檢查與 AI Agent**。如果每次重產都飄移，人要多花時間看假 diff，機器也更容易吃到過期或不穩定的脈絡——**把確定性留給護欄與機器介面，把彈性留給推理。**

適用情境：文件／索引生成（含給 LLM 讀的 `llms.txt`）、建置與相依鎖定、事件重播、回歸評測、規則檢查，以及任何 AI 輔助開發中需要反覆驗證與追溯來源的產出物。

## 實際能解決什麼問題

- **每次重產結果都不一樣，diff 充滿噪音**：輸出混入時間戳、未排序的集合順序，或每次都叫 AI 從頭重寫同類程式碼，造成無意義的飄移與審查負擔。
- **「昨天可以跑、今天壞掉」卻追不出差異**：沒有固定輸入、鎖定版本與純函式重播路徑，故障無法穩定重現，除錯退化成猜測。
- **把確定性跟冪等性搞混**：
  - **冪等性（Idempotency）**：同一個操作跑多次，最終狀態不變（`f(f(x)) = f(x)`），重點是「重複執行不重複產生副作用」。
  - **確定性／可重現性（Determinism）**：同一份輸入 `x` 不論何時何地執行，輸出都相同（`x1 = x2 => f(x1) = f(x2)`），重點是「結果穩定、可重現、可追溯」。
  - 兩者常成對使用：事件重播既要**確定性**（相同事件序列重建出相同快照），也要**冪等**（重複 `event_id` 不重複套用）。

## 核心作法

1. **移除隱性非確定因子**：產出物不塞當下時間戳、不用未排序的 `set` 迭代順序、統一換行符（LF）與結尾換行；需要亂數時必須顯式固定 seed。
2. **把「生成」與「飄移檢查」綁在一起**：生成器提供 `--check` 模式，現場重算並逐位元比對磁碟上的產出物，有差異就印出 unified diff 並回傳非零退出碼。
3. **固定輸入與重播路徑**：回歸評測跑在隔離的暫存目錄與固定樣本上；狀態變更留 append-only 事件日誌，搭配純函式重播從頭重建。
4. **把彈性留給推理，把確定性留給護欄**：不要強迫 LLM 本身每次輸出逐字相同（那會抹平探索與推理價值）；該確定性的是外圍的生成器、靜態檢查、測試與驗證關卡。

## 最小範例

```python
import difflib
import json
import sys
from pathlib import Path

def render_manifest(items: list[dict[str, str]]) -> str:
    # 固定排序、移除時間戳、統一 LF 與單一結尾換行
    ordered = sorted(items, key=lambda x: x["name"])
    return json.dumps(ordered, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

def check_or_write(target: Path, content: str, check_only: bool) -> int:
    if not check_only:
        target.write_text(content, encoding="utf-8", newline="\n")
        return 0
    actual = target.read_text(encoding="utf-8") if target.is_file() else ""
    if actual != content:
        diff = difflib.unified_diff(
            actual.splitlines(keepends=True),
            content.splitlines(keepends=True),
            fromfile=f"disk/{target.name}",
            tofile=f"generated/{target.name}",
        )
        sys.stderr.writelines(diff)
        return 1
    return 0
```

> 關鍵細節：若輸出檔同時可能被多個行程讀取，寫入時應再疊加[原子快照](atomic-snapshot.md)，避免檢查端讀到寫一半的檔案。

## 為什麼「服務機器」的時代更需要確定性

- **可重現建置的硬標準**：[Reproducible Builds 定義](https://reproducible-builds.org/docs/definition/)要求在相同的原始碼、建置環境與指令下，任何人都能獨立產出位元級相同的二進位產物；[`SOURCE_DATE_EPOCH`](https://reproducible-builds.org/specs/source-date-epoch/) 規範更明確把「移除當下時間戳」變成跨工具標準。
- **把隱性環境依賴關在門外**：[Bazel Hermeticity](https://bazel.build/basics/hermeticity) 說明密封式（hermetic）建置的關鍵在於顯式宣告所有輸入與相依，不偷偷依賴本機偶然裝了什麼或系統時鐘。
- **文件本身也在服務機器／LLM**：[`llmstxt.org`](https://llmstxt.org/)（Jeremy Howard / Answer.AI 提案）把網站與 repo 索引收斂成乾淨、低噪音的 Markdown 結構供 LLM 直接讀取；當索引由**確定性產生器**而非人工或 AI 臨場重寫，它才能在 CI 裡用 `--check` 逐位元驗證不過期。

## 在 pure 裡的實際落地

- [`coo/scripts/build-llms-txt.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/build-llms-txt.py)：依循 `llmstxt.org` 格式、無時間戳、統一 LF 的確定性產生器，產出 `llms.txt` 與 `llms-full.txt`；`--check` 逐位元比對磁碟檔案，偵測到飄移就回傳非零退出碼。
- [`coo/scripts/gen-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-fsm.py)：從單一 JSON 規格決定性生成 Rust 與 Python 雙端狀態機程式碼，並驗證逐位元一致性。
- [`coo/scripts/check-ci-pins.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-ci-pins.py)：強制 CI workflow 的外部 `uses:` action 鎖定 40 字元小寫 hex commit SHA，並強制 `cargo test`／`clippy`／`build` 帶 `--locked`，避免上游飄移破壞可重現性。
- [`coo/scripts/ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)：以固定樣本與隔離暫存目錄執行回歸檢查，並直接呼叫 `build-llms-txt.py --check` 確認給機器讀的生成物沒有過期。
- `replay_state_events()`（見 [`pure`](https://github.com/ssyuand/pure) 的 `coo/debian/chief-discord.py`）：以純函式確定性重播 `state-events.jsonl` 重建 FSM 快照，同時略過重複 `event_id` 兼顧冪等。

## 常見反模式

- **在版控內的生成物寫入 `generated_at: now()`**：每次重跑都製造假 diff，久了大家直接忽略飄移檢查。
- **每次請 AI 從頭重寫同類樣板／膠水碼**：同一需求每次長得不一樣，不如維護確定性的生成器或腳本。
- **測試偷偷依賴當下時間、網路或活著的本機狀態**：偶發紅燈會摧毀團隊對測試的信任。
- **把確定性硬套在開放式推理或探索對話上**：把 LLM 當死板查表機，反而丟失它擅長的模糊判斷。

## 可重現性檢查清單

- [ ] 連續執行兩次生成，產出物逐位元相同（含換行符與鍵順序）。
- [ ] 生成器內不含當下時間戳、未排序集合輸出或隨機預設值。
- [ ] 具備 `--check` 或 CI 關卡，手動改壞一字就會紅燈並印出 diff。
- [ ] 回歸評測與狀態重播能在乾淨暫存目錄重現，不依賴本機偶然狀態。
- [ ] 已清楚區分「需要確定性的護欄與機器介面」和「保留彈性的 LLM 推理」。

## 參考來源

- Reproducible Builds — [*Definition*](https://reproducible-builds.org/docs/definition/) · [*`SOURCE_DATE_EPOCH` Specification*](https://reproducible-builds.org/specs/source-date-epoch/)
- Bazel Documentation — [*Hermeticity*](https://bazel.build/basics/hermeticity)
- Answer.AI / Jeremy Howard — [*The `/llms.txt` file*](https://llmstxt.org/)
- Polezero — [*How I Actually Use AI as an Embedded Engineer*](https://www.youtube.com/watch?v=CVN2fmDAbyU)（08:28–08:45，比較確定性且可追溯的程式碼生成與每次讓 AI 重寫的差異）
- **`pure` 實作對應**：[`build-llms-txt.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/build-llms-txt.py) · [`gen-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-fsm.py) · [`check-ci-pins.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-ci-pins.py) · [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)
