# Tasks: Dida 固定時間槽工作紀錄與日結算

**Input**: Design documents from `/specs/001-pasted-content-4357/`  
**Prerequisites**: plan.md, spec.md  
**Tests**: 規格要求涵蓋單元、整合與端到端測試，因此各使用者故事均包含測試任務。  
**Organization**: 依使用者故事分組，確保每段功能可獨立實作與驗證。

## Format: `[ID] [P?] [Story] Description`

- **[P]**：可與其他任務平行進行（不同檔案、無直接依賴）  
- **[Story]**：對應之使用者故事（US1, US2, US3）  
- 描述需提供具體檔案路徑

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 建立專案骨架、依賴與測試框架

- [ ] T001 建立 `pyproject.toml`，加入 Typer、SQLModel、Textual、APScheduler、Rich、pytest 等依賴
- [ ] T002 建立封裝結構 `dida/` 與子資料夾（cli/, config/, models/, storage/, scheduler/, notify/, reporting/, tui/, utils/）並加上 `__init__.py`
- [ ] T003 建立 Typer 入口 `dida/cli/main.py` 與 CLI 啟動腳本 `bin/dida`，載入主指令應用
- [ ] T004 設定 pytest 環境（`tests/conftest.py`）與共用測試 fixture，包含臨時 SQLite 路徑與時區設定

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 所有使用者故事共用的核心基礎，必須先完成

- [ ] T005 實作預設設定 `dida/config/defaults.py`（預設時段、槽長、寬限、Asia/Taipei、資料路徑）
- [ ] T006 實作設定載入器 `dida/config/loader.py`（TOML + 環境變數覆寫 + 驗證）
- [ ] T007 建立時區與時間工具 `dida/utils/time.py`（UTC ↔ 本地轉換、工作時段計算）
- [ ] T008 建立日誌工具 `dida/utils/logging.py`（RotatingFileHandler、繁體中文訊息格式）
- [ ] T009 建立 SQLModel Base 與共用欄位 `dida/models/base.py`
- [ ] T010 建立資料庫引擎與 Session 工廠 `dida/storage/engine.py`，支援路徑建立與連線快取
- [ ] T011 初始化 Alembic（`dida/storage/migrations/env.py` 與 `dida/storage/migrations/script.py.mako`），串接 SQLModel metadata
- [ ] T012 建立儲存層共用函式 `dida/storage/repositories.py` 骨架（CRUD helper、交易控制）

**Checkpoint**: 基礎設施完成，可開始實作使用者故事功能。

---

## Phase 3: User Story 1 - 準時提醒與提交日誌 (Priority: P1) 🎯 MVP

**Goal**: 在工作時段結束時提醒提交，於寬限內完成 `dida commit` 則標記 `committed`，逾時自動鎖定為 `missed`，並提供常駐守護程式與通知。

**Independent Test**: 啟動 daemon → 時間到達槽結束 → 於寬限內提交一筆 → 系統記錄為 `committed`；另一槽逾時未提交 → 被標記為 `missed`。

### Tests for User Story 1（需先編寫並驗證失敗）

- [ ] T013 [P] [US1] 撰寫槽生成與逾時判定單元測試 `tests/unit/test_slot_engine.py`（涵蓋工作時段、寬限、missed 鎖定）
- [ ] T014 [P] [US1] 撰寫提交流程整合測試 `tests/integration/test_commit_flow.py`（模擬提醒→提交→狀態更新）
- [ ] T015 [P] [US1] 撰寫 daemon 指令與提醒行為整合測試 `tests/integration/test_daemon_cli.py`

### Implementation for User Story 1

- [ ] T016 [P] [US1] 建立 Slot 模型 `dida/models/slot.py`（欄位：slot_id, start_utc, end_utc, status, commit_id, filled_late）
- [ ] T017 [P] [US1] 建立 Commit 模型 `dida/models/commit.py`（欄位：commit_id, created_utc, title, notes, duration_min, filled_from_slot, links）
- [ ] T018 [US1] 更新初始遷移 `dida/storage/migrations/versions/0001_initial.py` 以建立 slot/commit 資料表與索引
- [ ] T019 [US1] 擴充儲存層 `dida/storage/repositories.py`，提供槽查詢、狀態更新與提交寫入
- [ ] T020 [US1] 實作槽引擎 `dida/scheduler/slot_engine.py`（生成每日槽、判定逾時、鎖定）
- [ ] T021 [US1] 實作寬限與補登政策 `dida/scheduler/policies.py`（end+grace 檢查、missed 鎖定）
- [ ] T022 [US1] 實作 APScheduler 守護程式 `dida/scheduler/daemon.py`（註冊提醒與 close-day job，支援啟停）
- [ ] T023 [US1] 建立通知抽象 `dida/notify/base.py` 與 `dida/notify/windows.py`、`dida/notify/linux.py`、`dida/notify/macos.py` 的最小實作（無通知時回退終端訊息）
- [ ] T024 [US1] 建立 CLI 共用工具 `dida/cli/utils.py`（解析槽 ID、格式化提示）
- [ ] T025 [US1] 實作 `dida/cli/commands/daemon.py`（start/stop/status，呼叫守護程式 API）
- [ ] T026 [US1] 實作 `dida/cli/commands/commit.py`（綁定最近結束槽、輸入標題/備註/標籤、寫入資料）
- [ ] T027 [US1] 更新 `dida/cli/main.py` 註冊 daemon 與 commit 指令，並設定預設日誌輸出
- [ ] T028 [US1] 擴充日誌紀錄，於提醒、提交、逾時事件寫入 `dida/utils/logging.py`

