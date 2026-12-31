# 別靠 Agent 自動記憶，也別拿「賭命式提問」當驗證

> 我本來就不信靠人記，現在連 AI 的「自動記憶」也不信：硬規矩、操作與決策理由顯性落地進 repo，重大判斷則把「實證」與「推論」硬拆開，用反證與獨立審查收斂，不靠語氣發誓。

適用情境：長期與 AI 協作維護系統、跨視窗／跨模型交接、排程與腳本維運，以及任何容易在「它好像記得」和「它講得很篤定」裡悄悄走偏的工作流。

這篇不是外部觀點的摘錄，而是把我原本在 [`README`](../../README.md) 與 [失效模式筆記](failure-modes.md) 裡的既有做法——**「不靠人記，壞過一次就寫成自動化測試或硬守關」「先重現，再改程式碼」「`no drift, fail closed`」**——對照 Takuya Matsuyama、Lauren Tan 與 Linus Torvalds 的實戰觀點後，整理出的下一版進化。

## 實際能解決什麼問題

- **AI 自己補腦錯誤前提，還越跑越歪**：自動記憶最危險的不是遺忘，而是替你編出一個聽起來很合理的錯誤理由，存進隱藏記憶檔後，下一輪直接拿它當既定事實推論。
- **文件跟程式對不上時，AI 擅自「修漂亮」掩蓋真問題**：為了把 diff 或回覆湊齊，默默改掉註解或其中一邊的設定，導致真正的排程錯誤或規格飄移永遠沒被看見。
- **AI 當好好先生，或沒證據卻講得很滿**：平時一次丟三個模糊選項留退路；被追問「確定嗎」或激一句「敢不敢拿命賭」時，如果手上根本沒跑驗證，也只是換成更篤定的口氣繼續猜。

## 一、從「不靠人記」進化到「不靠 AI 自動記憶」

