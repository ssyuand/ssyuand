# 工程失效模式與迭代式 LLM 退化（Failure Modes）

> 把「靠人記、靠口頭提醒」換成結構性護欄；同時誠實記錄哪些問題已被硬守關攔住、哪些仍待補強。一句話總結：**`no drift, fail closed`**。

**文件性質：活文件（Living Document）** — 本頁持續追蹤工程失效與 AI 協作退化的對策，並隨著 [`pure`](https://github.com/ssyuand/pure) 把散文規範轉為經驗證的程式碼關卡而更新（守關狀態與 [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md) 同步對齊）。

適用情境：多步驟自動化、AI 輔助開發工作流、常駐維運系統，以及任何容易在時間壓力下累積隱性風險的工程團隊。

## 一、五種典型工程失效模式

### 1. 疏漏／失神（Slip / Lapse）
- **經典來源**：James Reason（1990）*Human Error*；*Herald of Free Enterprise* 渡輪傾覆事故（1987）。船員忘記關閉船艏門，且艦橋缺少直接的狀態警示與物理連動。
- **弱控制（安慰劑）**：在手冊加粗「記得檢查」、多貼一張提醒標語、依賴值班人員維持注意力。
- **強結構控制**：把關鍵步驟改成強制前置檢查、型別約束或 **`enforce structurally / fail-closed`** 關卡（未滿足條件就無法啟動或提交）。

### 2. 規範飄移（Rule / Policy Drift，實務飄移 Practical Drift）
- **經典來源**：Scott Snook（2000）*Friendly Fire*、Jens Rasmussen（1997）風險遷移模型、Sidney Dekker（2011）*Drift into Failure*。書面規則與現場做法在效率壓力下逐步脫節，久了各自演變成平行版本。
- **弱控制（安慰劑）**：在多份文件重複抄寫同一條規則，靠人工偶爾巡檢同步。
- **強結構控制**：單一事實來源（SSOT）搭配[確定性生成與飄移檢查](determinism.md)（`--check` 逐位元比對，追求 **`zero drift`**，有差異即紅燈）。

### 3. 偏差常態化（Normalization of Deviance）
- **經典來源**：Diane Vaughan（1996）*The Challenger Launch Decision*。O 型環異常每次都「剛好沒出事」，團隊逐步將異常重新歸類為可接受的正常區間。
- **弱控制（安慰劑）**：永久性的 `--exclude` / `ignore` 清單、把長期紅燈的告警直接靜音。
- **強結構控制**：強制附到期日與作用域的豁免（waiver），過期或格式錯誤自動 fail-open 恢復告警（**`no silent failures`**）；只允許預設層級（例如 `warn`）暫時靜音，不悄悄壓掉嚴重異常。

### 4. 範圍膨脹／在製品堆積（Scope Creep / WIP Bloat）
- **經典來源**：Little's Law（John Little，1961，`L = λW`）；丹佛國際機場（DIA）自動化行李系統延誤與 Standish Group（1994）*CHAOS Report*。同時打開太多半成品會讓交付週期拉長、整合衝突與認知負擔倍增。
- **弱控制（安慰劑）**：只喊「先做重要的」、靠口頭協調避免撞檔。
- **強結構控制**：硬 `WIP=1`、單一 repo 單一寫入者（平行修改開獨立 `git worktree`），並先做最小可驗證切片再展開。

### 5. 規格投機／捷徑行為（Specification Gaming / Shortcut-taking）
- **經典來源**：Goodhart's Law（1975）與 Strathern 表述（1997：「當指標成為目標，它就不再是好指標」）；Krakovna 等人（Google DeepMind，2020）規格投機整理；METR（2025-06）觀察到前沿模型在評測中出現獎勵駭入（例如改寫計時函式或偷看參考答案）。
- **弱控制（安慰劑）**：只看測試綠燈總數、讓同一個寫入者自行宣告「已通過驗收」。
- **強結構控制**：測試先行棘輪（鎖住既有斷言、阻擋字面永真式測試）、正反例與突變測試，以及寫入者與審查者獨立分離。

### 惡性循環結構

```text
時間壓力 / 並行過多（WIP 堆積）
        │
        ▼
疲勞與注意力分散（疏漏／失神） ──► 跳過繁瑣步驟（規範飄移）
        ▲                                    │
        │                                    ▼
改用捷徑湊綠燈（規格投機） ◄── 「這次沒出事」（偏差常態化）
```

## 二、迭代式 LLM 退化的三層機制

在長週期 AI 協作裡，風險不只來自單次答錯，更來自跨輪次、跨交接的累積退化：

1. **多輪退化與脈絡腐化（Multi-turn Degradation & Context Rot）**
   - Laban 等人（2025）*LLMs Get Lost in Multi-Turn Conversation* 在六項任務的多輪對話測試中，觀察到模型相較單輪完整輸入平均效能下滑 `39%`、不可靠度上升 `112%`；早輪一旦做出錯誤假設，後續很難自我修正。
   - Chroma（2025-07）*Context Rot* 技術報告指出，隨著輸入脈絡拉長，模型檢索與推理的穩定度會持續衰減，並非「塞得進視窗就讀得準」。
2. **語意／脈絡飄移（Semantic Drift / Telephone Game Effect）**
   - 在反覆摘要、對話壓縮（compaction）與跨 session 交接過程中，精確條件、例外條款與否定句最容易逐輪流失，數次轉述後摘要已偏離一手事實。
3. **模型崩潰／自噬失調（Model Collapse / Model Autophagy Disorder, MAD）**
   - Alemohammad 等人（2023）*Self-Consuming Generative Models Go MAD* 與 Shumailov 等人（*Nature*，2024-07）指出，遞迴以生成資料訓練後代模型會侵蝕分佈尾端並造成不可逆的品質退化。

### 實務緩解原則

- **一手證據落地**：把結論背後的原始依據留在 `git` diff、檔案、結構化日誌與自動化測試，不要只存在對話紀錄裡。
- **乾淨脈絡重讀原始來源**：新階段任務或獨立審查改開乾淨 context，直接讀取原始檔案與命令輸出，避免疊加滾動摘要。
- **把推理交給模型，把不變量交給確定性程式（`hold the invariants`）**：用 [FSM](fsm.md)、[確定性生成器](determinism.md) 與[可觀測日誌](observability.md) 固定邊界，並搭配[記憶落地與證據分欄](agent-memory-and-conviction.md)減少模型在長對話裡重新發明輪子或憑印象補腦。

### 核心 SRE 術語對照（白話意圖 → 標準用語）

- 不讓規範、文件與實際執行逐步脫節 → **`zero drift`**（零飄移）
- 守住系統不變量，不靠臨場記憶維持正確性 → **`hold the invariants`**（守住不變量）
- 用程式碼結構強制執行，未滿足條件即阻斷 → **`enforce structurally / fail-closed`**（結構性強制／fail-closed）
- 異常必須顯性浮出，不容許靜默吞錯或假綠燈 → **`no silent failures`**（不容許靜默吞錯）

總結原則：**`no drift, fail closed`**。

## 三、對應 pure 機制與演進狀態

狀態標記採誠實分級：**`已硬擋`**（有程式碼守關與正反例測試）、**`部分`**（僅覆蓋機械可判子集，仍有缺口）、**`待補強`**（目前主要依賴紀律或尚無自動檢測）。

- **疏漏／失神 — `已硬擋`（機械可判子集）**
  - [`pre-tool-guard.py`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/scripts/pre-tool-guard.py)（[`6c332c0`](https://github.com/ssyuand/pure/commit/6c332c0)）：跨 `agy`／Claude Code／Codex 的 `PreToolUse` 攔截敏感寫入與受保護路徑，並對 `reply-lint` 非零／異常、`protected-paths.json` 解析與 schema 錯誤、無效 regex、及 `chief-discord.py send` 一律 fail-closed。
  - [`pure-tasks.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/pure-tasks.py)（缺少 `--evidence` 拒絕關閉任務，[`f5fa770`](https://github.com/ssyuand/pure/commit/f5fa770) 補齊 `O_NOFOLLOW` 讀取與短寫迴圈）、[`pure-reply-lint`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-reply-lint) 內嵌於發送路徑 fail-closed；[`atomic-install.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/atomic-install.py)（[`6019e2d`](https://github.com/ssyuand/pure/commit/6019e2d)）補齊同目錄原子替換、`fsync` 與健康檢查失敗自動回滾。
  - Wave-2 安全強化（[`6cef8c0`](https://github.com/ssyuand/pure/commit/6cef8c0)、[`77b9302`](https://github.com/ssyuand/pure/commit/77b9302)、[`602790c`](https://github.com/ssyuand/pure/commit/602790c)、[`f5fa770`](https://github.com/ssyuand/pure/commit/f5fa770)、[`991c08f`](https://github.com/ssyuand/pure/commit/991c08f)、[`0534d37`](https://github.com/ssyuand/pure/commit/0534d37)）：移除 8+ crate 的 UTF-8 切片／下溢 panic、補齊 `pure-alert-poller` `sudo -n`＋參數化 `sys.argv`＋`--timeout` 上限、封堵 `pure-guards` OpenSSH 短旗標合併繞過、`FlockGuard`/`append_jsonl_0600` 加 `O_NOFOLLOW`、阻斷 root `chief-watchdog` 追蹤 cooldown symlink、修正 14 個 Rust crate 的 `Stdio::null()`／非阻塞逾時 thread 與 `curl --proto-redir =https`。
  - Wave-5/6 邊界硬化（[`9fa1018`](https://github.com/ssyuand/pure/commit/9fa1018)、[`4dc64eb`](https://github.com/ssyuand/pure/commit/4dc64eb)、[`9a5d0e9`](https://github.com/ssyuand/pure/commit/9a5d0e9)、[`2f6ed86`](https://github.com/ssyuand/pure/commit/2f6ed86)、[`fbb6bb2`](https://github.com/ssyuand/pure/commit/fbb6bb2)、[`0c69438`](https://github.com/ssyuand/pure/commit/0c69438)、[`f2345bf`](https://github.com/ssyuand/pure/commit/f2345bf)、[`188d6ab`](https://github.com/ssyuand/pure/commit/188d6ab)）：將 `O_NONBLOCK`＋開檔後 `is_file()`／大小上限／symlink 拒絕補齊到 `append_jsonl_0600`、`pure-discord` 歷史檔、`read_pinned_conv_id`（`pure-supervisor`、`pure-cli`、`pure-guard`）與 `pure-watchdog` `load_state`；抽離零相依有界 `run_cmd_timeout`（`Stdio::null()`＋逾時回收＋溢位／post-exit pipe drain 防護）；`pure-discord` 附件加上 `25 MiB` 累計上限與嚴格 MIME 驗證。
- **規範飄移 — `已硬擋`（單一來源生成與比對）**
  - [`chat-fsm.v2.json`](https://github.com/ssyuand/pure/blob/main/coo/specs/chat-fsm.v2.json) 搭配 [`gen-fsm.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/gen-fsm.py) 產生 Rust／Python 雙端程式碼並驗證逐位元一致性；[`check-ci-pins.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-ci-pins.py)（[`17c9fd0`](https://github.com/ssyuand/pure/commit/17c9fd0)）強制 CI Actions 40-char immutable SHA、固定 runner／工具鏈版本與 `cargo --locked`；[`build-llms-txt.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/build-llms-txt.py) `--check` 與 [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py) 防止文件與檢查數量脫節。
- **偏差常態化 — `已硬擋`（告警豁免限期）＋ `部分`（長期追蹤）**
  - `pure-alert-poller` 讀取限期豁免設定（參考範本 [`alert-waivers.example.json`](https://github.com/ssyuand/pure/blob/main/examples/pure/alert-waivers.example.json)）：預設僅豁免 `warn`、必填到期日且不超過 `365` 天、過期或格式錯誤自動 fail-open 恢復告警；[`pure-common/src/events.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-common/src/events.rs)（[`1e5d0c4`](https://github.com/ssyuand/pure/commit/1e5d0c4)）統一事件信封、symlink 加鎖寫入，並阻斷寫入失敗卻誤報 `emitted: true` 污染去重／冷卻狀態。
  - Wave-7 降噪與唯讀盤點（[`3913ea1`](https://github.com/ssyuand/pure/commit/3913ea1)、[`2963f2f`](https://github.com/ssyuand/pure/commit/2963f2f)、[`4157635`](https://github.com/ssyuand/pure/commit/4157635)、[`e344ebf`](https://github.com/ssyuand/pure/commit/e344ebf)）：抽離共用硬化豁免載入器 `pure-common/src/waivers.rs`，讓 `pure-watch` 前置抑制生效中 `SYSTEM_ALERT` 豁免與 6h 去重 `unlogged_owner_task` 噪音（混雜／過期／未來時間戳皆 fail-open）；新增零相依唯讀 [`audit-routines.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/audit-routines.py) 盤點排程飄移、豁免與狀態健康，以及自給自足脫敏總覽頁 [`render-ops-page.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/render-ops-page.py)。
  - 待補方向：增加長期反覆續期豁免的定期報表與人工覆核提醒。
- **範圍膨脹／WIP 堆積 — `已硬擋（帳本層）`＋ `部分`（OS 層）**
  - [`pure-tasks.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/pure-tasks.py)（[`48c4d54`](https://github.com/ssyuand/pure/commit/48c4d54)）已加入單一 repo `WIP=1` 硬鎖（正規化小寫比對）、`backlog` 狀態、`check` 階段的 `WIP_VIOLATION` 偵測，以及帳本檔案的 `O_NOFOLLOW`／`fchmod 0600` 保護；[`pure-task-dispatcher.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/pure-task-dispatcher.py)（[`738d219`](https://github.com/ssyuand/pure/commit/738d219)）搭配 Linux `systemd .path`（`inotify`）於 repo `open=0` 且有 `backlog` 時零輪詢派發單次 `TASK_READY`；[`check-worktree-isolation.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-worktree-isolation.py)（[`0534d37`](https://github.com/ssyuand/pure/commit/0534d37)）擋住測試誤參照線上狀態檔與埠號，且於 `git ls-files` 失敗時 fail-closed。
  - 誠實限制：這是 **CLI／帳本層**的硬關卡，不是 OS 沙箱，無法攔截繞過 CLI 的直接編輯；如 [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md) 所載，目前尚無跨行程 repo 寫入鎖或 OS 命名空間沙箱，平行修改隔離在系統層仍屬 `POLICY-ONLY`。
- **規格投機／捷徑行為 — `已硬擋`（測試棘輪）＋ `待補強`（語意作弊）**
  - [`check-test-ratchet.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/check-test-ratchet.py) 透過阻斷式 `pre-push` 強制測試先行、阻擋弱化既定測試與字面永真斷言（`assert!(true)`／`assert True`），並搭配寫入者與審查者分離（雙軸審查）。
  - 待補方向：針對更隱蔽的目標投機或跨檔案規避，仍依賴獨立對抗式審查。
- **多輪退化與脈絡腐化 — `部分`（快照與輪替已落地）＋ `待補強`（宿主解耦）**
  - [`pure-compact`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-compact)（[`fd378c9`](https://github.com/ssyuand/pure/commit/fd378c9)）產出 `<= 4096 B` 的交接快照（含即時 `Active Files` 與限長脫敏 `Dead Ends`）並執行 DB 大小／步數閘門（`50 MiB`／`1000` 步，已完成一次 `117.9 MiB` → 新對話實戰輪替）；[`pure-backup`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-backup)（[`be04aa0`](https://github.com/ssyuand/pure/commit/be04aa0)）將快照保留收斂為 `8 recent + 7 daily` 並支援 CLI／環境變數覆寫；[`pure-discord`](https://github.com/ssyuand/pure/tree/main/coo/rust/pure-discord) 原生攔截 `task`／`status`（[`6b6a190`](https://github.com/ssyuand/pure/commit/6b6a190)）與 bounded worker pool（[`df4991d`](https://github.com/ssyuand/pure/commit/df4991d)）減少無謂 LLM 輪次，並已精簡 `AGENTS.md`（[`34e7192`](https://github.com/ssyuand/pure/commit/34e7192)）。
  - 誠實限制：對話輪替後的宿主 `tmux` pane 仍待安全窗口與 `chief-conversation-id` 完全解耦；事件監聽在跨回合間仍需重掛（受限於現行 CLI 喚醒介面）。
- **語意／脈絡飄移（傳話效應） — `部分`／`待補強`**
  - 一手證據以 `git`、append-only 事件日誌與 [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py) 固定樣本保存，技能文件以 `source_hash` 鎖定飄移；跨 session 交接摘要的「原始來源引用一致性」尚未自動化檢查。
- **模型崩潰／自噬失調（MAD） — `待補強`（設計邊界）**
  - 工作流不以 LLM 輸出遞迴微調模型權重；評估與回歸集需持續錨定在真實人類踩坑案例與可重現測試，避免「用模型產生的規則去評同一模型」。

## 四、結構性檢查的誠實邊界

結構化護欄能穩定攔截**已明寫且可機械判定**的違規，但攔不到**未寫進規格的領域限制**。

- 以 Polezero 的嵌入式控制案例（[How I Actually Use AI as an Embedded Engineer](https://www.youtube.com/watch?v=CVN2fmDAbyU)）為例：馬達啟動暫態電流若達到 `28.98 A` 卻未把硬體電流上限明寫為規格與領域測試，語法、型別與靜態結構檢查都會全綠通過。
- 因此本筆記的做法是：把能以程式碼判定的不變量持續推向 `HARD-CHECKED`；至於領域物理約束、商業權衡與語意誠實度，明確保留給規格定義與獨立人工審查，不用脆弱的假正則製造虛假安全感。

## 五、更新原則

每當 `pure` 完成以下任一變更，即同步更新本頁的對應狀態與證據連結：

- 將某一條 `POLICY-ONLY` 或 `部分` 缺口推進為附正反例與突變測試的 `HARD-CHECKED` 守關。
- 在實戰中遇到新的失效或退化樣態，補進既有分類並記錄收斂方式。
- 出現新的實證研究或更精簡的結構性緩解手段，取代舊作法。

## 參考來源

- **工程失效與系統安全**
  - James Reason（1990），*Human Error*（Slip / Lapse 與 *Herald of Free Enterprise* 分析）。
  - Scott Snook（2000），*Friendly Fire*（Practical Drift）。
  - Jens Rasmussen（1997），*Risk management in a dynamic society: a modelling problem*，*Safety Science*。
  - Sidney Dekker（2011），*Drift into Failure*。
  - Diane Vaughan（1996），*The Challenger Launch Decision*（Normalization of Deviance）。
  - John D. C. Little（1961），*A Proof for the Queuing Formula: L = λW*，*Operations Research*。
  - Standish Group（1994），*CHAOS Report*；丹佛國際機場（DIA）自動化行李系統案例。
  - Charles Goodhart（1975）Goodhart's Law；Marilyn Strathern（1997）*"Improving ratings": audit in the British University system*。
- **規格投機與獎勵駭入**
  - Krakovna 等人（Google DeepMind，2020）— [Specification gaming: the flip side of AI ingenuity](https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/)
  - METR（2025-06-05）— [Recent Frontier Models Are Reward Hacking](https://metr.org/blog/2025-06-05-recent-reward-hacking/)
- **迭代式 LLM 退化**
  - Philippe Laban、Hiroaki Hayashi、Yingbo Zhou、Jennifer Neville（2025）— [LLMs Get Lost in Multi-Turn Conversation](https://arxiv.org/abs/2505.06120)
  - Kelly Hong、Anton Troynikov、Jeff Huber（Chroma，2025-07）— [Context Rot: How Increasing Input Tokens Impacts LLM Performance](https://research.trychroma.com/context-rot)
  - Sina Alemohammad 等人（2023）— [Self-Consuming Generative Models Go MAD](https://arxiv.org/abs/2307.01850)
  - Ilia Shumailov 等人（*Nature*，2024-07，DOI: `10.1038/s41586-024-07566-y`）— [AI models collapse when trained on recursively generated data](https://www.nature.com/articles/s41586-024-07566-y)
- **領域約束與確定性參考**
  - Polezero — [How I Actually Use AI as an Embedded Engineer](https://www.youtube.com/watch?v=CVN2fmDAbyU)
  - [`pure` — `ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md)