**Checkpoint**: 完成 US1 後，使用者可於 CLI 啟動守護程式並依提醒提交，missed 槽會自動鎖定。

---

## Phase 4: User Story 2 - 補登與狀態可視化 (Priority: P2)

**Goal**: 使用者可對逾時槽進行一次補登，並透過數線與樹狀圖（CLI/TUI）檢視槽狀態、專案與標籤。

**Independent Test**: 建立一日資料 → 有槽標記為 missed → 執行 `dida retro-fill` 成功補登且再執行被拒絕 → `dida timeline --tui` 与 `dida tree` 顯示顏色與階層資訊。

### Tests for User Story 2

- [ ] T029 [P] [US2] 撰寫補登規則單元測試 `tests/unit/test_retro_fill.py`（驗證同日一次限制與 filled_late 標記）
- [ ] T030 [P] [US2] 撰寫 timeline 檢視快照測試 `tests/e2e/test_timeline_tui.py`（顏色、快捷鍵、狀態標示）
- [ ] T031 [P] [US2] 撰寫 tree 視圖整合測試 `tests/integration/test_tree_view.py`（專案→日期→commit 展開與篩選）

### Implementation for User Story 2

- [ ] T032 [P] [US2] 建立 Project 模型 `dida/models/project.py`（名稱、封存欄位）與關聯表 `dida/models/relations.py`（CommitProject）
- [ ] T033 [P] [US2] 建立 Tag 模型 `dida/models/tag.py` 與 CommitTag 關聯（支援多標籤）
- [ ] T034 [US2] 更新資料遷移 `dida/storage/migrations/versions/0002_projects_and_tags.py`（專案、標籤、關聯、filled_late 欄位）
- [ ] T035 [US2] 擴充儲存層 `dida/storage/repositories.py`，支援專案/標籤 CRUD 與 retro-fill 操作
- [ ] T036 [US2] 擴充補登政策 `dida/scheduler/policies.py`（同日一次限制、filled_late 標記）
- [ ] T037 [US2] 實作 `dida/cli/commands/retro_fill.py`（補登流程、錯誤碼）
- [ ] T038 [US2] 實作 `dida/cli/commands/slots.py`（list/mark，支援 `missed|empty`）
- [ ] T039 [US2] 建立 timeline 資料集轉換 `dida/tui/widgets.py`（顏色映射、狀態轉換）
- [ ] T040 [US2] 實作 TUI timeline 視圖 `dida/tui/timeline_view.py`（鍵盤導覽、顏色 fallback、細節面板）
- [ ] T041 [US2] 實作 TUI tree 視圖 `dida/tui/tree_view.py`（專案/日期/commit 展開、篩選）
- [ ] T042 [US2] 實作 CLI `dida/cli/commands/timeline.py` 與 `dida/cli/commands/tree.py`（`--tui/--plain` 選項）
- [ ] T043 [US2] 更新 `dida/notify/base.py` 支援提醒待補列表輸出與隔日集中提示

**Checkpoint**: 完成 US2 後，使用者能補登一次、檢視數線與專案樹狀圖，補登限制與狀態顯示皆可驗證。

---

## Phase 5: User Story 3 - 日結算與匯出 (Priority: P3)

**Goal**: 今日最後一次紀錄後自動產生日結算，並可匯出 Markdown/CSV 報告，`dida close-day` 與 `dida export` 可獨立運作。

**Independent Test**: 建立含多槽、多專案資料 → 執行 `dida close-day --export md,csv` → 驗證報告欄位與時數正確 → 確認自動結算觸發與通知。

### Tests for User Story 3

- [ ] T044 [P] [US3] 撰寫報表聚合單元測試 `tests/unit/test_reporting.py`（專案/標籤加總、missed/late 統計）
- [ ] T045 [P] [US3] 撰寫 `close-day` 整合測試 `tests/integration/test_close_day.py`（自動與手動結算流程）
- [ ] T046 [P] [US3] 撰寫匯出檔案端到端測試 `tests/e2e/test_export_reports.py`（Markdown/CSV 內容比對）

### Implementation for User Story 3

