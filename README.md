# Dida

Dida 是一套以固定時間槽為核心的本機工作紀錄工具，提供 CLI 與 Textual TUI 介面，協助你準時提交、補登並產生日結報表。目前版本已完成 US1～US3 與 Phase 6 的收尾工作，可在 Windows、macOS 與 Linux 下運作。

## 核心功能
- **時間槽管理**：依設定自動產生槽，支援 `dida commit`、逾時判定與 `dida retro-fill` 補登（一次限制）。
- **視覺化檢視**：`dida timeline`、`dida tree` 提供純文字與 TUI 介面，顯示顏色狀態、補登標記、專案/標籤統計。
- **日結與匯出**：`dida close-day`、`dida export` 產生 Markdown/CSV 報表，重複匯出時會建立 `_v2` 等版本檔。
- **自動提醒**：守護程式每分鐘檢查逾時槽，啟動時即同步 backlog。可搭配 `dida schedule generate` 產生 Windows/macOS/Linux 的排程指令。
- **文件與範例**：提供 Quickstart、CLI 手冊、Mermaid 圖示，以及 `examples/dida_sample_day/` 範例資料。

## 安裝與環境
- 建議使用 Python 3.11，並以虛擬環境隔離依賴。
- 於專案目錄執行：

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell 請改用 .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

- 入口腳本位於 `bin/dida`，亦可透過 `python -m dida.cli.main` 直接啟動。

## Quickstart（最短路徑）
1. `python -m dida.cli.main slots list`：初始化資料庫並產生今日時間槽。
2. `dida commit` + `dida retro-fill`：提交與補登，演練逾時情境。
3. `dida timeline --tui` / `dida tree --tui`：檢視可視化介面與補登標記。
4. `dida close-day --date $(date +%Y-%m-%d) --export md,csv`：產生日結報表至 `tmp/dida/reports/md|csv/`。
5. （可選）`dida schedule generate --platform auto --interval 5`：依指示建立 OS 排程，定期啟動 daemon。
6. 參考 `docs/quickstart.md`、`docs/cli-manual.md` 取得完整流程與指令說明；若需要示範資料，可直接使用 `examples/dida_sample_day/` 中的範例報表。

## 常用指令速覽
- `dida daemon start|stop|status`：啟動、停止或查詢守護程式，預設前景常駐；搭配 `--no-block` 可立即返回。
- `dida schedule generate --platform auto --interval 5`：產生 Windows/macOS/Linux 的排程設定範例。
- `dida slots list [--date YYYY-MM-DD] [--status empty|missed|committed]`：檢視指定日期的時間槽；`slots mark --slot <ID> --status missed` 可手動標記。
- `dida commit --slot <ID> --title <標題> [--duration 分鐘] [--project ...] [--tags ...]`：對時間槽提交紀錄，預設使用槽長度為時長。
- `dida retro-fill --slot <ID> --title <標題> --duration 分鐘`：針對逾時槽進行一次補登，系統會自動標記為補登並記錄相關專案/標籤。
- `dida timeline [--today/--date] [--tui]`、`dida tree [--since YYYY-MM-DD] [--project 名稱]`：以純文字或 Textual TUI 檢視時間軸與專案樹狀圖。
- `dida close-day [--date YYYY-MM-DD] [--export md,csv]`：手動結算指定日期並顯示統計，可選擇立即輸出報表（自動版本化）。
- `dida export --start YYYY-MM-DD [--end YYYY-MM-DD] --format md,csv [--output 路徑]`：批次匯出多日報表。

## 可視化與提醒行為
- 守護程式啟動後每分鐘檢查逾時槽，抵達「槽結束 + 寬限」即標記為 `missed` 並寫入日誌；當日所有槽完成時會自動匯出報表，若仍有 `empty` 或 `missed` 槽則會附上待補清單提醒。隔日啟動 CLI 時，也會集中提示仍待補的時間槽（例如「尚有 3 個時間槽待補登」）。
- `dida timeline --tui` 提供彩色狀態與細節面板，可用方向鍵切換槽查看補登、專案、標籤與備註；純文字模式則列出每個時間槽的狀態與補登註記。
- `dida tree --tui` 會呈現「專案 → 日期 → 提交」層級，若使用 `--since`、`--project` 篩選則僅顯示符合條件的節點；純文字模式同樣顯示統計與標籤資訊。

## 設定與資料位置
- 預設設定檔與資料會放在專案根目錄的 `tmp/dida/`（例如 `tmp/dida/dida.toml`），未存在時會使用內建預設值（09:00–17:00、30 分鐘槽、寬限 5 分）。
- 可在設定檔中調整：
  - `work_hours_start` / `work_hours_end`：工作時段（24 小時制）。
  - `slot_minutes`：單一槽長度。
  - `grace_minutes`：逾時寬限分鐘數。
  - `timezone`：時區（IANA 名稱，例如 `Asia/Taipei`）。
  - `data_directory`、`database_path`、`log_path`：資料庫與日誌儲存位置。
- 所有提交與槽資料儲存在 SQLite (`tmp/dida/dida.sqlite`)，日誌輸出至 `tmp/dida/dida.log`，匯出報表預設寫入 `tmp/dida/reports/md/`、`tmp/dida/reports/csv/`。若同日重複匯出會自動建立 `_v2` 等版本檔。
- 環境變數可用 `DIDA_<KEY>` 覆寫設定（例如 `DIDA_timezone=America/Los_Angeles`）。

## 日誌與報表
- 守護程式、逾時檢查、提交與補登行為皆會寫入日誌，便於追蹤自動化事件。
- 自動日結會在所有槽完成後匯出 Markdown 與 CSV 報表；若仍有 empty 槽，守護程式會先發送提醒並等待補填。
- 若需重新匯出，可執行 `dida close-day --export ...` 或 `dida export ...`。
- 守護程式即使超出設定工作時段仍會保持 `running`，持續監控前一天未完成的槽並於下一個工作日重新生成所需時間槽。

## 疑難排解
- CLI 執行若無輸出，可先檢查 `tmp/dida/dida.log` 是否有錯誤訊息。
- 若遇到時區或 DST 錯誤，請確認 `timezone` 設定正確，並重新執行 `dida slots list` 生成當日槽。
- 測試環境可透過 `pytest -q` 快速驗證所有單元與整合測試。

更多細節請參考：

- `specs/001-pasted-content-4357/spec.md`、`plan.md`：完整規格與開發計畫
- `docs/cli-manual.md`：CLI 指令、錯誤碼與排程指南
- `docs/quickstart.md`、`docs/diagrams.md`：一步完成流程與 Mermaid 圖示
- `examples/dida_sample_day/`：範例設定與匯出報表，可直接複製測試
