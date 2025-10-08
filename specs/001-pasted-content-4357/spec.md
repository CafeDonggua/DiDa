# Feature Specification: Dida 固定時間槽工作紀錄與日結算

**Feature Branch**: `001-pasted-content-4357`  
**Created**: 2025-10-08  
**Status**: Draft  
**Input**: User description: "Dida：以「固定時間槽」為核心的工作紀錄與日結算 CLI/TUI 工具（繁體中文）"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 準時提醒與提交日誌 (Priority: P1)

身為使用者，我在設定好的工作時段內，於每個固定時間槽結束時收到提醒，並可在寬限期內提交該時段的工作紀錄。

**Why this priority**: 沒有準時提醒與提交流程，整個固定時間槽制度便無法運作，屬於系統最核心價值。

**Independent Test**: 只需啟動一日行程並觀察提醒→提交→記錄入庫流程，即可驗證。

**Acceptance Scenarios**:

1. **Given** 已設定 09:00–17:00 工作時段、槽長 30 分、寬限 5 分，**When** 時間到 09:30，**Then** 終端出現提醒並允許我輸入該槽的工作內容。
2. **Given** 系統已於 09:30 發送提醒，**When** 我在 09:34 內完成 `dida commit`，**Then** 該槽標記為 `committed` 並記錄提交內容。
3. **Given** 09:30 的提醒已過且我在 09:36 仍未提交，**When** 系統判定逾時，**Then** 該槽標記為 `missed` 並不再允許直接提交。

---

### User Story 2 - 補登與狀態可視化 (Priority: P2)

身為使用者，我可以在當日結束前針對逾時槽補登一次，並透過數線與樹狀圖快速檢視所有槽的狀態與所屬專案。

**Why this priority**: 補登與可視化讓使用者維持完整紀錄並追蹤缺漏，是日結算前的必要支援。

**Independent Test**: 可在有逾時槽的情境下，使用 `dida retro-fill` 與 `dida timeline --tui` 驗證流程。

**Acceptance Scenarios**:

1. **Given** 某槽被標記為 `missed` 且當天仍未結束，**When** 我執行 `dida retro-fill --slot <id>` 並成功提交，**Then** 該槽狀態改為 `committed`、`filled_late=true`，且無法再次補登。
2. **Given** 今日已有多個提交與逾時槽，**When** 我執行 `dida timeline --tui`，**Then** 在終端看到以顏色標示的時間軸，可透過鍵盤操作查看每槽細節。
3. **Given** 我想依專案檢視歷史紀錄，**When** 執行 `dida tree --since 2025-10-01 --project 研究`, **Then** 終端呈現專案→日期→commits 的樹狀結構。

---

### User Story 3 - 日結算與匯出 (Priority: P3)

身為使用者，我在完成當日最後一次紀錄後，可取得自動生成的日結算報告並匯出 Markdown/CSV，作為日報或審計資料。

**Why this priority**: 日結算是工作紀錄制度的成果呈現，可支援後續報表與週期性回顧。

**Independent Test**: 建立含多槽資料的一天，觸發 `dida close-day` 並檢查輸出的報告內容。

**Acceptance Scenarios**:

1. **Given** 今日所有槽皆已處理且時間達最後槽結束+寬限，**When** 系統自動觸發日結算，**Then** 終端顯示各專案用時、逾時/補登統計與今日紀要。
2. **Given** 我希望手動結算，**When** 執行 `dida close-day --export md,csv`，**Then** 產出 `YYYY-MM-DD.md` 與 `YYYY-MM-DD.csv`，內容與資料庫一致且時間加總正確。
3. **Given** 隔日開工時仍有昨日未補的槽，**When** 我啟動 CLI，**Then** 系統集中提示待補資訊而非即刻強制提醒。

### Edge Cases