- [ ] T047 [US3] 實作資料聚合 `dida/reporting/aggregator.py`（專案/標籤用時、missed/late 統計、紀要抽取）
- [ ] T048 [US3] 實作 Markdown 匯出器 `dida/reporting/markdown.py`
- [ ] T049 [US3] 實作 CSV 匯出器 `dida/reporting/csv.py`
- [ ] T050 [US3] 實作 CLI `dida/cli/commands/close_day.py`（自動補登提示、報表輸出）
- [ ] T051 [US3] 實作 CLI `dida/cli/commands/export.py`（日期範圍、格式、多檔產出）
- [ ] T052 [US3] 擴充守護程式 `dida/scheduler/daemon.py`，加入 close-day 自動觸發與待補提醒
- [ ] T053 [US3] 擴充 `dida/utils/time.py` 支援跨日判定與 DST 調整，確保 close-day 檢查無誤
- [ ] T054 [US3] 為報表輸出建立本機版本化預留（建立檔名規則與目錄）`dida/reporting/aggregator.py`

**Checkpoint**: 完成 US3 後，可自動或手動執行日結算與匯出，報表與統計符合驗收條件。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 跨故事的最後修整與交付物

- [ ] T055 [P] 整理 OS 排程介面 `dida/adapters/os_scheduler.py` 與 `dida/cli/commands/schedule.py`（Windows Task Scheduler、launchd、systemd --user 指令產生）
- [ ] T056 [P] 完成 PyInstaller 打包腳本 `build/pyinstaller.spec` 與 CI smoke 測試腳本 `scripts/test_package.sh`
- [ ] T057 更新 README.md 與 `docs/cli-manual.md`，包含所有指令、旗標、錯誤碼與範例
- [ ] T058 產出 mermaid 圖表（流程、狀態、循序）於 `docs/diagrams.md` 並嵌入 SPEC/README
- [ ] T059 建立樣例設定與示範資料 `examples/dida_sample_day/`（含匯出檔案）
- [ ] T060 最終驗證：依 quickstart 指引執行 `dida init → commit → timeline/tree → close-day → export` 並更新 `docs/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 → Phase 2**：建立專案骨架後，實作核心基礎。  
- **Phase 2 → User Stories (Phases 3–5)**：所有使用者故事需依賴設定、儲存與日誌基礎。  
- **Phase 3 → Phase 4 → Phase 5**：使用者故事依優先順序（P1 → P2 → P3）交付；後續故事可在完成前一故事後開始，或在基礎完成後依資源平行推進。  
- **Phase 6**：僅在所有目標故事完成後進行整體收尾。

### User Story Dependency Graph

```
US1 (提醒與提交)
  ↓
US2 (補登與視覺化)
  ↓
US3 (日結算與匯出)
```

### Within Each Story

- 先撰寫測試（TDD），確認失敗後再著手模型/服務/CLI。  
- 模型與遷移 → 儲存層 → 業務邏輯 → CLI/TUI 命令 → 日誌與通知整合。  
- 完成故事後執行該故事的整合/端到端測試，確認可獨立運作。

---

## Parallel Execution Examples

### User Story 1

- 可平行進行：T013（unit 測試）、T014（整合測試）、T015（daemon 測試）  
- 可平行進行：T016（Slot 模型）與 T017（Commit 模型）  
- `dida/notify/*.py`（T023）可與 `dida/cli/utils.py`（T024）平行

### User Story 2

- 可平行進行：T029、T030、T031（不同測試檔案）  
- 可平行進行：T032（Project 模型）與 T033（Tag 模型）  
- T040（timeline TUI）與 T041（tree TUI）可並行，完成後再整合 CLI（T042）

### User Story 3

- 可平行進行：T044、T045、T046（三種測試類型）  
- 可平行進行：T048（Markdown）與 T049（CSV）匯出器撰寫  
- T050（close-day CLI）與 T051（export CLI）可在聚合器完成後分工

---

## Implementation Strategy

### MVP 交付（先完成 US1）

1. 完成 Phase 1 與 Phase 2 建置。  
2. 依序執行 US1 測試→實作任務，驗證提醒、提交與逾時鎖定。  
3. 交付基本 CLI/daemon 功能，作為最小可行產品。

### 漸進式擴充

1. US1 穩定後，導入 US2 補登與視覺化，持續保持 CLI/TUI 可獨立驗證。  
2. 完成 US3 日結算與匯出，確保報表與匯出格式符合規格。  
3. 最後統一處理排程、打包與文件，為正式釋出做準備。

### 團隊分工建議

- 階段一（Foundation）：共同完成以確保共識。  
- 階段二：  
  - 成員 A 聚焦 US1（提醒與提交）  
  - 成員 B 聚焦 US2（補登與視覺化）  
  - 成員 C 聚焦 US3（報表匯出）  
- 最後一週共同處理 Phase 6 收尾與跨平台驗證。

---

## Notes

- 標記 [P] 的任務可由不同成員同時進行，避免檔案衝突。  
- 每項任務完成後應提交獨立 commit，便於回溯。  
- 驗證時優先依各故事的獨立測試腳本執行，確保功能分層清楚。  
- 未列入的延伸需求（presence、托盤等）保持在後續改版，避免影響當前里程碑。  
- MVP 建議在完成 US1 後即行驗收，以收集使用者回饋。  
- 在實作通知與排程時，確保無法支援的平台有清楚的 fallback 行為與錯誤訊息。
