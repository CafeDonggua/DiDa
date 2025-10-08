# Implementation Plan: Dida 固定時間槽工作紀錄與日結算

**Branch**: `001-pasted-content-4357` | **Date**: 2025-10-08 | **Spec**: specs/001-pasted-content-4357/spec.md  
**Input**: Feature specification from `/specs/001-pasted-content-4357/spec.md`

## Summary

此計畫將交付一套以固定時間槽推動工作記錄與日結算的本機 CLI/TUI 工具，確保提醒、逾時鎖定、補登、視覺化與匯出皆可離線運作。落地策略採用 Python 3.11 生態：以 Typer 建立指令介面、Textual 呈現 TUI，以 SQLModel + SQLite 持久化槽與提交資料，搭配 APScheduler 常駐提醒與跨平台通知封裝，支援日結算報告輸出 Markdown/CSV。

## Technical Context

**Language/Version**: Python 3.11  
**Primary Dependencies**: Typer、Textual、SQLModel、APScheduler、Rich、pytz/zoneinfo  
**Storage**: 本機 SQLite + Alembic 遷移  
**Testing**: pytest、textual 快照測試、factory-boy (資料工廠)  
**Target Platform**: Windows PowerShell、WSL/Linux 終端  
**Project Type**: 單一 CLI/TUI 專案  
**Performance Goals**: CLI 執行至資料落盤 <200ms；匯出百筆日結算 <5s  
**Constraints**: 全介面繁體中文、UTC 儲存/在地顯示、離線優先  
**Scale/Scope**: 單使用者本機資料（數千筆 slot/commit）

## Constitution Check

目前專案憲章未定義具體條款，視為無須額外稽核，直接進入規劃階段。

## Project Structure

### Documentation (this feature)

```
specs/001-pasted-content-4357/
├── plan.md
├── research.md           # Phase 0（待撰寫）
├── data-model.md         # Phase 1（待撰寫）
├── quickstart.md         # Phase 1（待撰寫）
└── contracts/            # Phase 1（待撰寫）
```

### Source Code（目標結構）

```
dida/
├── __init__.py
├── cli/
│   ├── __init__.py
│   ├── main.py           # Typer 入口
│   ├── commands/
│   │   ├── init.py
│   │   ├── config.py
│   │   ├── commit.py
│   │   ├── retro_fill.py
│   │   ├── slots.py
│   │   ├── timeline.py
│   │   ├── tree.py
│   │   ├── close_day.py
│   │   ├── export.py
│   │   ├── daemon.py
│   │   └── schedule.py
│   └── utils.py
├── config/
│   ├── __init__.py
│   ├── loader.py
│   └── defaults.py
├── models/
│   ├── __init__.py
│   ├── base.py           # SQLModel Base 與共用欄位
│   ├── slot.py
│   ├── commit.py
│   ├── project.py
│   ├── tag.py
│   └── relations.py
├── storage/
│   ├── __init__.py
│   ├── engine.py         # SQLite 連線、Session 工廠
│   ├── repositories.py
│   └── migrations/       # Alembic 版本
├── scheduler/
│   ├── __init__.py
│   ├── slot_engine.py    # 槽生成與狀態更新
│   ├── daemon.py         # APScheduler 常駐
│   └── policies.py       # 寬限、補登規則
├── notify/
│   ├── __init__.py
│   ├── base.py
│   ├── windows.py
│   ├── macos.py
│   └── linux.py
├── reporting/
│   ├── __init__.py
│   ├── aggregator.py
│   ├── markdown.py
│   └── csv.py
├── tui/
│   ├── __init__.py
│   ├── timeline_view.py
│   ├── tree_view.py
│   └── widgets.py
└── utils/
    ├── __init__.py
    ├── time.py
    ├── i18n.py
    └── logging.py

tests/
├── unit/
│   ├── test_config.py
│   ├── test_rules.py
│   ├── test_slot_engine.py
│   ├── test_repositories.py
│   └── test_reporting.py
├── integration/
│   ├── test_commit_flow.py
│   ├── test_close_day.py
│   └── test_notifications.py
└── e2e/
    ├── test_full_day_flow.py
    └── test_tui_snapshots.py
```

**Structure Decision**: 單一 Python 專案，依職責拆分模組以便測試與封裝；tests 依單元/整合/端到端分類，對應規格中的測試要求。

## Milestones & Deliverables

