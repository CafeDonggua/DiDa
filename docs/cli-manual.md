# Dida CLI 指南

本文概述目前版本的 Dida（完成 US1～US3）提供的指令、常用選項與錯誤代碼。若未特別說明，執行指令時會依照 `tmp/dida/dida.toml` 內的設定（時區、工作時段、資料庫路徑等）運作。所有指令皆支援 `--config` 指定額外設定檔。

---

## 安裝與環境初始化

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m dida.cli.main --help
```

首次執行任一指令時，系統會自動建立 `tmp/dida/` 目錄並初始化 SQLite 資料庫與日誌檔。預設路徑：

| 類型 | 路徑 |
| --- | --- |
| 設定檔 | `tmp/dida/dida.toml` |
| 資料庫 | `tmp/dida/dida.sqlite` |
| 日誌檔 | `tmp/dida/dida.log` |
| 報表輸出 | `tmp/dida/reports/md/`、`tmp/dida/reports/csv/`（重複匯出時會建立 `_v2` 版本檔） |

可透過環境變數 `DIDA_<KEY>` 覆寫設定，例如 `DIDA_timezone=America/Los_Angeles`。

---

## 指令總覽

| 指令 | 說明 |
| --- | --- |
| `dida slots` | 檢視或標記時間槽狀態。 |
| `dida commit` | 對指定槽提交紀錄。 |
| `dida retro-fill` | 補登逾時槽（同日一次）。 |
| `dida timeline` | 檢視時間軸（純文字 / TUI）。 |
| `dida tree` | 檢視專案 → 日期 → 提交的樹狀圖。 |
| `dida close-day` | 結算指定日期，顯示統計並可匯出報表。 |
| `dida export` | 批次匯出日期區間的報表。 |
| `dida daemon` | 啟動 / 停止 / 查詢守護程式（`--block/--no-block`）。 |
| `dida schedule` | 產生作業系統排程設定範例。 |

所有指令支援 `--help` 查看詳細選項。

---

## 主要指令詳解

### 1. 時間槽與提交

```bash
python -m dida.cli.main slots list [--today] [--date YYYY-MM-DD] [--status empty|missed|committed]
python -m dida.cli.main slots mark --slot 12 --status missed
python -m dida.cli.main commit --slot 12 --title "撰寫規格" --notes "完成初稿" --project 研究 --tags doc
python -m dida.cli.main retro-fill --slot 15 --title "補登需求整理" --duration 25 --project 研究 --tags retro
```

注意事項：

- `commit` 會自動使用槽長度作為時長，可改用 `--duration` 調整（不可超過槽長）。  
- `retro-fill` 只能用於 `missed` 狀態且僅能補登一次；成功後槽會標記 `filled_late=True`。  
- `slots mark --status empty` 可宣告休息，之後不可再提交該槽。

### 2. 視覺化

```bash
python -m dida.cli.main timeline --today --tui
python -m dida.cli.main tree --since 2024-01-01 --project 研究 --tui
```

- `timeline --tui`: 方向鍵切換槽，右側顯示專案 / 標籤 / 補登與備註；顏色代表 `committed/missed/empty`。  
- `tree --tui`: 呈現專案 → 日期 → 提交層級。純文字模式則列出統計與標籤資訊。

### 3. 日結與匯出

```bash
python -m dida.cli.main close-day --date 2024-01-02 --export md,csv
python -m dida.cli.main export --start 2024-01-01 --end 2024-01-05 --format md,csv --output ./reports
```

- `close-day` 會顯示總槽數、逾時 / 補登統計、專案 / 標籤統計與紀要。  
- 加上 `--export md,csv` 時會在預設目錄建立 `報表/md/2024-01-02.md`、`報表/csv/2024-01-02.csv` 等輸出。如果檔案已存在會建立 `_v2` 等版本檔。  
- `export` 支援指定輸出目錄（若未指定則使用 `tmp/dida/reports/`）並在日期區間內匯出多個報告。

### 4. 守護程式（背景日結與提醒）

```bash
python -m dida.cli.main daemon start
python -m dida.cli.main daemon stop
python -m dida.cli.main daemon status
python -m dida.cli.main schedule generate --platform auto --interval 5
```

- 守護程式每分鐘檢查逾時槽，在 `槽結束 + 寬限` 時標記 `missed` 並寫入日誌、發送提醒。  
- `daemon start` 預設在前景常駐（Ctrl+C 停止）；若搭配 `--no-block` 可立即返回，建議透過 `dida schedule generate` 產生 OS 排程腳本後交給系統定期執行。  
- 啟動時會立即執行日結檢查：若當日或前一日仍有未補槽，會分別發送待補清單或隔日摘要（例如「尚有 3 個時間槽待補登」）。  
- `dida.log` 記錄所有提醒、補登與日結匯出的事件，方便追蹤。

---

## 錯誤代碼與常見訊息

| 情境 | 錯誤訊息 | 退出碼 |
| --- | --- | --- |
| 找不到設定檔 / 解析失敗 | `設定載入失敗：...` | 1 |
| `commit` 對已提交或逾時槽操作 | `該時間槽已完成提交` / `該時間槽已逾時，不可提交` | 1 |
| `retro-fill` 非逾時槽或已補登 | `僅能補登逾時槽` / `該時間槽已補登...` | 1 |
| `close-day` 找不到資料 | `找不到指定日期的資料，請確認日期或先產生時間槽。` | 1 |
| `export` 輸入無效格式 | `Unknown export format` 等 | 1 |

其他情形會於日誌檔中輸出 stack trace，可參考 `tmp/dida/dida.log`。

---

## 相關文件

- `README.md`：整體功能與安裝說明。  
- `docs/cli-manual.md`（本文）：指令與錯誤碼快速參考。  
- 後續將在 `docs/quickstart.md`、`docs/diagrams.md` 等文件補充完整流程示意。

如需重置環境，可刪除 `tmp/dida/` 後再次執行任一指令，系統會自動重新建立資料表與設定檔。
