# Dida 系統流程與狀態圖

以下使用 Mermaid 語法描述核心流程，可於 `README.md` 與 `spec.md` 引用。

## 每日流程概觀

```mermaid
flowchart TD
    A[啟動 daemon] --> B[產生今日時間槽]
    B --> C{槽結束?}
    C -- 否 --> B
    C -- 是 --> D[提醒使用者]
    D --> E{寬限內提交?}
    E -- 是 --> F[slot -> committed]
    E -- 否 --> G[slot -> missed]
    F --> H[日結算]
    G --> H
    H --> I[匯出報表 / 發送摘要]
```

## 時間槽狀態轉換

```mermaid
stateDiagram-v2
    [*] --> empty
    empty --> committed : dida commit
    empty --> missed : 寬限逾時
    missed --> committed : dida retro-fill (一次)
    empty --> empty : dida slots mark --status empty
```

## `close-day` 指令序列圖

```mermaid
sequenceDiagram
    participant CLI
    participant Repo as ReportAggregator
    participant SlotRepo
    participant CommitRepo
    participant FileSys

    CLI->>Repo: build_daily_report(date)
    Repo->>SlotRepo: list_for_day
    Repo->>CommitRepo: get_many / list_projects / list_tags
    Repo-->>CLI: DailyReport
    CLI->>FileSys: write Markdown/CSV (build_export_path)
    CLI-->>User: 結算統計與匯出路徑
```

> 匯出檔案儲存於 `tmp/dida/reports/md/` 與 `tmp/dida/reports/csv/`，若檔案已存在將產生 `_v2` 等版本檔。