- **M1 專案骨架與資料層（週 1）**：建立 Typer 入口、設定檔載入、SQLite schema 與 Alembic 遷移流程，完成初始化命令與基本儲存測試。
- **M2 時間槽引擎與提醒（週 2）**：實作 slot 生成、寬限判定、補登限制，整合 APScheduler daemon 與通知介面。
- **M3 CLI 功能與報表（週 3）**：完成 commit、retro-fill、timeline、tree、close-day、export 指令及 Markdown/CSV 輸出。
- **M4 TUI 介面（週 4）**：使用 Textual 實作數線與樹狀視圖，支援鍵盤導覽、顏色與篩選。
- **M5 排程與封裝（週 5）**：提供 Windows/macOS/Linux 排程腳本、PyInstaller 打包流程與 smoke 測試。
- **M6 測試與文件（週 6）**：補齊自動化測試、README/使用手冊/mermaid 圖、樣例資料與驗證腳本。

## Implementation Strategy

- **設定與資料層**：以 `config.loader` 統一處理 TOML + env 覆蓋，`storage.engine` 建立 SQLModel Session，Alembic 初始遷移涵蓋 Slot/Commit/Project/Tag/關聯表與報表產物索引。
- **時間槽規則**：`scheduler.slot_engine` 根據配置即時計算當日槽，維持 UTC 儲存、顯示時轉換，寬限與補登規則封裝於 `scheduler.policies`，開機時重算未結束槽。
- **提醒與常駐**：`scheduler.daemon` 啟動 APScheduler job（槽結束、close-day），透過 `notify` 模組封裝不同 OS 提醒，若平台不支援則退回 CLI 提示。
- **CLI 命令**：每個 Typer 子命令對應專責模組，透過 `storage.repositories` 操作資料，確保錯誤訊息與提示皆為繁體中文。
- **報表與匯出**：`reporting.aggregator` 匯總資料，分別交給 `markdown` 與 `csv` 產生器，確保 `export` 與 `close-day` 共用邏輯。
- **TUI**：`tui.timeline_view` 與 `tui.tree_view` 使用 Textual 建構互動界面，提供顏色 fallback 與 --plain 選項。
- **排程整合**：`adapters/os_scheduler.py` 生成對應平台腳本/設定，測試使用 mock 確認輸出內容。
- **測試策略**：unit 測試涵蓋規則與儲存層；integration 模擬 CLI 操作與日結算；e2e 以 pytest + subprocess 或 textual 測試模擬完整工作日。

## Testing & Validation Plan

- **單元測試**：覆蓋設定解析、slot 計算、寬限/補登判定、報表聚合、通知選擇。
- **整合測試**：以臨時 SQLite 檔案跑 commit→retro-fill→close-day 流程，驗證狀態轉換與匯出檔案正確。
- **端到端測試**：腳本模擬 09:00–17:00 行程，確認提醒、逾時鎖定、補登限制與最終報告。
- **跨平台檢查**：在 Windows PowerShell 與 WSL 執行 smoke 測試（PyInstaller 版本與原始 CLI）。
- **TUI 快照**：使用 Textual testing API 產生 timeline/tree 的快照與鍵盤互動測試。
- **文件驗證**：Mermaid 圖及 CLI 手冊與實作同步，匯出範例與樣例資料附在 README。

## Risk Register

- **跨平台通知差異**：若無法呼叫原生通知，退回終端高亮訊息並記錄於日誌；持續追蹤第三方套件相容性。
- **睡眠/喚醒導致槽錯位**：daemon 啟動時重新對齊目前時間與槽狀態，必要時執行補償任務。
- **TUI 兼容性**：鎖定 Textual LTS 版本，提供 `--plain` 模式；在 CI 執行快照測試確保改動可控。
- **排程腳本複雜度**：採產生腳本檔案 + 詳細指示，並提供 `schedule status` 檢查與記錄日誌。

## Definition of Done

- Windows PowerShell 與 WSL 上可完成 `dida init → dida commit → dida timeline/tree → dida close-day → dida export` 全流程。
- 逾時鎖定、同日一次補登、報表匯出與 TUI 顯示符合規格驗收條件。
- 自動化測試覆蓋率 ≥80%，關鍵流程皆具整合或端到端測試。
- README/SPEC 含 mermaid 流程、狀態、循序圖，CLI 手冊與樣例資料齊備。
- PyInstaller 套件與排程指令經 smoke 測試，日誌與錯誤碼為繁體中文且無亂碼。
