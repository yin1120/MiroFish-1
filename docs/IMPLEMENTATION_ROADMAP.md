# 通用純文字桌遊多智能體模擬系統 — 專案程式架構、套件選型與 6 站「邊寫邊測」開發實施計畫 (`IMPLEMENTATION_ROADMAP`)

> **規格唯一基準**：[docs/FRD.md](file:///c:/Users/user/MiroFish/docs/FRD.md)、[docs/ARCHITECTURE.md](file:///c:/Users/user/MiroFish/docs/ARCHITECTURE.md)、[docs/AI_SCRIPT_GATEKEEPER_SPEC.md](file:///c:/Users/user/MiroFish/docs/AI_SCRIPT_GATEKEEPER_SPEC.md)、[docs/SCHEMA_REFERENCE.md](file:///c:/Users/user/MiroFish/docs/SCHEMA_REFERENCE.md)  
> **黃金測試資料集**：永久保存於 [`tests/fixtures/golden_scripts/`](file:///c:/Users/user/MiroFish/tests/fixtures/golden_scripts/) 之 **5 份純原生桌遊說明書 (`raw_manuals/`) ＋ 1 份真實缺漏負面檔 (`negative_manuals/neg_01_modern_art_missing_manifest.md`)**，搭配 2 份小型邊界負面測資（空間移動、死胡同階段）。  
> **技術棧**：後端 **Python 3.11 (FastAPI / SQLite / Pydantic v2)**、前端 **React + TypeScript + Vite (`*.tsx`)**。  
> **開發原則**：嚴格採「由底層到頂層、每站寫完即測、綠燈再進下一站」之**邊寫邊測（Build-and-Test Incrementally）**策略，並將測試拆分為「**0 Token 離線確定性單元／整合測試**」與「**真實 LLM API 實戰測試**」雙軌並進。

---

## 一、 現有環境盤點與開工前 3 項關鍵架構確認

在撰寫第一行正式程式碼前，經盤點目前 `c:\Users\user\MiroFish` 專案實況，有以下 **3 項架構決策**先提出與您確認：

| 確認項目 | 專案現況盤點 | 拍板方向（以核心系統為出發點） |
| :--- | :--- | :--- |
| **1. 後端 Web 框架與模組安置** | 舊版 MiroFish 後端為 `Flask 3.1`（混有 Zep / OASIS / Camel-AI），`backend/.venv` 為 **Python 3.11.9**。不須受限於舊版架構，舊版僅作參考。 | **獨立乾淨新核心 ＋ FastAPI + Uvicorn**：於 `backend/app/boardgame/` 從零建置 100% 獨立的現代化核心，直接以 SQLite 4 張表（含 `runtime_state`）作為唯一真實來源，**不綁定舊版 Flask、`simulation_runner.py` 或 `actions.jsonl` 雙寫負擔**；Web API 採 FastAPI + Uvicorn 原生結合 Pydantic v2 與 `/docs` 互動文件。 |
| **2. LLM 雙供應商設定（保留 Grok ＋ 新增 Gemini）** | 已新增 Gemini 新金鑰（`AQ.` 開頭屬 Google **Vertex AI Express Mode**，模型 `gemini-4-hydrogen`，使用 `google-genai` 並傳 `vertexai=True`，**無須手動填 URL**），並完整保留 Grok（`XAI_API_KEY` / `XAI_BASE_URL` / `GROK_MODEL`）。 | 封裝雙供應商 **`StructuredLLMClient`**，由 `.env` 的 `LLM_PROVIDER=gemini \| grok` 一鍵切換：<br/>• `gemini`：走官方 `google-genai` SDK (`vertexai=True`, `gemini-4-hydrogen`)；<br/>• `grok`：走 `openai` SDK (`https://api.x.ai/v1`, `grok-4.20-0309-non-reasoning`)。 |
| **3. 前端 React 專案** | 舊版 `frontend/` 為 Vue 3，不須遷就舊版相容性。 | 第 1～5 站先把後端核心與自動化測試做到 100% 穩定；第 6 站直接建立全新 **React + TypeScript + Vite** 前端專案，與 FastAPI REST API 完整串接。 |

---

## 二、 系統完整程式架構設計（分層架構 ＋ 目錄樹 ＋ 核心資料流）

### 2.1 五層低耦合程式架構圖

```mermaid
graph TB
    subgraph L5["【層 5：前端展示與 API 路由層 (Presentation & API Layer)】"]
        ReactUI["React 前端 (frontend-react/)<br/>• 劇本上傳與 4 層審查報告彈窗<br/>• 2~3 秒輪詢動態看板 / 心智筆記卡片 / 復盤與訪談"]
        FastAPI["FastAPI 路由層 (backend/app/boardgame/api/)<br/>• /scripts/validate & /scripts/ingest<br/>• /sessions/{id}/start, /pause, /resume, /run-status/detail<br/>• /sessions/{id}/report & /interview"]
    end

    subgraph L4["【層 4：流程編排與 Agent 思考執行層 (Orchestration & Agent Layer)】"]
        Gatekeeper["匯入前置審查與精修 (ingestion/)<br/>• script_validator_and_refiner.py (4層審查+精修)<br/>• post_llm_gate.py (7道Python確定性閘門)<br/>• board_orchestrator.py (4大範本功能分離造版)<br/>• player_persona_generator.py (選配個性補齊)"]
        TurnRunner["回合制推演與 Agent 思考 (runtime/)<br/>• agent_turn_runner.py (4大輸入組裝 + 4步驟思考)<br/>• run_larp_simulation.py (主循環 + 重試上限2次)<br/>• report_agent.py (終局復盤 + 賽後1對1訪談)"]
    end

    subgraph L3["【層 3：最高權限遊戲機制核心與 7 大工具箱 (Supreme Mechanism Engine)】"]
        Engine["最高機制核心 (engine/mechanism_engine.py)<br/>• 內建動態順序決定 (turn_direction +1/-1 / skip_round 當下復原 / eliminated)<br/>• turn_guidance 合成 (不累積歷史 ➔ special_notices)<br/>• 事前 3 道 if 關卡 + working_ledger 累計檢核<br/>• 先審核後單一 SQLite Transaction 原子提交<br/>• 常駐原則 5 統一勝負終止 (immediate / end_of_round + priority)"]
        Tools["按需掛載 7 大工具箱 (engine/system_tools/)<br/>① numeric_calculator ② random_engine ③ batch_collector<br/>④ state_mutator ⑤ sub_loop_controller ⑥ secret_vault_dispatcher<br/>⑦ semantic_evaluator (唯一按需 LLM)"]
    end

    subgraph L2["【層 2：資料契約與持久化底座層 (Schemas & Storage Layer)】"]
        Schemas["Pydantic v2 強型別契約 (schemas/)<br/>• 6 大結構 + ValidationReport + IngestedGameBundle"]
        Storage["單一真相來源儲存服務 (storage/)<br/>• db_manager.py (SQLite 4張表 / 45欄 / ACID)<br/>• session_asset_service.py (兩大歸屬層 + 寫入觸發 sync_profiles_json)<br/>• mind_notes_service.py (心智筆記 + last_read_post_id 游標)<br/>• post_service.py (posts 永久時間線 + 零 LLM SYSTEM_NOTICE)"]
    end

    subgraph L1["【層 1：共用基礎設施層 (Infrastructure)】"]
        LLMClient["llm_client.py (統一 Structured Output 封裝 + tenacity 重試 + 算力日誌)"]
        Config["config.py (.env 讀取 + 路徑設定)"]
    end

    ReactUI <-->|"REST JSON (每 2~3 秒輪詢)"| FastAPI
    FastAPI --> Gatekeeper
    FastAPI --> TurnRunner
    Gatekeeper --> Storage
    Gatekeeper --> LLMClient
    TurnRunner <--> Engine
    TurnRunner --> LLMClient
    Engine <--> Tools
    Engine --> Storage
    Tools --> Storage
    Tools -.->|"僅 semantic_evaluator"| LLMClient
    Schemas -.-> Gatekeeper
    Schemas -.-> Engine
    Schemas -.-> TurnRunner
    Schemas -.-> Storage
```

---

### 2.2 完整程式碼目錄結構與單一職責對照

```text
MiroFish/
├── backend/
│   ├── app/
│   │   └── boardgame/                       # ★ 新系統獨立乾淨核心套件（零 Zep / 零 OASIS 依賴）
│   │       ├── __init__.py
│   │       ├── config.py                    # 讀取 .env、資料夾路徑、LLM 參數、MAX_ACTION_RETRY=2
│   │       ├── llm_client.py                # 統一 Structured Output 客戶端（支援 Pydantic Schema、重試、截斷修復）
│   │       │
│   │       ├── schemas/                     # 【層 2】Pydantic v2 強型別資料契約（100% 對齊 SCHEMA_REFERENCE.md）
│   │       │   ├── rulebook.py              # game_rulebook.json（固定寫死三公理 + world_view/phases/rules/victory）
│   │       │   ├── profile.py               # agent_profiles.json（對稱 public/private + 選填 others_only_holdings）
│   │       │   ├── turn_io.py               # turn_guidance、agent_turn_output、mind_notes、5 大基礎動作 Enum
│   │       │   ├── asset.py                 # session_assets 5 核心欄位、兩大歸屬層、visibility/status Enum
│   │       │   └── gatekeeper.py            # ValidationReport、IngestedGameBundle、ContractRules
│   │       │
│   │       ├── storage/                     # 【層 2】SQLite 4 張核心表（45 欄）與 JSON 同步底座
│   │       │   ├── db_manager.py            # SQLite 連線管理、4 張表建表 DDL、單一 Transaction Context Manager
│   │       │   ├── session_asset_service.py # session_assets CRUD（僅機制可調用）+ 寫入事件驅動 sync_profiles_json()
│   │       │   ├── mind_notes_service.py    # mind_notes / mind_notes_history / last_read_post_id 讀寫
│   │       │   └── post_service.py          # posts 寫入、visible_to 權限過濾、分層歷史組裝、零 LLM SYSTEM_NOTICE
│   │       │
│   │       ├── ingestion/                   # 【層 4】匯入前置 AI 4 層審查、精修與功能分離造版
│   │       │   ├── script_validator_and_refiner.py  # 100% LLM Structured Output 4 層審查 + 單一來源精修
│   │       │   ├── post_llm_gate.py         # 7 道 Python 確定性二次校驗閘門（無語意編號、白名單、防劇透）
│   │       │   ├── board_orchestrator.py    # 4 大純互動看板 Few-Shot 造版與原子落庫（不發開局敲鐘雜訊）
│   │       │   └── player_persona_generator.py      # 僅勾選 auto_fill_player_personality 時 AI 補齊純文字個性
│   │       │
│   │       ├── engine/                      # 【層 3】最高權限遊戲機制核心與 7 大按需工具箱
│   │       │   ├── mechanism_engine.py      # 動態順序決定、turn_guidance 合成、循序 if 關卡、working_ledger、原子提交、原則 5 終止
│   │       │   └── system_tools/            # 按 enabled_tools 按需載入（未掛載 0 呼叫、0 算力）
│   │       │       ├── registry.py          # 工具註冊表與按需調度入口
│   │       │       ├── numeric_calculator.py    # 數值加減、餘額防透支、排行、輪次/冷卻/會談計數
│   │       │       ├── random_engine.py         # random 亂數、順序洗亂、無放回抽樣、平手三輪隨機
│   │       │       ├── batch_collector.py       # 暗中/同步批次收集、零洩密結算、劇本優先/預設三輪平手收斂
│   │       │       ├── state_mutator.py         # 原子異動 session_assets/turn_status + 順手覆寫 agent_profiles.json
│   │       │       ├── sub_loop_controller.py   # START_GROUP_SESSION、被動插話、自由競標轉回合之堆疊控制
│   │       │       ├── secret_vault_dispatcher.py # 僅含 in_vault/題庫答案時巡邏分發（純終局真相 0 巡邏）
│   │       │       └── semantic_evaluator.py    # 無狀態 evaluate_semantic_rule（唯一按需 LLM 工具）
│   │       │
│   │       ├── runtime/                     # 【層 4】Agent 思考執行器、外殼相容與終局復盤
│   │       │   ├── agent_turn_runner.py     # 極致精簡 4 大輸入組裝（含本人 others_only 遮罩）+ 4 步驟輸出
│   │       │   ├── simulation_runner.py     # 背景執行控制、暫停/重啟 runtime_state 斷點續跑、run_state.json 相容
│   │       │   └── report_agent.py          # 終局復盤報告（依 user_enabled_options 觸發）+ 賽後 1 對 1 訪談
│   │       │
│   │       └── api/                         # 【層 5】FastAPI REST 路由入口
│   │           ├── main.py                  # FastAPI App、CORS、Lifespan 初始化
│   │           ├── routes_scripts.py        # 上傳、4 層預審、確認開局人數/選角、正式匯入
│   │           ├── routes_simulation.py     # 啟動/暫停/恢復、每 2~3 秒 detail 輪詢、查規則書/Profile/心智筆記
│   │           └── routes_report.py         # 終局復盤報告生成與查詢、賽後 1 對 1 訪談對話
│   │
│   └── scripts/
│       └── run_larp_simulation.py           # CLI / 子進程回合制推演入口（供測試與背景執行器呼叫）
│
├── frontend-react/                          # ★ 第 6 站新建之 React + TypeScript 前端（不干擾舊 Vue frontend/）
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── api/                             # API 封裝與 React Query 2~3 秒增量輪詢 Hooks
│       ├── components/
│       │   ├── ScriptUploadView.tsx         # 劇本上傳 ＋ user_enabled_options 手動選配面板
│       │   ├── ValidationReportModal.tsx    # 4 層審查結果展示 ＋ 人數區間／核心鎖死與選配角色挑選
│       │   ├── RulebookModal.tsx            # game_rulebook.json 檢視彈窗
│       │   ├── PlayerPersonaCard.tsx        # 公私對稱 Profile（含 others_only 視角檢視）
│       │   ├── DynamicBoardContainer.tsx    # 功能單一分離動態看板（頂部暫存分頁 + 右側抽屜導航）
│       │   ├── MindNotesCard.tsx            # 純文字雙區塊心智筆記卡片（可切換歷史輪次）
│       │   ├── SimulationReportView.tsx     # 終局勝負、真相還原與復盤報告
│       │   └── InteractionView.tsx          # 賽後第一人稱 1 對 1 深度訪談
│       └── App.tsx
│
└── tests/
    ├── fixtures/golden_scripts/             # 既有 5 份純原生黃金說明書 + 負面測試說明書
    ├── unit/                                # 0 Token 離線確定性單元測試（第 1、3 站主力）
    ├── integration/                         # Mock LLM / SQLite 端到端全機制整合測試（第 1、3、5 站）
    └── live_llm/                            # 真實 LLM API 實戰測試（第 2、4 站，標記 @pytest.mark.live）
```

---

### 2.3 核心防錯機制與關鍵實作細節（完全落實所有定案）

1. **玩家零資料庫直接存取權限**：`agent_turn_runner.py` 絕對不匯入 `session_asset_service.py`；玩家思考所需資料一律從 `game_rulebook.json`、`agent_profiles.json`（由 `agent_turn_runner` 依本人/他人視角做記憶體遮罩，包含 `others_only_holdings` 對本人遮罩為 `{"id", "title": "【未知物件】", "status"}`）、以及 `post_service.get_visible_posts()`（已依 `visible_to` 過濾並用 `last_read_post_id` 切分已讀／未讀）取得。
2. **無語意中性流水編號防劇透**：`post_llm_gate.py` 與 `board_orchestrator.py` 在寫入 `session_assets` 前，對所有隨機物件庫強制先透過 `random_engine.shuffle()` 打亂順序，再由 Python 統一配發 `item_001`、`item_002`...，絕不信任 LLM 自編可能洩密的語意 ID。
3. **寫入事件驅動同步 ＋ 先審核後原子提交**：
   - 玩家輸出 JSON（含 `mind_notes` 與 `actions`）僅暫存記憶體；
   - 事前 3 道 `if` 關卡透過記憶體臨時沙盒 `working_ledger` 驗證同回合多動作累計資源與物件狀態；
   - 屬**系統硬性違規**則丟棄草稿（DB 0 寫入，天然停在上一輪乾淨版）並帶回 `rejection_feedback` 重試（上限 2 次）；屬**劇本明訂之規則內犯規罰則**則放行提交至 Post-Action 結算；
   - 通過後在**單一 SQLite Transaction** 內一次寫入：`posts` ➔ `mind_notes` & `mind_notes_history` ➔ `game_sessions.runtime_state` ➔ `last_read_post_id`（停留於本次玩家自身最後一則貼文 ID，嚴格早於事後 `SYSTEM_NOTICE`）➔ 若有物件/數值異動則呼叫 `sync_profiles_json()` 覆寫 `agent_profiles.json`（純聊天輪次對資產表 **0 查詢、0 寫檔**）。
4. **路線 1「是否累積歷史」唯一分界原則**：
   - `post_service.py` 僅在「需要累積歷史且須各玩家追蹤已讀」時寫入零 LLM Python 確定性 `SYSTEM_NOTICE`；
   - `mechanism_engine.py` 僅將「不累積歷史、僅對當下這一步有效」的行動指引與此刻公共空間即時盤面快照組裝入 `turn_guidance.special_notices`；
   - 開局敲鐘、收件回執、每輪點名、終局寫板皆不實作、絕不寫入。

---

## 三、 完整套件清單與選型理由

### 3.1 後端 Python 套件（運行於 `backend/.venv` — Python 3.11.9）

| 類別 | 套件名稱 | 目前狀態 | 選型理由與系統用途 |
| :--- | :--- | :---: | :--- |
| **資料庫與核心邏輯** | `sqlite3`、`random`、`json`、`pathlib`、`dataclasses`、`logging` | ✅ Python 內建<br/>(0 外部依賴) | 4 張核心表 ACID 單一交易、真隨機洗亂抽樣、`game_rulebook.json` / `agent_profiles.json` 讀寫與執行日誌。 |
| **強型別資料契約** | `pydantic>=2.10` | ✅ `.venv` 已裝 | 定義 6 大結構、`ValidationReport`、`IngestedGameBundle`、`agent_turn_output`；同時用於生成 LLM Structured Output JSON Schema 與 FastAPI 請求驗證。 |
| **LLM 結構化呼叫** | `google-genai>=1.0`（Gemini Vertex AI Express）＋ `openai>=1.50`（Grok xAI） | ✅ `openai` 已裝<br/>➕ `.venv` 補裝 `google-genai` | 雙供應商統一抽象層：`gemini-4-hydrogen` 走 `google-genai` (`vertexai=True`，免填 URL、原生 Pydantic Schema 結構化輸出)；`grok` 走 `openai` SDK，靠 `LLM_PROVIDER` 一鍵切換。 |
| **API 穩定性重試** | `tenacity>=9.0` | ➕ 建議新增 | 處理 LLM 網路逾時、429 限流之指數退避自動重試（比手寫 `while` 乾淨可靠）。 |
| **Web API 框架** | `fastapi>=0.115` + `uvicorn[standard]>=0.32` | ➕ 建議新增<br/>*(若選 Flask 則已裝)* | 原生結合 Pydantic v2、非同步背景推演管理、自動產生 `/docs` Swagger 測試介面，方便邊寫邊測 API。 |
| **設定與檔案讀取** | `python-dotenv>=1.0`、`PyMuPDF`、`charset-normalizer` | ✅ `.venv` 已裝 | 讀取 `.env` 金鑰設定；支援上傳 `.md` / `.txt` / `.pdf` 桌遊說明書自動轉純文字。 |
| **自動化測試框架** | `pytest>=8.0`、`pytest-asyncio>=0.23`、`httpx>=0.28` | ✅ `httpx` 已裝<br/>➕ 確認 `pytest` | 跑 0 Token 單元/整合測試、FastAPI `TestClient` 端點測試，以及 `@pytest.mark.live` 真實 LLM 實戰測試。 |
| **徹底移除之舊依賴** | ~~`zep-cloud`~~、~~`camel-oasis`~~、~~`camel-ai`~~ | 🗑️ 新核心**零引入** | 新系統已徹底拔除外部知識圖譜與 OASIS/Camel 框架，輕量、啟動快且 100% 可控。 |

### 3.2 前端 React 套件（第 6 站新建於 `frontend-react/` — Node v24.12）

| 類別 | 套件名稱 | 選型理由與系統用途 |
| :--- | :--- | :--- |
| **核心框架與建置** | `react`、`react-dom`、`typescript`、`vite`、`@vitejs/plugin-react` | 符合 React + TypeScript 規範，Vite 熱更新與打包極速。 |
| **介面樣式與圖示** | `tailwindcss`、`lucide-react` | 快速實作單一焦點看板、頂部暫存分頁、最右側可收納滑動直排抽屜導航與心智筆記卡片。 |
| **2~3 秒輪詢與狀態管理** | `@tanstack/react-query`、`axios` | `useQuery` 原生內建 `refetchInterval: 2500`、背景自動暫停與錯誤重試，完美對齊 `FRD-09` 原生 REST 增量輪詢架構。 |
| **Markdown 渲染** | `react-markdown`、`remark-gfm` | 渲染終局復盤長篇報告（含 GFM 表格）與規則書。 |

---

## 四、 6 站「邊寫邊測」詳細實施計畫（每站綠燈再進下一站）

```mermaid
flowchart LR
    S1["第 1 站：契約與儲存底座<br/>(schemas + storage)<br/>🧪 0 Token 單元測試"] --> S2["第 2 站：AI 4 層審查與造版<br/>(ingestion)<br/>🧪 5+3 說明書真 LLM 測試"]
    S2 --> S3["第 3 站：7 大工具與機制核心<br/>(engine + system_tools)<br/>🧪 5 款劇本 Mock 壓測"]
    S3 --> S4["第 4 站：Agent 思考與主循環<br/>(agent_turn_runner)<br/>🧪 3 款異質桌遊真 LLM 實戰"]
    S4 --> S5["第 5 站：API 輪詢與復盤訪談<br/>(api + report_agent)<br/>🧪 斷點續跑 + API 整合測試"]
    S5 --> S6["第 6 站：React 前端整合<br/>(frontend-react/)<br/>🧪 瀏覽器 E2E 全流程驗收"]
```

### 第 1 站：強型別資料契約 (`schemas/`) 與 4 表（45 欄）儲存同步底座 (`storage/`)
- **實作檔案**：`config.py`、`schemas/*.py`、`storage/db_manager.py`、`storage/session_asset_service.py`、`storage/mind_notes_service.py`、`storage/post_service.py`。
- **邊寫邊測驗收（`tests/unit/test_stage1_storage.py` — 0 Token 秒跑）**：
  1. 驗證 4 張表全部 **45 個欄位** DDL 建立正確，且同庫跑多場對局時複合主鍵 `(session_id, id)` / `(session_id, agent_id)` **0 衝突**。
  2. 驗證無語意中性編號 `item_001`... 與系統管理鍵濾除（`supply_mode` / `dispatch_rule` / `group` / `template_id` / `task_id` / `in_public_space` 絕不外洩至 `agent_profiles.json`）。
  3. 驗證 `others_only_holdings` 導出：他人視角完整明文、本人視角自動遮罩僅留 `id` / `status` / `【未知物件】`；純公開桌遊省略空 `private_profile`。
  4. 驗證寫入事件驅動：純 `POST` 聊天輪次對 `session_assets` **0 查詢**、對 `agent_profiles.json` **0 寫檔**。
  5. 驗證 `posts` 權限過濾 (`visible_to`) 與 `last_read_post_id` 精準切分已讀／未讀區（且停留於玩家自身貼文 ID，嚴格早於事後 `SYSTEM_NOTICE`）。

### 第 2 站：AI 4 層合規審查、單一來源精修與 7 道 Python 二次校驗閘門 (`ingestion/`)
- **實作檔案**：`llm_client.py`、`ingestion/script_validator_and_refiner.py`、`ingestion/post_llm_gate.py`、`ingestion/board_orchestrator.py`、`ingestion/player_persona_generator.py`。
- **邊寫邊測驗收（`tests/unit/test_stage2_gate.py` 0 Token ＋ `tests/live_llm/test_stage2_live_ingestion.py` 真實 LLM）**：
  1. **Python 7 道閘門 0 Token 單元測試**：刻意餵入錯誤 Bundle（重複 ID、語意 ID 如 `red_5`、非討論板偷開 `WHISPER`、未掛載 `sub_loop_controller` 卻開 `START_GROUP_SESSION`、題庫答案外洩進規則書、優先級重複）驗證 **100% 攔截**。
  2. **5 份黃金原生說明書真實 LLM 測試**（`01_hanabi`、`02_uno`、`03_dead_stop`、`04_for_sale`、`05_secret_hitler`）：
     - 5 份全數通過 4 層審查與 7 道 Python 閘門，正確落庫 4 表 2 檔，且**開局 `posts` 0 條敲鐘雜訊**（僅 `03_dead_stop` 於 `task_score_board` 預置 3 題題幹）。
     - 驗證語意掛載準確性：`03_dead_stop` 掛載 `semantic_evaluator`、`sub_loop_controller` 且開啟 `WHISPER`；`01_hanabi` / `04_for_sale` / `05_secret_hitler` 不掛載 `semantic_evaluator`。
  3. **3 份負面埋雷說明書真實 LLM 測試**：
     - [`neg_01_modern_art_missing_manifest.md`](file:///c:/Users/user/MiroFish/tests/fixtures/golden_scripts/negative_manuals/neg_01_modern_art_missing_manifest.md)（70 張缺拍賣類型明細 ➔ 層級 ② 攔截，絕不腦補）；
     - 新增負面測資 2（依賴切換房間看線索 ➔ 層級 ③ 空間邊界攔截）；
     - 新增負面測資 3（階段狀態機無出口死胡同 ➔ 層級 ① 深審攔截）。

### 第 3 站：7 大本質通用系統工具箱 (`engine/system_tools/`) 與最高機制核心 (`engine/mechanism_engine.py`)
- **實作檔案**：`engine/system_tools/` 全部 7 個工具模組 ＋ `registry.py` ＋ `engine/mechanism_engine.py`。
- **邊寫邊測驗收（`tests/integration/test_stage3_mechanism_5games.py` — Mock Agent 0 Token 全面壓測 5 款黃金劇本）**：
  1. **`01_hanabi`（盲持＋公共空間資源＋雙終止時機）**：藍標為 0 給提示遭原則 2 攔截（0 寫入）、藍標為 8 棄置遭攔截、公開棄置區 (`public + discarded`) 正確呈現在 `special_notices`、3 紅失誤 `immediate` 立即停 vs 牌庫空後進最後一輪 `end_of_round` 停。
  2. **`02_uno`（順序反轉＋跨輪跳過＋規則內犯規放行）**：尾家對首家出 Skip 後跨大輪次**不提前洗掉 `skip_round`**、Reverse 反轉 `turn_direction (+1 ⇄ -1)`、冒險違法 `+4` **不攔截重試**而放行進入質疑子步驟、棄置區重洗 (`discarded ➔ in_vault`) 並重配無語意順序。
  3. **`03_dead_stop`（路線 1 歷史揭露＋私聊＋子回合＋語意評核）**：每輪揭露 2 條線索以零 LLM `SYSTEM_NOTICE` 寫入 `posts`（不重複塞進 `special_notices`）、`WHISPER` 自動補齊 `[author, ...targets, "System"]`、`START_GROUP_SESSION` 子回合排除 `WHISPER`、Mock `semantic_evaluator` 評核開放題。
  4. **`04_for_sale`（同輪累計防透支＋同時暗標＋兩大階段切換）**：實測 **`working_ledger` 同輪多動作累計扣款超支攔截（0 寫入）**、`batch_collector` 暗標同時收齊後零洩密公開結算、自由競標轉順時針子回合、房產換支票階段無縫切換。
  5. **`05_secret_hitler`（分步引導＋永久淘汰＋4 重優先級終止）**：實測 `MULTI_STEP_GUIDED`（總統抽 3 棄 1 傳 2 給總理）、處決設為 `eliminated` 永久 0 Token 跳過、4 重立即終止條件依 `priority` 精準裁決。

### 第 4 站：Agent 4 大輸入組裝、4 步驟思考與主循環執行器 (`runtime/agent_turn_runner.py` + `scripts/run_larp_simulation.py`)
- **實作檔案**：`runtime/agent_turn_runner.py`、`backend/scripts/run_larp_simulation.py`。
- **邊寫邊測驗收（`tests/live_llm/test_stage4_live_games.py` — 真實 LLM 實戰跑完 3 款最異質黃金劇本）**：
  1. **`01_hanabi`**：驗證無角色背景下的合作推理、本人完全看不到 `others_only` 牌面且能用 `item_XXX` 合法操作、公理二合作決策自然。
  2. **`03_dead_stop`**：驗證高度依賴人設與初始 `views_on_others` 的推理、心智筆記跨輪抓言行矛盾、私聊套話與終局兇手指認。
  3. **`05_secret_hitler`**：驗證陣營詐欺、秘密傳牌說謊與處決後休眠。
  4. **必查健檢指標**：0 長下文幻覺、0 `agent_id` 飄移、0 違規重試污染 `mind_notes`、`last_read_post_id` 100% 準確看到事後 `SYSTEM_NOTICE`。

### 第 5 站：REST API 輪詢層、斷點續跑、終局復盤 (`report_agent.py`) 與賽後 1 對 1 訪談
- **實作檔案**：`runtime/simulation_runner.py`、`runtime/report_agent.py`、`api/main.py`、`api/routes_scripts.py`、`api/routes_simulation.py`、`api/routes_report.py`。
- **邊寫邊測驗收（`tests/integration/test_stage5_api_and_report.py`）**：
  1. 透過 `httpx` / `TestClient` 測試 `GET /api/simulation/{id}/run-status/detail` 增量輪詢與 `run_state.json` / `actions.jsonl` 相容輸出。
  2. **斷點續跑壓測**：在對局跑到第 2 輪中途強制停止行程，重啟後從 `game_sessions.runtime_state` 接續執行，驗證行動順序、`turn_direction`、子回合堆疊與 `batch_collector` 零失憶。
  3. 驗證 `user_enabled_options` 手動開關（未勾選 `auto_generate_final_report` 時終局不自動耗 Token；勾選或手動呼叫時正確還原 `system_locked` 真相並產出復盤報告）。
  4. 驗證賽後 1 對 1 訪談：喚醒指定角色 Agent 時能正確引述自身跨輪 `mind_notes_history` 與 `posts` 回答研究員提問。

### 第 6 站：React 前端整合 (`frontend-react/`)
- **實作檔案**：`ScriptUploadView.tsx`、`ValidationReportModal.tsx`、`RulebookModal.tsx`、`PlayerPersonaCard.tsx`、`DynamicBoardContainer.tsx`、`MindNotesCard.tsx`、`SimulationReportView.tsx`、`InteractionView.tsx`。
- **邊寫邊測驗收**：於瀏覽器實測端到端完整旅程——上傳原生說明書（如 `03_dead_stop_murder_mystery.md`）➔ 查看 4 層審查報告與勾選人數／選配功能 ➔ 啟動對局並透過 2~3 秒輪詢即時觀測分看板與心智筆記變化 ➔ 終局檢視復盤報告並與兇手進行賽後一對一訪談。