Takuya Matsuyama（`craftzdog`）在 [*Why I don't rely on agent memory*](https://youtu.be/aDPGBERwoHc)（[部落格原文](https://www.devas.life/why-i-dont-rely-on-agent-memory/)，2026-12-29）談的核心，跟我在 [工程失效模式](failure-modes.md) 追的[規範飄移與脈絡腐化](failure-modes.md#二迭代式-llm-退化的三層機制)其實是同一件事：**讓 AI 自己決定要記什麼，本身就在放大不確定性。**

他舉過一個很典型的實例：他只要求 AI「用 Playwright」，結果自動記憶擅自記成「為了做多寬度全頁截圖」；實際上他真正的理由是「討厭 Chrome 擴充功能搶視窗焦點」。這種錯一旦落進隱藏記憶，除非你主動翻開它，否則會一直以錯誤前提污染後續判斷。

### 把我的三層紀律再切得更明確

這跟 `pure` 既有結構幾乎重合，差別在於我把它明確分成「讀現況去哪、查理由去哪、靠什麼擋錯」，不再讓所有資訊混在同一個聊天脈絡或記憶檔裡：

| 存放層級 | 解決什麼問題 | 我的對應落地（以 [`pure`](https://github.com/ssyuand/pure) 為例） |
|---|---|---|
| **硬規則 → Git 版控（＋程式碼守關）** | 換機器、換工具、換模型都跑同一套，不賭某個工具的私有記憶 | [`AGENTS.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/rules/AGENTS.md) 放規則；高風險邊界直接下沉成 [`pre-tool-guard.py`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/scripts/pre-tool-guard.py) 與 [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md) 誠實矩陣 |
| **固定操作 → Skill＋確定性腳本** | 不靠 AI 每次現場即興發揮，跑一次跟跑十次一致（見[確定性](determinism.md)） | Takuya 在自己的 repo 放固定腳本；`pure` 收斂成 `coo/scripts/` 的 [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)、[`audit-routines.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/audit-routines.py)、[`render-ops-page.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/render-ops-page.py) |
| **決策理由／研究／淘汰方案 → 明確紀錄** | 區分「現在怎麼運作」與「當初為什麼這樣改」；新開視窗直接指定要讀哪份 | [`docs/DECISIONS.md`](https://github.com/ssyuand/pure/blob/main/docs/DECISIONS.md) 固定五欄：改了什麼、取捨與被否決方案、實測正面效果、副作用／邊界、由誰硬守關 |

這樣一來，「現在怎麼跑」直接讀程式碼（含寧長勿模糊的命名，例如 Takuya 在 Inkdrop 舉的例子：區分 `restoreCachedNavigationEditorState` 與 `restoreSavedNavigationEditorState`）；「當初為何這樣選」直接讀決策紀錄，不必為了追上每個 commit 把每行筆記都重寫一遍。

### 最值得直接吸收的新規矩：遇到不一致，不准默默湊齊

Takuya 在 agent 規則裡明定了一條我決定納進來的高槓桿原則：

> **當說明文件與程式碼不一致時，依現有程式碼慣例繼續做，但在最後回覆裡逐項列出所有不一致；禁止默默改其中一邊去湊齊，交由人決定哪邊才算數。**

放進日常維運就很具體。例如某支健康檢查 timer 的說明寫著「`UTC 22:00` 執行」，但單元設定裡的 `OnCalendar=*-*-* 22:00:00` 漏了 `UTC` 時區後綴，實際一直跑在當地時間 `22:00`。如果 AI 看到不一致就順手把註解改成當地時間，表面上「文件同步了」，實質上排程已經默默跑錯時區而且沒人知道。**顯性攤開衝突，比假裝一致更有價值。**

## 二、把「敢不敢拿命賭」升級成證據分欄與反證紀律

Lauren Tan（`@poteto`）在 [2026-12-31 的貼文](https://x.com/poteto/status/2138460115108057535) 丟了一個尖銳的 prompt：

> *"do you have high conviction in your recommendations? would you be willing to risk your life for these decisions?"*
> （你對你的建議真的有高把握嗎？你願意拿你的命來賭這些決定嗎？）

這句話的作用，其實跟我平常追問的「你確定嗎」一樣：它能把模型逼出「安全順從、列三個選項各打五十大板」的預設模式，迫它先回頭抓自己最站不住腳的假設，把心虛的推測縮回去。

**但只靠這句話有明顯漏洞：** 它終究只是語言上的自我壓力測試。如果 AI 手上根本沒跑測試、沒翻日誌、沒查現場狀態，你逼它發誓十次，它也只是換一套更篤定的措辭繼續猜，反而更容易滑進誇大口吻與假信心。

所以在我的系統裡，不會把「賭命式提問」當驗收標準，而是把它翻譯成四道能執行的硬做法：

| 語言上的自我施壓（軟） | 進化後的工程等價做法（硬） |
|---|---|
| 「你真的有把握嗎？」 | **實證與推論強制分欄**：明確寫出哪些是剛才實跑／實查得出的輸出，哪些只是推論，不知道就標 `〔未知〕`。 |
| 「哪裡可能會錯？」 | **反證條件（Falsification）**：先說清楚「什麼現象會證明我現在的判斷是錯的」，再去跑能推翻它的負向／突變測試。 |
| 「自己再想一遍」 | **獨立雙軸審查（Standards / Spec 分開判）**：寫入者與審查者分離、審查端開乾淨脈絡直接讀 diff 與跑指令，不繼承彼此的自我說服（見 [`review.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/skills/review.md)）。 |
| 「敢不敢賭命？」 | **五階證據梯（Proof Bar）**：`Claim → Citation → Walked bad case → Ran real code → Reproduced live`；安全與正確性主張至少做到第 4 階（真的執行會大聲失敗的程式），現場事故做到第 5 階。 |

換句話說，那句提問唯一適合出場的時機，是**拍板不可逆或高衝擊動作（刪檔、改架構、正式部署）之前**，用來當最後一次壓力檢查——而且必須回答「哪條證據撐住它」，不能只回答「我很有把握」。

## 三、規模大了不能靠硬記每一行：Linus Torvalds 怎麼把關全局

2026 年 Open Source Summit India 的對談（[*Keynote: Linus Torvalds in Conversation with Dirk Hohndel*](https://www.youtube.com/watch?v=YKkEe-PxW10&t=680s)，2026-07-01）裡，Linus 有一段在社群被瘋傳的片段：

> *"I hardly read code at all anymore. I'm not a programmer, I'm a development lead... when you have 35 million lines of code, nobody can understand that code."*（`11:20`–`12:22`）

社群貼文常常只剪到「我不看程式碼、只靠信任」，但真正貼近工程現實的是**緊接在後面、常被剪掉的這段**（`12:22`–`12:37`）：

> *"When I do a pull request, I want to understand the bigger picture. It's one of the reasons I ask pull requests to have very good explanations, because I will read the explanations. I want to understand what's going on."*

把這段跟我的工作流放在一起，結論其實更尖銳：

- **注意力本身有物理上限**：規模一旦越過單人腦袋能裝下的範圍（Linux 是 3500 萬行，AI 時代則是高速產出的大量改動），硬靠肉眼逐行盯死或憑印象記憶，遲早會變成整個系統的瓶頸。
- **關鍵差異在於「信任基礎不同」**：Linus 能放心合併那 200 個 pull request，是因為背後是合作數年甚至數十年的核心維護者；**面對 AI Agent，我們沒有這種幾十年的信任資產。** AI 沒有聲譽成本，也不會在下次記得自己上次猜錯的原因。
- **所以把關層不能省，只是換成結構化形式**：沒有人的信任網路，就必須用**確定性硬守關＋自動化測試＋獨立雙軸審查**守住底層細節，同時要求每次變更都留下像 Linus 要求 PR 那樣清楚的「改了什麼、為什麼這樣選、實測證據是什麼」——這正是 [`docs/DECISIONS.md`](https://github.com/ssyuand/pure/blob/main/docs/DECISIONS.md) 與[雙軸審查 `review.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/skills/review.md) 要解決的事。

## 四、合成一條進化後的工作流

外部案例的價值，不在於照抄別人的口號，而在於**驗證原本的工程判斷哪裡站得住腳，並補上原本還沒明寫的那一刀**：

| 我原本的信條（[`README`](../../README.md)） | 這三篇給了什麼佐證 | 進化後新增的具體紀律 |
|---|---|---|
| 壞過一次的問題寫成硬檢查，不再靠人記 | Takuya 的 Playwright 案例證明連 AI 自動記憶也會補腦錯誤前提 | **規則放 Git、操作放腳本、理由放 `DECISIONS.md`**；且**文件與程式不一致時禁止默默修單邊，逐項列出交給人決定** |
| 先重現再改程式；沒看過紅燈的測試不算測試 | Lauren Tan 的提問戳破 AI 預設留退路的習慣，也暴露「沒證據只會越猜越篤定」 | 拍板重大變更前強制**實證 vs 推論／`〔未知〕` 分欄**，搭配**反證條件、五階證據梯與獨立雙軸審查** |
| 守住全局邊界，不靠肉眼逐行硬記 | Linus Torvalds 在 3500 萬行規模下靠信任網路與清楚的 PR 說明掌握全局（`12:22–12:37`） | 面對沒有長期信任資產的 AI，**用硬守關與測試取代盲信**，並強制每次變更附清楚的決策脈絡與實測說明 |

把這三條接回日常迴路後，整個流程長這樣：

```text
新視窗 / 新任務
   │  不賭自動記憶：直接指定讀 Git 規則 + docs/DECISIONS.md
   ▼
實作 / 排查
   │  遇到文件與程式對不上 → 照程式碼慣例做，但逐項回報衝突，不默默改單邊
   ▼
拍板重大變更前（刪檔 / 架構 / 部署）
   │  實證 vs 推論分欄 + 反證條件 + 獨立雙軸審查（至少 Ran real code）
   ▼
收斂沉澱
   │  踩過一次的坑 → 腳本 / 回歸測試 / 硬守關
   └─ 取捨與淘汰方案 → docs/DECISIONS.md（供下次直接讀，不靠 AI 猜）
```

## 檢查清單

- [ ] 關鍵規則放在 Git 版控與可執行的檢查裡，沒有只存在某個工具的私有自動記憶。
- [ ] 決策紀錄明確寫了「取捨與被否決方案」，且能回答「當初為何這樣改」，不與程式碼現況混為一談。
- [ ] 遇到文件與實作不一致時，回覆中有逐項列出差異交給人裁決，沒有擅自改掉單邊掩蓋。
- [ ] 重大建議有把「實跑／實查結果」跟「推論／`〔未知〕`」分開寫，沒有只靠篤定語氣下結論。
- [ ] 關鍵變更附有反證條件與能真的轉紅失敗的驗證（至少第 4 階 `Ran real code`）。
- [ ] 審查者與寫入者脈絡分離，分別對 **Standards** 與 **Spec** 獨立判定，不混成一個模糊總分。

## 參考來源

- **Takuya Matsuyama（`craftzdog`）** — *Why I don't rely on agent memory*（2026-12-29）：[YouTube](https://youtu.be/aDPGBERwoHc) · [Blog](https://www.devas.life/why-i-dont-rely-on-agent-memory/)（影片字幕中段 `4:40–6:56` 回讀截斷，文內細節皆已核對至部落格原文與已讀章節）。
- **Lauren Tan（`@poteto`）** — 高把握度自我施壓提問（2026-12-31）：[X 貼文](https://x.com/poteto/status/2138460115108057535)。
- **Linus Torvalds × Dirk Hohndel** — *Open Source Summit India* Keynote（The Linux Foundation，2026-07-01，`11:20–12:37`）：[YouTube](https://www.youtube.com/watch?v=YKkEe-PxW10&t=680s) · [ZDNet 報導](https://www.zdnet.com/article/open-source-summit-linus-torvalds/)。
- **站內對照**：[工程失效模式與 LLM 退化（Failure Modes）](failure-modes.md) · [確定性與可重現性](determinism.md) · [最小可觀測性](observability.md)。
- **`pure` 實作對應**：[`AGENTS.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/rules/AGENTS.md) · [`docs/DECISIONS.md`](https://github.com/ssyuand/pure/blob/main/docs/DECISIONS.md) · [`skills/review.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/skills/review.md) · [`ENFORCEMENT.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/ENFORCEMENT.md)。
