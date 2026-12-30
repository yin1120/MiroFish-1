# 通用桌遊與多智能體博弈模擬系統 (Generic Board Game & Multi-Agent Simulation System)

# 系統架構設計書 (System Architecture Document)

---

## 1. 系統總體架構概觀：純機制核心直接驅動體系 (System Architecture Overview)

```mermaid
graph TB
    subgraph Input_Sources["【系統輸入源與前置 AI 4 層預審精修層 (AI Gatekeeper & Refinement)】"]
        direction TB
        Raw_Script["1. 使用者上傳原始劇本檔案 (script.md)"]
        AI_Gatekeeper["2. 匯入前置 AI 4 層合規審查與自動精修器 (script_validator_and_refiner.py)<br/>• 依【7 大功能反推條件表】檢驗：必填完整性 / 跨板塊引用防漏寫 / 攔截場地地圖移動 / 公私防劇透<br/>• 不合規 ➔ 阻斷匯入並輸出 missing_fields 與 required_modifications 修改清單<br/>• 合規 ➔ 去蕪存菁精修並依劇本實際需求自動掛載本局所需之 System Tools (enabled_tools)"]
        Board_Lib["3. 後端 4 大經典純互動看板參考能力庫 (Canonical Reference Archetypes — Few-Shot 範本)<br/>(落實功能單一分離原則；全場僅討論板預設開放 WHISPER 與按需開放 START_GROUP_SESSION)"]
        Raw_Script --> AI_Gatekeeper
    end

    subgraph Supreme_Mechanism_Core["【最高權限遊戲機制核心 (The Arbiter Mechanism Engine / System)】"]
        direction TB
        Contract_Orchestrator["本局契約與功能單一分離造版編排器 (board_orchestrator.py)<br/>- 讀取精煉後劇本，驅動【LLM 功能與屬性聯合造版】：<br/>  • 嚴格區分功能看板（僅討論板預設開放 WHISPER 與按需開放 START_GROUP_SESSION；其他公開功能板一律不含 WHISPER）<br/>  • 系統倉庫與公共空間物件統一歸入 session_assets"]

        State_Machine["全局狀態機、動態順序決定、精簡引導包合成與最高仲裁守門員 (mechanism_engine.py)<br/>- 【機制內建動態順序決定】：直接依劇本規則與行動方向 (支援順/逆時針反轉、子回合堆疊、被動插話) 決定下一位行動者；跳過 skip_round(當下復原) 與 eliminated(永久休眠)<br/>- 【行動前直接合成精簡引導包 (turn_guidance)】：依「不累積歷史」原則以 special_notices 傳遞當下一次性指令與公共空間動態物件即時快照<br/>- 【循序 if 關卡審查 + 常駐統一勝負終止與死鎖檢查】：驗證 board_id、action_type 與 action_payload<br/>- 【零 LLM 確定性系統歷史事件 (System)】：依「需要累積歷史與追蹤已讀」原則寫入 posts (SYSTEM_NOTICE)，絕無開局敲鐘或無意義收件回執"]

        Tools_Box["按需掛載之 7 大本質通用系統工具箱 (System Tools Registry — enabled_tools)<br/>• ① numeric_calculator (Python：數值加減、餘額比對、輪次/冷卻/會談計數)<br/>• ② random_engine (Python random：隨機數產生、順序洗亂、無放回抽樣、隨機裁決)<br/>• ③ batch_collector (Python：暗中/同步批次收集、統一結算與劇本優先/預設三輪平手收斂)<br/>• ④ state_mutator (Python：session_assets 原子異動 + 順手覆寫 agent_profiles.json)<br/>• ⑤ sub_loop_controller (Python：START_GROUP_SESSION 多人會談與被動插話之主線堆疊控制)<br/>• ⑥ secret_vault_dispatcher (Python：僅於系統隱藏物件庫含對局中可抽/發物件或題庫答案核對時巡邏；純終局真相 0 巡邏)<br/>• ⑦ semantic_evaluator (按需 LLM：僅劇本需理解玩家自然語言時才掛載，可與 Python 工具疊加)"]
    end

    subgraph Data_Storage_Layer["【雙檔案 ＋ SQLite 4 張核心表儲存層 (Dual-File + 4-Table Storage Layer)】"]
        direction LR
        Rulebook_Store["單一精煉規則書 (game_rulebook.json)<br/>- 含固定萬用強硬三公理(信System/預設高度懷疑並依Profile利害關係彈性應對/獲勝導向)、世界觀、流程、全場規則與全局勝負條件<br/>- 機制核心與所有玩家讀取完全同一份"]

        Profile_Store["公私對稱動態角色檔 (agent_profiles.json & player_meta_personas)<br/>- 含純文字公開個性、結構對稱之 public_profile / private_profile 與選填 others_only_holdings<br/>- 僅匯出玩家名下物件，與系統／公共空間層零重疊"]

        Board_Posts_Store["純淨看板完整歷史表 (posts)<br/>- 100% 純粹保存玩家 5 大行動貼文 (含 visible_to 悄悄話) 與零 LLM 系統客觀歷史事件 (SYSTEM_NOTICE)，不混裝物件與真相、無開局敲鐘或收件回執雜訊"]

        Unified_Asset_Store["統一物件與系統帳本 (session_assets — 兩大歸屬層)<br/>• 系統/公共空間層 (owners=['System'])：公共空間物件(公開 public 或未知內容 system_only ➔ 公布於 special_notices) / 非公共不知情資料(system_only ➔ 靜默存檔不提示)<br/>• 玩家持有層 (owners含Player_X)：public / private / others_only ➔ 投影至 agent_profiles.json"]
    end

    subgraph Communication_Layer["【通訊與功能分離動態看板中心 (Communication & Single-Purpose Channels)】"]
        direction TB
        Polling_API["REST 增量輪詢 API (/api/simulation/{id}/run-status/detail)<br/>- 前端每 2~3 秒定時拉取最新動作；所有互動直接原子寫入 SQLite posts 表"]
    end

    subgraph Agent_Mind["【Agent 單次 Prompt 極致精簡 4 大輸入與 4 步驟決策閉環 (Step 0 ~ Step 3)】"]
        direction TB
        Inputs["單次 Prompt 4 大輸入（同視窗一次載入，零重複）：<br/>① game_rulebook.json（單一精煉規則與公理）<br/>② agent_profiles.json（本人完整公開+私人層 ＋ 他人公開層與遊玩個性，含最新同步持有物與數值）<br/>③ 可見看板完整歷史（以 last_read_post_id 分為過往已讀歷史區 vs 🔥本輪最新未讀動態區，精簡三維標頭）<br/>④ 上一輪純主觀心智筆記 ＋ 機制核心整理之精簡行動引導包 (turn_guidance)"]

        Reasoning["Step 0~Step 2 零重複思考：<br/>• Step 0 對焦規則、Profile 與 turn_guidance<br/>• Step 1 掃描完整可見看板歷史 ➔ 產出純主觀心智筆記區塊 A (每輪重點/上輪改變/各玩家純文字看法)<br/>• Step 2 結合 Profile 最新狀態與區塊 A ➔ 產出區塊 B (獲勝差距/plan_verdict/本輪策略與 IF/ELSE)"]

        Output_JSON["Step 3 輸出極簡標準 JSON (agent_turn_output)：<br/>• mind_notes (區塊 A + 區塊 B)<br/>• actions: [{ board_id, action_type(5大基礎動作), content, action_payload }]"]

        Inputs --> Reasoning --> Output_JSON
    end

    %% 連線交互
    AI_Gatekeeper --> Rulebook_Store
    AI_Gatekeeper --> Profile_Store
    AI_Gatekeeper --> Unified_Asset_Store
    AI_Gatekeeper --> Board_Posts_Store
    AI_Gatekeeper --> Contract_Orchestrator
    Board_Lib -.-> Contract_Orchestrator

    Contract_Orchestrator --> State_Machine
    State_Machine <--> Tools_Box
    Rulebook_Store -.-> State_Machine
    Rulebook_Store -.-> Inputs
    Profile_Store -.->|"Step 0 公私分流載入"| Inputs
    Unified_Asset_Store -.->|"原則 2 審查與數值計算"| State_Machine
    Unified_Asset_Store -.->|"持有物與數值狀態即時同步"| Profile_Store
    Board_Posts_Store -.->|"分層可見看板完整歷史"| Inputs

    State_Machine -->|"機制動態決定下一位 + 傳入 turn_guidance"| Inputs
    Output_JSON -->|"提交標準 JSON"| State_Machine
    State_Machine --"違規 (附 rejection_feedback)"-->|"駁回重試"| Inputs
    State_Machine --"合法通過 / System 系統公告"--> Polling_API --> Board_Posts_Store
```