- 使用者在工作時段內暫時離席或系統待機，醒來後需自動判斷是否有槽需要補提醒或直接標記 `missed`。
- 使用者跨日或跨時區作業時，系統必須正確換日並以 UTC 儲存，再依 Asia/Taipei 顯示。
- 同一時間槽不應被多次補登；若已使用補登次數需拒絕再次操作並提供明確錯誤碼。
- 使用者手動標記 `empty` 後，不應再允許提交該槽，避免重覆紀錄。
- TUI 在無顏色支援的終端需 fallback 顯示狀態符號，確保可讀性。
- 系統重啟或更新後，未完成的 `close-day` 流程應再次提示使用者補執行。

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系統必須允許使用者透過 `dida init` 完成初次設定（工作時段、槽長、寬限、時區、儲存路徑）。
- **FR-002**: 系統必須依設定自動生成或即時計算每日所有槽，並在槽結束時於 CLI/TUI 顯示提醒。
- **FR-003**: 若在 `end + grace` 仍未提交，系統必須自動將該槽狀態設為 `missed` 並鎖定時長。
- **FR-004**: 系統必須允許使用者在工作時段內透過 `dida commit` 提交紀錄，包含標題、備註、專案、標籤、連結與可調整時長（不超過槽長）。
- **FR-005**: 若使用者主動宣告休息，系統必須提供 `dida slots mark --status empty`，並阻止後續在該槽提交。
- **FR-006**: 每個逾時槽必須允許使用者僅執行一次 `dida retro-fill`，成功後標記 `filled_late=true` 並阻擋再次補登。
- **FR-007**: 系統必須提供 `dida timeline` 與 `dida tree` 指令，以 CLI 或 TUI 呈現時段與專案樹狀視圖，支援日期、專案、標籤過濾。
- **FR-008**: 系統必須於每日最後槽結束且寬限期結束後自動觸發日結算，或在使用者執行 `dida close-day` 時產製相同輸出。
- **FR-009**: 日結算輸出必須包含各專案與標籤的總時數、逾時/補登統計、重點紀要，並可匯出 Markdown 與 CSV 檔案至指定路徑。
- **FR-010**: 系統必須提供 `dida export` 以日期範圍批次匯出過往紀錄（md/csv），並保證匯出內容與內部資料一致。
- **FR-011**: 系統必須寫入本機文字日誌，記錄提醒、提交、逾時、補登、結算等事件，並支援設定日誌等級。
- **FR-012**: CLI 與 TUI 所有介面、訊息與錯誤碼必須以繁體中文呈現，並提供操作提示與修復建議。
- **FR-013**: 系統必須提供 `dida daemon` 與 `dida schedule` 指令框架，允許使用者選擇常駐或作業系統排程整合（可為占位實作，但需維持指令可用）。
- **FR-014**: 系統在檢測到睡眠/喚醒或跨日時，必須重新計算當前槽並補發提醒或標記逾時，確保資料一致性。

### Key Entities *(include if feature involves data)*

- **Slot**: 代表一個固定時間槽，包含 `slot_id`, `start_utc`, `end_utc`, `status`, `commit_id`, `filled_late`，與 Commit 一對一（或空），並記錄是否已補登。
- **Commit**: 代表一次工作紀錄，包含 `commit_id`, `created_utc`, `title`, `notes`, `duration_min`, `filled_from_slot`, `links[]`，可關聯多個專案與標籤。
- **Project**: 代表一個計畫或客戶，包含 `project_id`, `display_name`, `archived`，與 Commit 為多對多關係。
- **Tag**: 代表自訂標籤，透過 `CommitTag` 與 Commit 多對多關聯。
- **Configuration**: 儲存使用者偏好設定（工作時段、槽長、寬限、時區、補登政策、資料路徑），支援讀寫與驗證。
- **Report Artifact**: 代表匯出的 Markdown/CSV/JSONL 檔案的中繼資訊（日期、格式、輸出路徑、生成時間），用於追蹤匯出歷程。

### Dependencies & Assumptions

- 主要執行環境假設為可使用 Python 3.11 的本機終端（Windows PowerShell 或 WSL），且具備 ANSI 顏色支援或可自動退化。
- 本系統假設使用者允許安裝本機 SQLite 資料庫檔案於指定資料夾，並具備對該路徑的讀寫權限。
- 系統預期由使用者自行啟動常駐程式或設定 OS 排程；若未啟用，提醒僅於 CLI/TUI 操作時顯示。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% 使用者在工作時段內能於提醒後 5 分鐘內完成提交，系統正確記錄為 `committed`。
- **SC-002**: 日結算報告於結算觸發後 10 秒內生成，且所有專案/標籤時數加總誤差小於 1 分鐘。
- **SC-003**: 95% 的 CLI/TUI 操作在 Windows PowerShell 與 WSL 上成功執行，輸出為可讀的繁體中文且無亂碼。
- **SC-004**: 匯出指令在 100 筆日結算資料內於 5 秒內完成，產出 Markdown 與 CSV 內容與資料庫一致並通過自動驗證。
- **SC-005**: 使用者對提醒與可視化的滿意度（內部測試問卷）達到 4/5，並能在終端介面中辨識每個槽的狀態與顏色差異。
