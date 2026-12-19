# 主程式詳細架構全景與 5 站邊寫邊測開發計畫 (Implementation Roadmap)

> **當前狀態**：⏸️ **暫時擱置（待所有欄位規格與 `id` 流通鏈路定案後立即啟動）**  
> **架構依據**：[docs/FRD.md](file:///c:/Users/user/MiroFish/docs/FRD.md)、[docs/ARCHITECTURE.md](file:///c:/Users/user/MiroFish/docs/ARCHITECTURE.md)

---

## 一、 後端主程式 5 層模組架構全景 (Python)

```mermaid
flowchart TB
    subgraph L1["層 1：持久化與快照底座 (純 Python + SQLite)"]
        DB["db_manager.py<br/>管理單一 simulation.db 4 張表：<br/>① game_sessions (對局設定、工具清單與契約)<br/>② player_meta_personas (靜態人設、純文字個性、心智筆記與三態 turn_status)<br/>③ session_assets (四態能見度 system_only/private/public/others_only 統一帳本)<br/>④ posts (100% 純淨看板發言、悄悄話與系統公告)"]
        SYNC["profile_sync.py<br/>寫入事件驅動：僅實際異動 SQLite 資產後<br/>將表 ②+③ 合併覆寫 agent_profiles.json"]
    end

    subgraph L2["層 2：開局全 LLM 匯入與編排管線 (100% LLM Structured Output，嚴禁關鍵字)"]
        VAL["script_validator_and_refiner.py<br/>1. LLM 4 層審查 (不合規吐 missing_fields + required_modifications)<br/>2. 合規 ➔ LLM 一次性精修成標準 JSON (單一來源)<br/>3. LLM 語意判斷需掛載哪些 System Tools (enabled_tools)"]
        ORCH["board_orchestrator.py & player_persona_generator.py<br/>1. LLM 參考 4 大純互動看板 Few-Shot 執行功能單一分離造版<br/>2. 寫入 game_rulebook.json、session_assets (系統倉庫+牌桌+開局持有物)、<br/>   player_meta_personas (含初始看法)、task_score_board 題幹<br/>3. 僅於勾選 auto_fill_player_personality 時由 LLM 補齊留白純文字個性<br/>4. Python 確定性二次校驗 Gate (防遺漏/防 ID 衝突/防劇透)"]
    end

    subgraph L3["層 3：最高機制核心與 7 大工具箱 (確定性 Python 仲裁 + 按需 LLM)"]
        ENG["mechanism_engine.py<br/>1. 機制核心內建動態順序決定 (支援順/逆時針方向反轉；跳過 skip_round 並於跳過當下復原 active；eliminated 永久跳過)<br/>2. 合成精簡 turn_guidance (board_id、5 大基礎動作、special_notices 公布公共空間已知或未知物件)<br/>3. 循序 if 關卡驗證玩家草稿 JSON (違規 0 DB 寫入，退回重試)<br/>4. 審核全過 ➔ 單一 SQLite Transaction 原子提交<br/>5. 按需調用已掛載工具結算 ➔ 發布零洩密 System 公告<br/>6. 常駐統一勝負終止判定 (依規則中途立即停或等本輪結束停) 與死鎖補底"]
        TOOLS["system_tools/ (7 大按需外掛工具)<br/>🐍 numeric_calculator (數值/餘額/輪次倒數)<br/>🐍 random_engine (擲骰/洗牌/抽樣/平手隨機)<br/>🐍 batch_collector (暗中批次收集/同步結算/平手三輪收斂)<br/>🐍 state_mutator (資產狀態異動 + 順手覆寫 agent_profiles.json)<br/>🐍 sub_loop_controller (START_GROUP_SESSION 與被動插話堆疊)<br/>🐍 secret_vault_dispatcher (僅含對局可抽/發項目或答案核對時巡邏系統倉庫)<br/>🧠 semantic_evaluator (按需無狀態 LLM 自然語言判定)"]
    end

    subgraph L4["層 4：玩家思考執行器與對局主循環"]
        AGENT["agent_turn_runner.py<br/>組裝 4 大輸入塊 (規則書 + 公私分流 Profile + 分層三維標頭歷史 + 心智筆記與引導)<br/>➔ 呼叫玩家 LLM 執行 4 步驟思考 ➔ 回傳 agent_turn_output JSON 草稿"]
        LOOP["scripts/run_larp_simulation.py<br/>回合主循環：Phase 1 開場敲鐘 ➔ Phase 2 輪次循環 ➔ Phase 4 終局"]
    end

    subgraph L5["層 5：既有 MiroFish 外殼相容與終局復盤"]
        SHELL["simulation_runner.py (保留既有 API 與 2~3 秒 REST 輪詢相容)<br/>report_agent.py (查閱 session_assets 系統鎖定真相 + posts 全量歷史 + 心智筆記歷史)"]
    end

    L2 --> L1
    LOOP --> ENG
    ENG <--> TOOLS
    ENG <--> DB
    TOOLS --> SYNC
    ENG -->|"傳入 turn_guidance"| AGENT
    AGENT -->|"回傳記憶體草稿 JSON"| ENG
    SHELL --> LOOP
    DB -.-> SHELL
```

---

## 二、 5 站「邊寫、邊測、邊討論」垂直切片執行計畫

| 階段 | 對應開發模組 | 測試與驗收方式（寫完即測，討論確認再進下一站） |
| :--- | :--- | :--- |
| **第 1 站** | `db_manager.py` + `profile_sync.py` | 單元測試：驗證單一 `simulation.db` 4 張表建立、多局複合主鍵隔離、`agent_profiles.json` 寫入事件驅動覆寫與純公開空欄位省略。 |
| **第 2 站** | `script_validator_and_refiner.py` + `board_orchestrator.py` + `player_persona_generator.py` | 真實 LLM API 測試：跑埋雷劇本（驗證 4 層攔截報告）＋ 3 款跨類型劇本（社交推理、拍賣競標、解謎答題），核對 Structured Output 填欄準確率、工具掛載正確率與 Python 二次校驗閘門。 |
| **第 3 站** | `mechanism_engine.py` + `system_tools/` (7 大工具) | 壓力測試：模擬違規動作重試（嚴格斷言 0 DB 寫入）、重試達上限降級 `PASS`、`WHISPER` 自動補齊本人與 `System`、子回合白名單鎖定、餘額防透支、平手三輪收斂、多工具同動作疊加。 |
| **第 4 站** | `agent_turn_runner.py` + `scripts/run_larp_simulation.py` | 真實 LLM 實戰試跑：讓真實 LLM 完整跑完一整局 3~4 人短桌遊，檢視對話連貫性、心智筆記品質、有無長下文幻覺、以及第二條公理實際防輕信表現。 |
| **第 5 站** | 對接 `simulation_runner.py` + `report_agent.py` + React 前端 | 整合測試：驗證 2~3 秒 REST 輪詢同步、開局手動選配清單 (`user_enabled_options`)、第四階段終局復盤與第五階段賽後一對一訪談。 |