---

## 1.1 系統端到端總體運作流程圖 (End-to-End Operational Flow)

```mermaid
flowchart TD
    Start([0. 使用者上傳原始劇本 script.md]) --> GateCheck

    subgraph Phase0_Orchestrate["【匯入初始化：AI 4 層合規審查、自動精修與功能單一分離造版】"]
        direction TB
        GateCheck{"AI 4 層劇本合規審查（含 rules/phases/victory 6 大深層邏輯與 7 大功能條件表）：<br/>① 必填欄位(人數區間/選角鎖定/狀態機閉環/終止優先級) ② 跨板塊引用與細節物件表缺漏<br/>③ 攔截場地地圖與空間移動(放行自由喊價轉回合) ④ 防劇透檢查?"}
        RejectReport["阻斷匯入：輸出缺少清單 (missing_fields) 與修改建議 (required_modifications) 供修訂"]
        Refine["AI 自動去蕪存菁精修並分流寫入：<br/>1. 生成單一精煉規則書 game_rulebook.json (機制與玩家共讀)，並由 LLM 語意判斷掛載本局所需 System Tools (enabled_tools)<br/>2. 生成公私對稱 agent_profiles.json (純文字公開個性 + public_profile / private_profile + 選填 others_only_holdings) 並寫入 player_meta_personas<br/>3. 玩家開局持有物、系統待抽物件庫/隱藏真相/答案與公共空間物件，統一以無語意中性編號與通用 5 欄位寫入 session_assets<br/>4. 依【功能單一分離原則】參考 4 大純互動看板 Few-Shot 動態造版（僅討論板預設開放 WHISPER）"]

        GateCheck --"不合規"--> RejectReport
        GateCheck --"合規通過"--> Refine
    end

    Refine --> Phase1_InitBoards

    subgraph Phase1_InitBoards["【開局準備：功能分離看板掛載與題庫預置 (零開局敲鐘雜訊)】"]
        direction TB
        MountBoards["通訊層動態掛載契約看板群 (前端 REST 輪詢同步)；若劇本含題庫則僅於 task_score_board 預置題幹與分值，不發開局敲鐘公告"]
    end

    Phase1_InitBoards --> Phase2_TurnLoop

    subgraph Phase2_TurnLoop["【對局主循環：純機制核心驅動之輪次與博弈循環 (直接傳入精簡 turn_guidance ➔ 審查輸出 JSON)】"]
        direction TB
        DynamicOrder["機制核心動態決定下一位行動者（依劇本規則、順/逆時針方向與子回合堆疊）"]
        CheckPerm{"三態行動狀態審查 (turn_status)：<br/>該 Agent 是否為 skip_round (本輪略過) 或 eliminated (永久休眠)?"}
        SkipSleep["【跳過喚醒 (0 Token)】skip_round 實際跳過當下自動復原為 active / eliminated 永久休眠"]
        BuildGuidance["機制核心直接合成精簡行動引導包 (turn_guidance)：<br/>• current_round / current_phase / step_mode<br/>• available_boards (僅傳 board_id 與 5大基礎動作 allowed_actions)<br/>• special_notices / rejection_feedback"]

        AgentThink["單次 Prompt 4 大輸入 × 4 步驟零重複思考 (Step 0 ~ Step 3)：<br/>• 一次載入：game_rulebook.json + 對稱 agent_profiles.json(持有物皆帶id) + 分層可見看板完整歷史(標註 display_name [agent_id]) + 上輪心智筆記與 turn_guidance<br/>• Step 1 產出純主觀心智筆記區塊 A (round_key_notes / changes_since_last_round / views_on_each_player)<br/>• Step 2 結合 Profile 最新狀態與區塊 A 產出區塊 B (current_victory_gap / plan_verdict / selected_strategy / IF-ELSE)<br/>• Step 3 輸出極簡標準 JSON (暫存於記憶體，尚未寫入資料庫)"]

        subgraph Universal_Guardrails["【機制核心循序 if 關卡審查與先審核後原子提交管線 (Atomic Commit After Validation)】"]
            direction TB
            Inv1{"if ① 原則1：board_id 在 available_boards 且 action_type 在 allowed_actions 白名單內?"}
            Inv2{"if ② 原則2：以記憶體沙盒帳本累計檢核同輪 actions_list 之持有物歸屬、可用狀態、公共物件授權與數值餘額合計?"}
            Inv4{"if ③ 原則4：已完成本步規定之強制義務動作?"}
            BoardPublish["審核全過才一次性原子提交：寫入 posts + 覆寫 mind_notes 並追加 1 筆 history + 落庫 game_sessions.runtime_state + 更新 last_read_post_id 停留於本次玩家自身貼文 ID (不含事後 SYSTEM_NOTICE)；僅實際異動物件/數值時由 state_mutator / numeric_calculator 順手覆寫 agent_profiles.json"]
            Inv3{"if ④ 原則3 (全數依 enabled_tools 按需觸發，未掛載則跳過)：<br/>• semantic_evaluator (自然語言判定) / secret_vault_dispatcher (系統隱藏庫抽取與分發) / sub_loop_controller (多人會談與被動插話堆疊)"}
            Inv5{"if ⑤ 原則5 (統一終止判定)：達成劇本終止條件 ➔ 依規則立即中途停止或等本輪結束停止結算! elif 死鎖 ➔ 補底仲裁"}
            SubOrMain{"if step_mode == MULTI_STEP_GUIDED 且尚有下一步?<br/>➔ 系統回饋確認後控制權留給同位 Agent；else 輪轉下一位"}
            Inv1 --"符合"--> Inv2 --"符合"--> Inv4 --"符合"--> BoardPublish --> Inv3 --> Inv5 --> SubOrMain
        end

        RollbackAction["不符合系統硬性 if 關卡（格式/看板/白名單/歸屬/餘額）：<br/>直接丟棄記憶體草稿（資料庫 0 寫入，自然維持上一輪乾淨版本），寫入 rejection_feedback 退回重試 (最多 2 次)<br/>*註：若屬劇本明訂之「遊戲內可檢舉／即刻罰則犯規」，則放行提交至 Inv3 執行規則懲罰，不免費重試"]

        DynamicOrder --> CheckPerm
        CheckPerm --"skip_round / eliminated"--> SkipSleep
        CheckPerm --"active"--> BuildGuidance --> AgentThink --> Inv1
        Inv1 --"違規"--> RollbackAction -.-> AgentThink
        Inv2 --"違規"--> RollbackAction
        Inv4 --"未履職"--> RollbackAction
        SubOrMain --"尚有下一步"--> BuildGuidance
    end

    SkipSleep --> NextTurn([推進下一位 / 下一輪])
    SubOrMain --"本回合完成且未達獲勝"--> NextTurn
    NextTurn --> Phase2_TurnLoop
    Inv5 --"達標終止 (寫入 winners)"--> Phase4_Report([進入終局復盤報告與賽後一對一訪談])
```

