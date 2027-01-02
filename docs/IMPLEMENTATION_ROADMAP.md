# 通用純文字桌遊多智能體模擬系統 — 白話架構詳解、開發實作方式與 6 站開發計畫 (`IMPLEMENTATION_ROADMAP`)

> **設計依據**：[`docs/FRD.md`](file:///c:/Users/user/MiroFish/docs/FRD.md)、[`docs/ARCHITECTURE.md`](file:///c:/Users/user/MiroFish/docs/ARCHITECTURE.md)、[`docs/AI_SCRIPT_GATEKEEPER_SPEC.md`](file:///c:/Users/user/MiroFish/docs/AI_SCRIPT_GATEKEEPER_SPEC.md)、[`docs/SCHEMA_REFERENCE.md`](file:///c:/Users/user/MiroFish/docs/SCHEMA_REFERENCE.md)  
> **原則**：舊版 MiroFish 僅作參考；以本核心系統為唯一出發點，從零打造乾淨的 **Python (FastAPI + SQLite + Pydantic) ＋ React** 架構。  
> **黃金測試基準**：[`tests/fixtures/golden_scripts/`](file:///c:/Users/user/MiroFish/tests/fixtures/golden_scripts/)（5 份純原生桌遊說明書 ＋ 1 份真實缺漏負面檔 ＋ 2 份邊界負面測資）。

---

## 一、 白話看懂整體架構：系統裡到底有哪 5 個「部門」？

把整個系統想像成一間**自動化桌遊模擬館**，裡面只有 **5 個分工清楚的部門**：

```mermaid
flowchart TD
    User(["👤 你（研究員 / 瀏覽器 React 網頁）"])

    subgraph Dept5["🖥️ 部門 5：服務櫃檯（FastAPI + Uvicorn）"]
        API["接收網頁指令：上傳劇本 / 開始 / 暫停 / 每 2.5 秒回報最新進度"]
    end

    subgraph Dept2["📋 部門 2：劇本審查員（匯入模組）"]
        Ingest["1. 讀說明書做 4 層檢查（缺東西就退回）<br/>2. 合格就整理成規則書、角色、看板與待抽物件庫"]
    end

    subgraph Dept3["⚖️ 部門 3：鐵面裁判（最高機制核心 + 7 種小工具）"]
        Judge["遊戲大腦（純 Python 程式，100% 照規則跑）：<br/>• 決定現在換誰行動<br/>• 整理本步「可以去哪個看板、做什麼動作」<br/>• 檢查玩家動作合不合法（不合法就退回重試）<br/>• 算分數、洗牌抽物件、結算、判誰贏了"]
    end

    subgraph Dept4["🎭 部門 4：玩家大腦接線員（Agent 思考與主循環）"]
        Agent["1. 只打包「該玩家有權看到的 4 份資料」送給 Gemini / Grok<br/>2. 拿回玩家的「心智筆記 + 想做的動作」交給鐵面裁判"]
    end

    subgraph Dept1["📦 部門 1：檔案室（SQLite 4 張表 + 2 個 JSON 檔）"]
        DB["記住整場遊戲的一切：<br/>• 4 張資料庫表（對局設定、玩家資料與筆記、物件帳本、貼文歷史）<br/>• 2 個 JSON 檔（規則書 game_rulebook.json、玩家快照 agent_profiles.json）"]
    end

    User <-->|"HTTP / JSON"| API
    API -->|"① 上傳說明書"| Ingest
    Ingest -->|"整理好存進去"| DB
    API -->|"② 按開始遊戲"| Agent
    Agent <-->|"問：換誰？能做什麼？<br/>交：玩家想做的動作"| Judge
    Judge <-->|"查帳、寫貼文、存進度"| DB
    Agent -->|"只讀規則書/快照/可見貼文<br/>（禁止直查物件資料庫）"| DB
    API -->|"③ 每 2.5 秒讀最新貼文回傳給網頁"| DB
```

---

## 二、 完整開發清單：開發什麼、怎麼開發、怎麼實現？

### 📦 部門 1：檔案室（資料契約 ＋ SQLite 4 表 45 欄 ＋ JSON 快照）
- `backend/app/boardgame/schemas/*.py`：以 **Pydantic v2** 定義 6 大結構、審查報告與規則契約，一份定義同時約束 LLM Structured Output 與 API 驗證。
- `backend/app/boardgame/storage/db_manager.py`：以 Python 內建 **`sqlite3`** 建立 4 張表（開啟 `WAL` 模式避免讀寫互鎖），提供單一 Transaction 上下文確保原子提交。
- `backend/app/boardgame/storage/session_asset_service.py`：管理 `session_assets`（僅裁判可呼叫），寫入異動成功後順手呼叫 `sync_profiles_json()` 濾除系統管理鍵並覆寫 `agent_profiles.json`（純聊天 0 查詢、0 寫檔）。
- `backend/app/boardgame/storage/post_service.py` & `mind_notes_service.py`：實作 `visible_to` 過濾、`last_read_post_id` 已讀／未讀切分、零 LLM `SYSTEM_NOTICE` 模板寫入，以及 `mind_notes` / `mind_notes_history` 持久化。

### 📋 部門 2：劇本審查員（雙供應商 AI ＋ 4 層審查 ＋ Python 7 道閘門 ＋ 造版落庫）
- `backend/app/boardgame/llm_client.py`：統一封裝雙供應商（`gemini` 走 `google-genai` `vertexai=True`、`grok` 走 `openai` SDK，由 `.env` `LLM_PROVIDER` 一鍵切換），搭配 `tenacity` 指數退避重試與並發上限開關。
- `backend/app/boardgame/ingestion/script_validator_and_refiner.py`：以 LLM Structured Output 執行 4 層審查（產出 `ValidationReport`）與合規單一來源精修（產出 `IngestedGameBundle`）。
- `backend/app/boardgame/ingestion/post_llm_gate.py`：純 Python 7 道二次校驗閘門（先洗亂再強制配發無語意編號 `item_001`...、驗證白名單與防劇透、固定寫死注入 3 條公理）。
- `backend/app/boardgame/ingestion/board_orchestrator.py` & `player_persona_generator.py`：單一 Transaction 原子落庫 4 表 2 檔（絕不發開局敲鐘雜訊），僅勾選 `auto_fill_player_personality` 時補齊純文字個性。

### ⚖️ 部門 3：鐵面裁判（最高機制核心 ＋ 7 個按需小工具）
- `backend/app/boardgame/engine/system_tools/`：7 個按 `enabled_tools` 掛載之模組（6 個純 Python 0 Token 工具 ＋ 1 個按需無狀態 `semantic_evaluator`）。
- `backend/app/boardgame/engine/mechanism_engine.py`：實作動態順序決定（含 `turn_direction`、`skip_round` 當下復原、`eliminated` 永久休眠）、`turn_guidance` 合成（依「不累積歷史」組裝 `special_notices`）、記憶體 `working_ledger` 事前 3 道 `if` 關卡（區分系統硬性違規重試 vs 規則內犯規放行）、原子提交、事後按需結算與常駐原則 5 統一勝負終止。

### 🎭 部門 4：玩家大腦接線員（4 大輸入 ＋ 主循環 ＋ 復盤與訪談）
- `backend/app/boardgame/runtime/agent_turn_runner.py`：嚴格不匯入物件資料庫服務；組裝 4 大輸入（固定將不變前綴置頂利於 Prompt Caching、對本人遮罩 `others_only_holdings`、尾端放 `turn_guidance`），強制回傳 `agent_turn_output` JSON。
- `backend/app/boardgame/runtime/simulation_runner.py` & `backend/scripts/run_larp_simulation.py`：非同步回合制主循環，支援違規重試上限 2 次，以及透過 `game_sessions.runtime_state` 暫停／重啟斷點續跑。
- `backend/app/boardgame/runtime/report_agent.py`：終局依 `user_enabled_options` 或手動觸發產出復盤報告（讀取 `system_locked` 真相、全量 `posts`、`mind_notes_history`），並提供賽後一對一第一人稱訪談。

### 🖥️ 部門 5：服務櫃檯與展示網頁（FastAPI ＋ React）
- `backend/app/boardgame/api/`：`main.py`、`routes_scripts.py`、`routes_simulation.py`、`routes_report.py`（FastAPI + Uvicorn）。
- `frontend-react/`：React + TypeScript + Vite + Tailwind + React Query（每 2.5 秒輪詢）＋ 8 大介面元件。

---

## 三、 6 站「邊寫邊測」順序與每站理由

1. **第 1 站（檔案室：`schemas/` + `storage/`）**：先定死資料規格與隔離安全鎖，0 Token 單元測試驗收 45 欄、多局 0 衝突、盲持遮罩與 0 寫檔。
2. **第 2 站（劇本審查員：`llm_client` + `ingestion/`）**：先確認 5 份真實黃金說明書能自動合規落庫且 3 份負面埋雷劇本 100% 被擋下，後面的裁判才有真實資料跑。
3. **第 3 站（鐵面裁判：`engine/` + 7 大工具）**：**刻意先用假玩家（Mock）跑 5 款黃金劇本極端規則**，把「程式邏輯 Bug」跟「AI 表現問題」完全切開，0 Token 磨到裁判 100% 穩固。
4. **第 4 站（真 AI 玩家與主循環：`agent_turn_runner` + `run_larp_simulation`）**：在裁判 100% 可靠的前提下接上真 AI 實戰 3 款異質桌遊（Hanabi / 雪夜特快車 / 秘密希特勒），專心驗證思考品質與防幻覺。
5. **第 5 站（FastAPI 服務櫃檯 ＋ 斷點續跑 ＋ 復盤訪談）**：包成 REST API，實測非同步背景執行、2.5 秒輪詢不卡頓、強制中斷後靠 `runtime_state` 斷點續跑，以及復盤與訪談品質。
6. **第 6 站（React 前端 `frontend-react/`）**：等後端 API 與欄位 100% 定案不變動後，最後一次到位完成 8 大視覺化元件並做瀏覽器端到端驗收。

---

## 四、 核心套件清單

- **後端 Python (`backend/.venv`, Python 3.11.9)**：`sqlite3` / `random`（內建）、`pydantic>=2.10`、`fastapi>=0.115`、`uvicorn[standard]>=0.32`、`google-genai>=1.0`（Gemini Vertex AI Express）、`openai>=1.50`（保留 Grok）、`tenacity>=9.0`、`python-dotenv`、`PyMuPDF`、`pytest`、`pytest-asyncio`、`httpx`。（新核心零引入 Zep / OASIS / Camel-AI）
- **前端 React (`frontend-react/`, Node v24.12)**：`react`、`react-dom`、`typescript`、`vite`、`tailwindcss`、`lucide-react`、`@tanstack/react-query`、`axios`、`react-markdown`、`remark-gfm`。
