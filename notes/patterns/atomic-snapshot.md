# 原子快照（Atomic Snapshot）

> 存檔永遠先寫旁邊的新暫存檔，落盤完成後再一瞬間替換舊檔；斷電、被 `kill -9` 或磁碟滿了，讀取端只會看到完整舊檔或完整新檔，不會讀到半截垃圾。

> **我的原則：** 不賭「平常寫檔都沒事」；**把寫入失敗、斷電與符號連結攻擊當成常態**，讓替換流程本身在結構上守住原子性與權限邊界。

適用情境：本機狀態檔、快取、設定檔、部署 manifest、排程 checkpoint，任何直接覆寫檔案就可能損毀的場景。

## 實際能解決什麼問題

- **斷電或 OOM Kill 毀掉設定檔／狀態 JSON**：直接 `open(target, "w")` 覆寫到一半機器重開，檔案變成 0 bytes 或半截壞 JSON，重啟後整個服務起不來。
- **讀取端讀到寫一半的內容**：背景排程正在更新快取或狀態檔，監控或前端同時讀取，拿到不完整的內容而噴解析錯誤或誤判服務異常。
- **權限短暫外洩**：新建敏感檔案先用預設權限寫入再 `chmod` 收緊，中間存在可被其他行程讀取的視窗。

## 標準步驟

1. **暫存檔必須跟目標檔在同一個目錄**（確保同一 filesystem；跨分割區 `rename` 會退化或直接失敗 `EXDEV`）。
2. **使用唯一暫存檔名**（例如含 PID／亂數），避免兩個寫入者互踩同一份 `.tmp`。
3. **寫入後 `flush()` + `os.fsync(fd)`**，確定資料真的落到磁碟而非停在緩衝區。
4. **設定好權限（`chmod`）**，在替換前套用正確權限（避免先公開再收緊的視窗）。
5. **用 `os.replace(tmp, target)`（POSIX `rename(2)`）原子替換**。
6. **必要時 `fsync` 父目錄**：若要求斷電後新檔名本身也必須保留，替換完成後對父目錄開唯讀 fd 再 `fsync`。
7. **例外時清掉暫存檔**，不要在目錄留滿 `.tmp` 垃圾。

## 最小範例

```python
import os
import tempfile
from pathlib import Path

def atomic_write(target: Path, data: bytes, mode: int = 0o600) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, target)
        dir_fd = os.open(target.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
```

> 平台提醒：以上寫法針對 POSIX（Linux／macOS）；目錄 `fsync` 在 Windows 不可用，且不同檔案系統對資料與中繼資料的持久化順序保證不同，需視實際掛載選項驗證。另外，若同時有多個寫入者，原子替換只能防「讀到半截」，仍需搭配鎖（如 `flock`）避免舊版覆蓋新版（lost update）。

## 為什麼不能賭「在我的機器上沒壞過」

這不只是防 `kill -9` 的小技巧，而是儲存層本身的硬限制：

- **檔案系統的持久化保證並不一致**：Pillai 等人在 USENIX OSDI 2014 發表 [*All File Systems Are Not Created Equal*](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai)，用 **ALICE** 框架分析 11 套常見系統在 `ext3`、`ext4`、`xfs`、`btrfs` 上的崩潰行為，抓出 **60 個崩潰一致性缺陷**。關鍵結論很直接：依賴某個檔案系統「順便幫你保持順序」的寫法，換個預設掛載或檔案系統就會壞。
- **POSIX `rename(2)` 只保證同目錄／同檔案系統下的目錄項原子替換**（見 [Linux `rename(2)` 手冊](https://man7.org/linux/man-pages/man2/rename.2.html)），**不保證**未先 `fsync` 的檔案內容已落盤，也不保證跨掛載點可用（`EXDEV`）。
- **單機檔案原子提交本來就難**：Dan Luu 的 [*Files are hard*](https://danluu.com/file-consistency/) 與 SQLite 官方 [*Atomic Commit in SQLite*](https://www.sqlite.org/atomiccommit.html) 都記錄了真實環境下 `write`／`rename`／`fsync` 與硬體快取的微妙陷阱——所以我選擇把這段收斂成共用原語，不讓每個腳本各寫一套半調子 `open(..., "w")`。

## 在 `pure` 裡的實際落地

- [`coo/rust/pure-common/src/fs.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-common/src/fs.rs)：`write_atomic_0600_owned` 在 Unix 的 `owner = Some((uid, gid))` 路徑會經由 `open_dir_nofollow_chain` 逐層拒絕符號連結目錄，搭配 `verify_leaf_nofollow_owned`、`openat(..., O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)` 建檔、寫入後 `file.sync_all()`、`renameat` 替換，再對該 pinned 目錄 fd 執行 `parent_dir.sync_all()`；`owner = None`／非 Unix 退回路徑則改走 `create_unique_temp_0600`、`file.sync_all()`、`fs::rename` 與 `sync_parent_dir(&real)`。
- [`coo/scripts/atomic-install.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/atomic-install.py)：安裝二進位與設定時拒絕 symlink 目標（`lstat`＋`O_NOFOLLOW`）、在 `os.replace` 前先 `os.fchmod` 收緊權限、對檔案與父目錄各做一次 `os.fsync`，並保留同目錄備份——健康檢查失敗就自動原子回滾。

## 崩潰安全檢查清單

- [ ] 沒有直接對目標檔做 `open(target, "w")`。
- [ ] 暫存檔與目標檔位於同一個目錄，且拒絕對符號連結目標直接替換／跟隨（`O_NOFOLLOW`）。
- [ ] 寫入後有 `flush` 與 `fsync`，並在 `replace` 前完成權限設定（優先 `fchmod` fd 而非路徑）。
- [ ] 替換完成後有 `fsync` 父目錄（POSIX），失敗路徑會清理暫存檔。
- [ ] 多寫入者場景外層已加鎖或改用版本檢查。
- [ ] 已做負向測試：寫入過程中注入錯誤，原目標檔內容保持完好且不殘留 `.tmp`。

## 參考來源

- Thanumalayan Sankaranarayana Pillai 等人（USENIX OSDI 2014）— [*All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications*](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai)
- Dan Luu — [*Files are hard*](https://danluu.com/file-consistency/)
- SQLite 官方文件 — [*Atomic Commit in SQLite*](https://www.sqlite.org/atomiccommit.html)
- Linux man-pages — [`rename(2)`](https://man7.org/linux/man-pages/man2/rename.2.html)
- **`pure` 實作對應**：[`pure-common/src/fs.rs`](https://github.com/ssyuand/pure/blob/main/coo/rust/pure-common/src/fs.rs) · [`atomic-install.py`](https://github.com/ssyuand/pure/blob/main/coo/scripts/atomic-install.py)