---

## 2. 核心架構規格細節 (Core Architecture Specifications)

### 2.1 單一精煉規則書 (`game_rulebook.json`) 與統一物件帳本兩大歸屬層分工

1. **`game_rulebook.json`（所有欄位完整輸入給玩家，機制與玩家讀取同一份；由精修標準劇本原封不動分流，不含 `game_title` 與 `other_rules`）**：
   ```json
   {
     "core_axioms": [
       "系統機制 (System) 發布之官方公告、本規則書與角色 Profile 中標示之客觀資訊為 100% 絕對真實。",
       "默認場上所有其他玩家的言論皆不可輕信，極可能帶有策略性說謊、隱瞞、偽裝或誤導，你必須抱持強烈懷疑並對照看板歷史反覆查證言行矛盾；在以達成自身獲勝條件為最高前提下，你須綜合依據 agent_profiles.json 中可用的客觀資訊（雙方公開與私密背景、目標、遊玩個性、持有物與狀態）以及規則書，自主判斷每位玩家與你的利害關係，對不同對象彈性採取合作、利用、防備、施壓或欺騙等最有利之立場與應對方式，切勿無條件輕信任何人。",
       "你的一切思考與行動皆以達成你的獲勝目標為最高前提。"
     ],
     "world_view": "精煉後之世界觀與背景設定（選填，無則省略）",
     "phases": "精煉後之遊戲階段順序與切換規則",
     "rules": "精煉後之全場通用規則、行動規範、表態與多人會談規則、持有物與數值使用約束（劇本 (A) 7. other 中屬公開之特殊規則直接併入此欄）",
     "victory_conditions": "精煉後之全局獲勝門檻、終止條件與終止時機（達標當下立即中途停止，或等本輪結束再行停止結算）"
   }
   ```
