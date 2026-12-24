# 原子快照（Atomic Snapshot）

> 存檔永遠先寫旁邊的新暫存檔，落盤完成後再一瞬間替換舊檔；斷電、被 `kill -9` 或磁碟滿了，讀取端只會看到完整舊檔或完整新檔，不會讀到半截垃圾。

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

> 平台提醒：以上寫法針對 POSIX（Linux／macOS）；目錄 `fsync` 在 Windows 不可用，且少數網路檔案系統（如部分 NFS 設定）對 `fsync`／`rename` 的強保證不同，需視實際掛載選項驗證。另外，若同時有多個寫入者，原子替換只能防「讀到半截」，仍需搭配鎖（如 `flock`）避免舊版覆蓋新版（lost update）。

## 崩潰安全檢查清單

- [ ] 沒有直接對目標檔做 `open(target, "w")`。
- [ ] 暫存檔與目標檔位於同一個目錄。
- [ ] 寫入後有 `flush` 與 `fsync`，且在 `replace` 前完成 `chmod`。
- [ ] 失敗路徑會刪除暫存檔。
- [ ] 多寫入者場景外層已加鎖或改用版本檢查。
- [ ] 已做負向測試：寫入過程中注入錯誤，原目標檔內容保持完好且不殘留 `.tmp`。
