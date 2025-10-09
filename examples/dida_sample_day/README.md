# Dida 範例資料：2024-01-01

此資料夾提供一個最小範例，展示如何設定並匯出日結算報表。內容包含：

- `dida.toml`：設定檔（工作時段 09:00–12:00，時區 Asia/Taipei）。
- `reports/md/2024-01-01.md`：匯出的 Markdown 日報。
- `reports/csv/2024-01-01.csv`：同一日的 CSV 報表。

快速使用方式：

```bash
cp -r examples/dida_sample_day ~/.dida-sample
export DIDA_data_directory=$HOME/.dida-sample
python -m dida.cli.main close-day --date 2024-01-01 --export md,csv
```

執行上述指令後，報表將輸出到 `~/.dida-sample/reports/`，可比對範例資料確認呈現內容。