2. **統一物件與系統帳本兩大歸屬層（全面歸入 `session_assets`，100% 跨桌遊通用）**：
   透過 `owners` 劃分兩大歸屬層並搭配 `visibility`，發放／揭露／棄置全部原地更新欄位，**免跨表搬家、0 重複 ID、與 `agent_profiles.json` 零重疊**；且**全系統物件 `id` 一律採無語意中性流水編號（`item_001`、`item_002`...，隨機物件庫發配編號前先以 `random_engine` 打亂順序）**，徹底杜絕從 `id` 字串或編號區間洩密：
   - **層級一：系統／公共空間層 (`owners = '["System"]'`，絕不進入 `agent_profiles.json`，玩家零資料庫存取權限)**：
     - **置於公共空間之物件（內容已公開 `visibility = 'public'`，或內容未知待揭露 `visibility = 'system_only'`）**：凡此刻仍處於場上公共區域、需要玩家當下參考或引用操作之動態物件（通用涵蓋公共可操作物件、蓋置項目、密封資訊、公共資源池、進度數值與**公開可查閱棄置區 `visibility = 'public', status = 'discarded'`**），統一存於本表並由機制於每回合即時組裝為「當下盤面快照」公布於 **`turn_guidance.special_notices`**（公開物件列出明文 `title` / 內容與中性 `asset_id`；未知內容物件屏蔽 `title` 與內容，僅公告存在、數量或中性 `asset_id`；物件離開公共空間即自然從快照消失。註：一次性揭露之事件或純文字線索本文則由零 LLM Python 模板寫入 `posts` `SYSTEM_NOTICE` 永久留存歷史，靠各玩家 `last_read_post_id` 獨立追蹤已讀／未讀，不重複貼進 `special_notices`）。
     - **非公共空間且全場皆不知情之純系統隱藏資料 (`visibility = 'system_only'`)**：存放未觸發待分發庫存（`status = 'in_vault'`）、終局真相與題庫標準答案（`status = 'system_locked'`）、不可查閱之暗棄置區（`status = 'discarded'`），以及全場無從察覺之系統內部暗記狀態；直接靜默存檔於本表，**不向玩家做任何提示**。
   - **層級二：玩家持有層 (`owners` 含 `Player_X`, `visibility = 'private' | 'public' | 'others_only'`)**：唯一會匯出至 `agent_profiles.json` 之層級，全數共用相同 5 核心欄位（`id`, `title`, `effect_or_content`, `status`, `payload`），`status` 精簡為 3 正交狀態：`'available'`（可用／進行中）｜`'cooldown'`（本輪已用／冷卻中）｜`'exhausted'`（永久消耗／已達成結案）。其中 `visibility = 'public'` 進 `public_profile.holdings_and_status`、`visibility = 'private'` 進 `private_profile.holdings_and_status`，而 **`visibility = 'others_only'`**（反向視野盲持物件）匯出至選填欄位 **`others_only_holdings`**（無則省略）——Step 0 直接讀取 `agent_profiles.json`（玩家零資料庫權限）組裝視圖時，對**其他玩家**完整明文保留，對**持有人本人**自動遮罩該區物件內容（僅保留 `id`、`status` 與盲持占位標示，隱藏 `title` / `effect_or_content` / `payload`），確保本人可憑 `asset_id` 合法操作且零劇透。

### 2.2 按需掛載之 7 大本質通用系統工具箱 (`System Tools`) 與手動選配清單 (`user_enabled_options`)

