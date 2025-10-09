# Dida Quickstart

以下流程示範如何在乾淨環境中完成「建立槽 → 提交 → 補登 → 視覺化 → 日結 → 匯出」：

1. **初始化專案**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python -m dida.cli.main slots list
   ```
   - 第一次執行會在 `tmp/dida/` 建立設定、資料庫與日誌。

2. **提交與補登**
   ```bash
   python -m dida.cli.main commit --slot 1 --title "撰寫規格" --project 研究 --tags doc
   python -m dida.cli.main slots mark --slot 2 --status missed
   python -m dida.cli.main retro-fill --slot 2 --title "補登需求" --duration 20 --project 研究 --tags retro
   ```

3. **可視化**
   ```bash
   python -m dida.cli.main timeline --today
   python -m dida.cli.main timeline --today --tui  # Textual 介面
   python -m dida.cli.main tree --since $(date +%Y-%m-%d) --tui
   ```

4. **日結與匯出**
   ```bash
   python -m dida.cli.main close-day --date $(date +%Y-%m-%d) --export md,csv
   python -m dida.cli.main export --start $(date +%Y-%m-%d) --format md,csv
   ```
   - 生成的報表位於 `tmp/dida/reports/md/`、`tmp/dida/reports/csv/`，若檔案存在會建立 `_v2` 版本。

5. **守護程式（可選）**
   ```bash
   python -m dida.cli.main daemon start
   # 另開視窗使用 CLI；完成後按 Ctrl+C 停止
   # 若僅需立即啟動後返回，可使用 --no-block
   ```
   - 守護程式啟動後每分鐘檢查逾時槽，並在啟動當下即檢查是否需日結。

更多細節與錯誤排除請參考 `docs/cli-manual.md`。
