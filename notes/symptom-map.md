# 症狀對照表（Symptom Map）

[← 回到首頁](../README.md) · [工程筆記總覽](README.md)

每次真實事故都收斂成一條可重用規則：**症狀 → 一條指令查證 → 處置／升級 → 硬檢查守關**。

以下為去識別化範例（完整通用範本見 [`SYMPTOM-MAP.md`](https://github.com/ssyuand/pure/blob/main/coo/gemini/plugins/syuan-core/docs/SYMPTOM-MAP.md)，回歸驗證見 [`ops-eval.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/ops-eval.py)）：

| 症狀 | 一條指令查證 | 處置／升級 | 硬檢查守關 |
|---|---|---|---|
| 上游 SSH `:22` 靜默逾時（非 SSH 連接埠仍通） | 檢查隧道服務重啟計數與 `ControlMaster` socket 是否存在，並探測非 SSH 連接埠而非猛撞 `:22` | 先停止自動重連服務（避免重啟退避重置冷卻），零探測等待冷卻結束後單次啟動並複用既有 socket；先區分 `fail2ban`（`ESTABLISHED` 連線會被防火牆放行）與上游突發封鎖 | 放寬 `RestartSec` + `ConnectTimeout` 與連線複用 |
| SSH 硬化後防鎖死與回滾驗證 | 透過既有 socket 檢查 `sshd -T`、`ufw` 規則與 `fail2ban-client status sshd`（避免多餘 `:22` 握手） | 僅允許金鑰登入、明確放行服務連接埠與 `fail2ban` 保護；驗證完成前保留定時 console 回滾腳本，確認可用後再解除 | 預備 console 回滾腳本 + 雙端驗收後才撤除計時器 |
| 守護行程「假綠燈」（心跳正常但訊息堆積未讀） | 查詢 `/health` 中真實監聽進程存活與游標延遲，不單信 WebSocket 心跳 | 改由帶外（out-of-band）告警並切換狀態燈號；避免在 Agent 忙碌回合盲目注入終端指令 | 5s 監聽存活巡檢 + 回歸評測套件自動覆蓋（正反例） |