- **系統自動按需掛載之 7 大本質通用工具 (`game_sessions.enabled_tools`)**（未掛載 0 算力／0 掃描消耗；已掛載可於同一動作自由疊加併用；勝負終止與死鎖檢查屬機制主循環常駐核心，不列為外掛工具）：
  1. **`numeric_calculator`（Python — 通用數值與計數運算）**：統一負責一切數字加減乘除、餘額防透支、數值比大小、得分排行，以及輪次／冷卻／狀態持續／會談輪數倒數計數。
  2. **`random_engine`（Python `random` — 通用真隨機與抽樣）**：統一負責一切隨機數產生、順序洗亂、無放回抽取、隨機選位與平手第三輪真隨機裁決。
  3. **`batch_collector`（Python — 通用批次收集與同步結算）**：統一負責一切先暗中或同步收齊多人輸入後再一次統計／比大小；若劇本自訂平手規則則優先依劇本執行，未寫才套用預設三階段收斂，並以零 LLM Python 確定性模板發布零洩密 `SYSTEM_NOTICE` 結算紀錄。
  4. **`state_mutator`（Python — 通用結構化狀態異動與同步）**：採「寫入事件驅動 ＋ 讀取零比對」原則（不維護複雜記憶體快取、不每輪查表比對有無變動），統一負責一切資料庫持有物與玩家狀態欄位原子異動，並僅在實際 SQLite 寫入成功後於同函式結尾順手同步覆寫 `agent_profiles.json`（純聊天輪次對資產表 0 查詢、0 寫檔）。
  5. **`sub_loop_controller`（Python — 通用子回合與主線堆疊控制）**：統一負責暫停主線（壓入堆疊）切換進入 `START_GROUP_SESSION` 多人會談（私人屏蔽或公開指定）與被動響應插話，結束彈回主線。
  6. **`secret_vault_dispatcher`（Python — 通用系統倉庫對局中巡邏與分發）**：採「開局靜態存檔」與「對局中巡邏」解耦——僅當 `session_assets` 中系統倉庫內含「對局中可能抽取／發放之物件 (`status = 'in_vault'`)」或「需幕後核對之題庫標準答案」時才掛載巡邏；若僅存終局復盤真相 (`status = 'system_locked'`) 則靜態封存、不掛載本工具（對局 0 巡邏）。
  7. **`semantic_evaluator`（按需 LLM — `evaluate_semantic_rule`）**：統一負責一切必須理解「玩家自然語言內容」方能做出判斷之情形（可與上述 6 個 Python 工具自由疊加調用）。
- **人類研究員於前端手動勾選之選配清單 (`game_sessions.user_enabled_options`)**：包含 `"auto_fill_player_personality"`（是否呼叫 AI 補齊留白遊玩個性）與 `"auto_generate_final_report"`（是否於終局自動生成長篇復盤報告）。

### 2.3 公私對稱動態 `agent_profiles.json`、精簡 `turn_guidance` 與極簡輸出 JSON

1. **`agent_profiles.json` 範例結構**（由靜態表 `player_meta_personas` ＋ 動態表 `session_assets` 玩家名下紀錄合併產出，絕不與 `owners = ["System"]` 系統／公共空間層重疊；玩家僅讀取本 JSON 檔、零資料庫存取權限；`playstyle_persona` 留白且未勾選補齊時直接省略；純公開桌遊若本人 `private_profile` 三欄全空，組裝 Step 0 Prompt 時省略以省 Token；若含 `visibility = 'others_only'` 物件則獨立匯出至選填欄位 **`others_only_holdings`**［無則省略］，Step 0 組裝給他人時明文保留、組裝給本人時自動遮罩僅留 `id` 與 `status`；導出 `payload` 時自動濾除系統內部管理鍵 `supply_mode` / `dispatch_rule` / `group` / `template_id` / `task_id` / `in_public_space`，空則省略 `payload`）：
   ```json
   {
     "agent_id": "Player_1",
     "display_name": "1號玩家 (艾倫)",
     "playstyle_persona": "好勝心強、善於從細節推敲局勢，傾向主動釋出試探訊號並保持警覺。（全場公開；留白且未勾選補齊時省略）",
     "public_profile": {
       "background": "公開角色背景、表面人際關係與初始公開狀態（開局靜態鎖死）",
       "objectives": "公開可見之初始目標（開局靜態鎖死）",
       "holdings_and_status": [
         { "id": "item_001", "title": "公開資源點數", "effect_or_content": "用於支付與資源競爭的公開通用數值", "status": "available", "payload": { "amount": 100, "unit": "points" } },
         { "id": "item_002", "title": "已公開之持有物Y", "effect_or_content": "已公開展示於檯面作為立場佐證", "status": "available" }
       ]
     },
     "private_profile": {
       "background": "個人隱藏身分、私密背景或開局專屬視野情報（開局靜態鎖死，僅本人可見）",
       "objectives": "個人專屬私密初始獲勝目標（開局靜態鎖死，僅本人可見）",
       "holdings_and_status": [
         { "id": "item_003", "title": "特殊行動能力A", "effect_or_content": "於個人私人看板發動，可查驗任一名其他玩家之真實狀態（單次消耗）", "status": "available" },
         { "id": "item_004", "title": "雙倍加分能力B", "effect_or_content": "使本輪答題得分加倍（第1輪已消耗）", "status": "exhausted" },
         { "id": "item_005", "title": "第2輪解鎖之機密情報", "effect_or_content": "系統私下分發之新資訊內容本文", "status": "available" }
       ]
     },
     "others_only_holdings": [
       { "id": "item_006", "title": "反向盲持物件（僅有 others_only 物件時出現，無則省略此欄；給他人看明文，給本人看自動遮罩為 id/status/【未知物件】）", "effect_or_content": "依規則由其他玩家辨識之反向視野物件", "status": "available" }
     ]
   }
   ```

2. **精簡輸入 `turn_guidance` 與極簡輸出 `agent_turn_output` 範例**：
   - **機制核心直接傳入之 `turn_guidance`（所有置於公共空間之物件無論內容已知或未知一律公布於 `special_notices`；非公共且全場不知情之系統資料不提示）**：
     ```json
     {
       "current_round": 2,
       "current_phase": "自由交流與暗中行動階段",
       "step_mode": "SINGLE_TURN_COMPLETE",
       "available_boards": [
         {
           "board_id": "public_stream",
           "allowed_actions": ["POST", "WHISPER", "START_GROUP_SESSION", "PASS"]
         },
         {
           "board_id": "private_Player_1",
           "allowed_actions": ["USE_HOLDING", "POST"]
         }
       ],
       "special_notices": "本階段強制須於 public_stream 執行 POST / WHISPER / PASS；此外可自由選擇在 private_Player_1 執行 USE_HOLDING（合法對象 agent_id 限定為 [Player_2, Player_3, Player_4]）。"
     }
     ```
   - **玩家輸出之極簡標準 JSON (`agent_turn_output` — 機器比對欄位統一填 `board_id`、`agent_id` 與 `asset_id` / `asset_ids`)**：
     ```json
     {
       "mind_notes": {
         "block_a_subjective_notes_and_views": {
           "round_key_notes": "第1輪系統結算達成初步推進，3號與5號立場異常一致；第2輪系統公布了新的環境限制條件。",
           "changes_since_last_round": "上一輪我原本與2號在私人屏蔽會談達成合作，但本輪最新動態中2號卻在公開討論轉向附和4號，局勢轉為必須主動爭取3號或5號支持的關鍵期。",
           "views_on_each_player": {
             "Player_2": "2號(貝拉)在第1輪私人屏蔽會談(Post#2)曾向我承諾合作，但在第2輪公開討論(Post#8)卻改口附和4號，言行前後矛盾。目前對他轉為防備並停止透露私密資訊。",
             "Player_3": "3號(克里斯)連續兩輪保持低調觀望，尚未暴露明顯破綻，可作為下一輪試探與爭取的對象。",
             "Player_4": "4號(戴安娜)是場上最積極帶動風向的人，已成功拉攏2號，是阻礙我獲勝的主要對手。"
           }
         },
         "block_b_adaptive_victory_plan": {
           "current_victory_gap": "對照 Profile 中的目標與剩餘持有物，經過上一輪2號倒戈的局勢改變後，我目前還欠缺關鍵的一輪協作推進與至少一名盟友支持。",
           "plan_verdict": "ABORT_AND_RE_SIMULATE",
           "selected_strategy": "原定與2號聯手的計畫作廢重擬。結合我目前 Profile 仍保有的【特殊行動能力A (item_003)】，於公開討論冷靜點出4號提案的風險以吸引3號與5號注意，同時在個人私人看板暗中發動能力驗證4號。",
           "current_action_and_if_else_outlook": "本回合執行主討論板發言與私人看板發動能力；IF 下一輪3號或5號響應質疑則順勢結盟；ELSE IF 他們依然倒向4號，下一輪改採單點突破策略。"
         }
       },
       "actions": [
         {
           "board_id": "private_Player_1",
           "action_type": "USE_HOLDING",
           "content": "發動【特殊行動能力A】，查驗 4 號玩家狀態。",
           "action_payload": { "asset_id": "item_003", "target": "Player_4" }
         },
         {
           "board_id": "public_stream",
           "action_type": "POST",
           "content": "各位先冷靜一下，剛才 4 號提出的方案雖然聽起來順利，但仔細對照規則似乎存在很大風險，3號跟5號怎麼看？"
         }
       ]
     }
     ```

---

## 3. 資料結構規範 (Data Schemas)

系統採用 SQLite 作為後端推演資料庫 (`simulation.db`)，搭配每局自動合成的 **`game_rulebook.json`** 與 **`agent_profiles.json`**，全域維持最純粹、100% 通用之 **4 張核心資料表**：

### 3.1 統一物件、公共空間與系統倉庫帳本表 Schema (session_assets)

*(儲存邊界明確定義：本表僅由機制核心 Python 讀寫，玩家零資料庫直接存取權限；以 `owners` 劃分兩大歸屬層且零重疊——① **系統／公共空間層 (`owners='["System"]'`)**：置於公共空間之物件無論內容公開 `visibility='public'` 或未知待揭露 `visibility='system_only'` 皆公布於 `turn_guidance.special_notices`（未知者僅公告存在與 `asset_id`，不洩漏內容）；不在公共空間且全場不知情之系統資料 `visibility='system_only'` 則靜默存檔不做提示；② **玩家持有層 (`owners` 含玩家 ID)**：匯出至 `agent_profiles.json`，支援 `public`、`private` 與 `others_only`（對他人公開、對本人遮罩僅留 `id` 與 `status`）)*

```sql
CREATE TABLE IF NOT EXISTS session_assets (
    session_id TEXT NOT NULL,                -- 所屬模擬對局 ID
    id TEXT NOT NULL,                        -- 物件唯一無語意中性流水識別碼 (如 "item_001"、"item_002"，隨機物件庫先打亂再配號，嚴禁將顏色/數值/秘密編入 id)
    owners TEXT NOT NULL,                    -- 持有者 JSON 陣列 ('["System"]' 代表系統/公共空間層 | '["Player_1"]' | '["Player_1","Player_2"]')
    title TEXT NOT NULL,                     -- 名稱 (僅機制可查表；對未知或盲持持有人本人時自動屏蔽或替換，絕不外洩)
    effect_or_content TEXT NOT NULL,         -- 功能、用途、使用效果，或情報／真相／標準答案本文
    visibility TEXT DEFAULT 'private',       -- 'system_only' (僅系統可見：公共空間未知物件或非公共隱藏資料) | 'private' (僅持有人見) | 'public' (公共空間已知物件/公開棄置堆或玩家公開持有) | 'others_only' (僅他人見，進 others_only_holdings，本人見遮罩+id)
    status TEXT DEFAULT 'available',         -- 玩家/公共態：'available' | 'cooldown' | 'exhausted'；系統/棄置態：'in_vault' | 'system_locked' | 'discarded' (搭配 public=公開棄置堆 / system_only=暗棄置堆)
    payload TEXT DEFAULT '{}',               -- 通用結構化屬性 JSON (放數值 amount、狀態屬性、in_public_space、冷卻、supply_mode/group/dispatch_rule；空則於 Profile 省略)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (session_id, id)             -- 複合主鍵：確保同一份 simulation.db 跑多場同劇本對局時，同名物件 ID 互不衝突
);
```

### 3.2 純淨看板完整歷史表 Schema (posts)

*(通用分界原則：以「**是否需要累積歷史紀錄並追蹤各玩家已讀狀態**」為唯一依據——凡須留存跨輪時間線歷史之玩家 5 大行動與零 LLM 客觀系統事件一律寫入本表；僅對當下這一步有效、不累積歷史之指引與公共空間即時盤面快照則走 `turn_guidance.special_notices`；無實質價值的純程序雜訊兩邊一律不寫。)*

```sql
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,    -- 嚴格遞增整數流水號 (post_id: 1, 2, 3...，供分層標示過往已讀歷史與本輪最新動態)
    session_id TEXT NOT NULL,                -- 所屬模擬對局 ID
    board_id TEXT NOT NULL,                  -- 所屬功能看板唯一代碼 (如 'public_stream' | 'public_card_board' | 'private_Player_1' | 'task_score_board')
    visible_to TEXT DEFAULT '["ALL"]',       -- 訊息層級可見權限過濾 JSON 陣列 ('["ALL"]' | 悄悄話/私人會談 '["Player_A", "Player_B", "System"]' | 個人私人板 '["Player_1", "System"]')
    author_id TEXT NOT NULL,                 -- 發布者 ID ("Player_1" 或 "System")
    author_display_name TEXT NOT NULL,       -- 發布者顯示稱謂 (與 display_name 對齊，系統事件為 "系統機制")
    action_type TEXT NOT NULL,               -- 5 大通用基礎動作與零 LLM 客觀系統歷史事件 ('POST' | 'WHISPER' | 'USE_HOLDING' | 'START_GROUP_SESSION' | 'PASS' | 'SYSTEM_NOTICE'；嚴禁寫入開局敲鐘或無意義收件回執)
    content TEXT NOT NULL,                   -- 貼文內文 / 宣告 / 系統結算公告
    action_payload TEXT DEFAULT '{}',        -- 與玩家輸出 actions[].action_payload 100% 同名同步之結構化參數 JSON
    round_number INTEGER DEFAULT 1,          -- 發生之輪次
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.3 對局狀態與機制契約表 Schema (game_sessions)

```sql
CREATE TABLE IF NOT EXISTS game_sessions (
    id TEXT PRIMARY KEY,                     -- 對局唯一識別碼
    script_name TEXT NOT NULL,               -- 載入之劇本名稱 (遊戲標題唯一存於此處與原劇本，不塞進 game_rulebook.json)
    current_phase TEXT NOT NULL,             -- 當前劇本內階段名稱 (與 turn_guidance.current_phase 100% 同名同值；無系統大階段欄位，執行狀態由外殼 run_state.json 與 winners 管理)
    current_round INTEGER DEFAULT 1,         -- 當前大輪次 (與 turn_guidance.current_round 100% 同名同值)
    active_boards TEXT NOT NULL,             -- 依功能單一分離原則動態造版之看板契約清單 JSON (以 board_id 唯一識別)
    rulebook_path TEXT NOT NULL,             -- 本局單一精煉規則書路徑 (game_rulebook.json，機制核心與所有玩家共讀同一份)
    enabled_tools TEXT DEFAULT '[]',         -- 系統自動按需掛載之 7 大 System Tools JSON 陣列 (未掛載工具 0 算力/0 掃描消耗)
    user_enabled_options TEXT DEFAULT '[]',  -- 前端研究員手動勾選之選配功能清單 JSON 陣列 (如 '["auto_fill_player_personality", "auto_generate_final_report"]')
    contract_rules TEXT NOT NULL,            -- 機器可讀之循序 if 審查、階段狀態機、動態順序與工具參數契約 JSON
    runtime_state TEXT DEFAULT '{}',         -- 引擎執行期斷點狀態 JSON (保存 current_turn_agent_id、turn_direction、sub_loop_stack、pending_batch_collector、step_context；隨原子提交落庫，重啟零失憶)
    winners TEXT DEFAULT '[]',               -- 獲勝者 JSON 陣列 (達勝負條件即寫入獲勝名單並結束結算)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.4 玩家靜態 Profile、純文字個性與純主觀心智筆記表 Schema (player_meta_personas)

```sql
CREATE TABLE IF NOT EXISTS player_meta_personas (
    session_id TEXT NOT NULL,                -- 所屬對局 ID
    agent_id TEXT NOT NULL,                  -- 玩家 Agent ID (如 "Player_1")
    display_name TEXT NOT NULL,              -- 扮演之角色顯示名稱 (與 agent_profiles.json.display_name 100% 同名)
    public_background TEXT NOT NULL,         -- 開局鎖死靜態欄位：劇本 (B) 公開角色設定與表面背景 (對應 public_profile.background)
    public_objectives TEXT DEFAULT '',       -- 開局鎖死靜態欄位：公開初始目標 (對應 public_profile.objectives)
    private_background TEXT DEFAULT '',      -- 開局鎖死靜態欄位：劇本 (C) 個人私密設定與開局專屬情報 (對應 private_profile.background，僅本人可見)
    private_objectives TEXT DEFAULT '',      -- 開局鎖死靜態欄位：個人私密初始獲勝目標 (對應 private_profile.objectives，僅本人可見)
    playstyle_persona TEXT DEFAULT '',       -- 手動輸入（或勾選 AI 補齊）之公開純文字遊玩個性 (與 agent_profiles.json.playstyle_persona 100% 同名；空字串於 Profile 省略)
    mind_notes TEXT DEFAULT '{}',            -- 審核通過後始更新之純文字雙區塊心智筆記 JSON (與玩家輸出 mind_notes 100% 同名)
    mind_notes_history TEXT DEFAULT '[]',    -- 跨輪次心智筆記歷史快照陣列 JSON (僅於審核通過原子提交時追加 1 筆，違規草稿不寫入)
    last_read_post_id INTEGER DEFAULT 0,     -- 已讀貼文分層游標 (審核通過原子提交後推進並停留於本次玩家自身貼文 ID，嚴格不含事後 SYSTEM_NOTICE)
    turn_status TEXT DEFAULT 'active',       -- 玩家三態行動狀態：'active' (正常可行動) | 'skip_round' (實際跳過一次當下自動重置回 'active'，或依劇本退出本局規則換局重置) | 'eliminated' (永久淘汰休眠，0 Token)
    PRIMARY KEY (session_id, agent_id)
);
```

---

## 4. 模組部署與技術對齊 (Component Mapping)

| 模組名稱 | 負責後端元件 (Python) | 負責前端元件 (React `*.tsx`) | 資料持久化與通訊方式 |
| :--- | :--- | :--- | :--- |
| **匯入前置 AI 4 層審查與精修** | `script_validator_and_refiner.py` (100% 採 LLM 結構化輸出執行 4 層審查、攔截場地地圖、精修劇本、勾選掛載 `enabled_tools` 並填入各資料結構，嚴禁關鍵字比對) | `ScriptUploadView.tsx` + `ValidationReportModal.tsx` | 產出 `game_rulebook.json`（不含 `game_title` 與 `other_rules`）、標準劇本結構與 `session_assets` 系統倉庫條目 |
| **最高機制核心與 7 大通用工具箱** | `mechanism_engine.py` + `system_tools/` (`numeric_calculator`, `random_engine`, `batch_collector`, `state_mutator`, `sub_loop_controller`, `secret_vault_dispatcher`, `semantic_evaluator` 按需掛載) | `GameEngineStatus.tsx` + 開局選配清單 (`user_enabled_options`) | 先審核後原子提交 + SQLite `game_sessions` (`contract_rules`, `runtime_state`, `enabled_tools`, `user_enabled_options`) + `game_rulebook.json` |
| **推演執行器與外殼** | `simulation_runner.py` (外殼相容)<br/>+ `scripts/run_larp_simulation.py` (專屬回合制核心) | `SimulationRunView.tsx` | `run_state.json` + `actions.jsonl` + SQLite `simulation.db` (4張萬用核心表) |
| **對稱 Profile 合成與個性生成** | `player_persona_generator.py` (生成公私對稱 `agent_profiles.json`，僅於 `user_enabled_options` 勾選 `auto_fill_player_personality` 時 AI 補齊留白純文字個性) | `PlayerPersonaCard.tsx` + `RulebookModal.tsx` | `agent_profiles.json` (合併快照) + SQLite `player_meta_personas` |
| **統一物件與系統兩大歸屬層帳本** | `session_asset_service.py` (僅機制核心可存取，玩家零資料庫權限；與 `state_mutator` / `numeric_calculator` 協同，依系統／公共空間層與玩家持有層管理物件，異動即時同步 `agent_profiles.json`，所有公共空間已知或未知內容物件皆公布於 `turn_guidance.special_notices`) | `PrivateAssetCard.tsx` (僅本人可見) | SQLite `session_assets` ⇄ `agent_profiles.json` + `turn_guidance.special_notices` |
| **純主觀雙區塊心智筆記** | `mind_notes_service.py` (儲存與歷史快照管理) | `MindNotesCard.tsx` | SQLite `player_meta_personas` (`mind_notes`, `mind_notes_history`) |
| **通訊與功能單一分離看板** | `board_orchestrator.py` (參考 4 大純互動範本造版，僅討論板預設開放 `WHISPER` + `visible_to` 權限過濾 + 完整歷史分層呈現) | `DynamicBoardContainer.tsx` | **原生定時輪詢 (每2~3秒拉取 detail)** + SQLite `posts` |
| **終局復盤與賽後訪談** | `report_agent.py` (查驗 `session_assets` 系統鎖定真相與 `posts` 全量歷史) + 賽後訪談路由 | `SimulationReportView.tsx` + `InteractionView.tsx` | Markdown 復盤報告 + 掛載 `game_rulebook.json`、`agent_profiles.json`、`posts` 完整歷史與 `mind_notes_history` 一對一訪談 |
