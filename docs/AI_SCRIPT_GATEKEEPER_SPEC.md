# AI 劇本匯入前置審查與自動標準化匯入規格書 (`AI Script Gatekeeper Specification`)

> **對應後端模組**：`backend/app/services/script_validator_and_refiner.py`  
> **對齊規格依據**：[FRD.md](file:///c:/Users/user/MiroFish/docs/FRD.md)、[ARCHITECTURE.md](file:///c:/Users/user/MiroFish/docs/ARCHITECTURE.md)、[SCHEMA_REFERENCE.md](file:///c:/Users/user/MiroFish/docs/SCHEMA_REFERENCE.md)、[script_template.md](file:///c:/Users/user/MiroFish/docs/script_template.md)  
> **最高設計鐵律**：所有語意審查、去蕪存菁精修、工具掛載判斷、動態造版與資料拆解填入，**100% 皆採用 LLM 結構化輸出（JSON Schema / Structured Output）語意理解完成，嚴禁使用脆弱的關鍵字或正則比對**；LLM 輸出後再經後端 **Python 確定性二次校驗閘門**檢查，通過後以單一原子交易直接匯入 SQLite 4 張核心表與 2 個 JSON 檔。

---

## 一、 匯入前審查到自動落庫全流程

```mermaid
flowchart TD
    Upload(["使用者上傳原始桌遊說明書或劇本檔<br/>(原生自然文本或 script_template.md 皆可)"]) --> L1L4

    subgraph LLM_Gate["【階段一：LLM Structured Output 4 層合規審查】"]
        direction TB
        L1L4["單次／分步 LLM 結構化審查：<br/>① 必填結構、人數／角色配置與 rules/phases/victory 6 大深層邏輯<br/>② 跨板塊引用防漏寫與有限／無限物件集合必要屬性硬性驗算<br/>③ 無場地地圖物理邊界與全桌遊通用公私歸屬防劇透檢查<br/>④ 7 大功能條件表全項核對"]
    end

    L1L4 --> Verdict{"審查結果 status"}

    Verdict --"REJECTED<br/>(不合規／缺明細／踩硬性限制)"--> RejectUI["阻斷匯入：<br/>回傳 missing_fields 與 required_modifications<br/>供使用者修訂重傳（嚴禁系統腦補缺漏物件明細）"]

    Verdict --"NEEDS_USER_SETUP<br/>(合規，但有待定開局人數／選角)"--> SetupUI["前端彈出開局確認面板 (setup_prompts)：<br/>• 人數區間選定實際人數 N<br/>• 具角色劇本：鎖死核心必備角色 ＋ 挑選選配角色池"]
    SetupUI --> Refine

    Verdict --"APPROVED<br/>(完全合規免補)"--> Refine

    subgraph LLM_Ingest["【階段二：單一來源精修與結構化分流產出】"]
        direction TB
        Refine["LLM 一次性輸出標準精修資料包 (IngestedGameBundle)：<br/>1. 去除冗言贅字之單一精修規則書 (game_rulebook.json)<br/>2. 語意判斷掛載本局所需 System Tools (enabled_tools)<br/>3. 參考 4 大純互動 Few-Shot 執行功能單一分離動態造版<br/>4. 拆解填入 players / session_assets / contract_rules / questions"]
    end

    Refine --> PyGate{"【階段三：Python 確定性二次校驗閘門】<br/>檢查欄位型別、無語意編號唯一性、白名單合法性、<br/>公私防劇透、系統鍵隔離與 runtime_state 初始化?"}

    PyGate --"結構錯誤"--> AutoRepair["自動附錯誤訊息要求 LLM 重產 1 次 (上限 2 次)"]
    AutoRepair --> PyGate
    PyGate --"100% 合法通過"--> CommitDB(["單一 SQLite Transaction 原子落庫：<br/>寫入 4 張核心表（不發開局敲鐘雜訊貼文）+ 生成 game_rulebook.json + 生成 agent_profiles.json"])
```

---

## 二、 AI 4 層合規審查詳細規則表

### 層級 ①：結構與必填欄位檢驗（含人數區間、選角鎖定 ＋ `rules` / `phases` / `victory` 6 大深層可執行邏輯審查）
| 檢驗項目 | 必／選填 | 審查通過準則 | 不合規／待確認處置 |
| :--- | :---: | :--- | :--- |
| **遊戲名稱 (`script_name`)** | 🔴 必填 | 具備明確名稱（僅存於原劇本與 `game_sessions.script_name`，**不放進 `game_rulebook.json`**）。 | 缺則列入 `missing_fields` ➔ `REJECTED`。 |
| **參賽人數 (`player_count`)** | 🔴 必填 | 固定人數 $N \ge 2$，或合法「人數區間」（如 `2~4 人`、`5~10 人`）。 | $<2$ 人或完全未寫 ➔ `REJECTED`；為人數區間 ➔ 標記 `NEEDS_USER_SETUP` 請使用者於開局選定實際人數 $N$。 |
| **角色配置 (`roster` / `(B)`)** | 🔴 必填 | • **無特定角色遊戲**：選定人數 $N$ 後系統直接生成 `Player_1..N`。<br/>• **固定人數具角色劇本**：`(B)` 須剛好對應 $N$ 位角色。<br/>• **人數區間具角色劇本**：須區分**影響全局之核心必備角色（鎖死強制保留）**與**可選角色池（開放使用者挑選補滿至 $N$ 人）**。 | 固定人數但角色名單人數不符 ➔ `REJECTED`；具角色區間 ➔ 於 `setup_prompts.role_selection` 列出鎖死清單與可選池供前端勾選。 |
| **核心規則 (`rules`) — 深層邏輯審查** | 🔴 必填 | 除基本玩法外，必須通過 2 項可執行性深審：<br/>• **動作邊界無歧義**：明訂私聊開關 (`allow_private_whisper`)、是否允許 `PASS`、公私結算邊界，以及區分「系統硬性違規（駁回重試）」vs「規則內可檢舉／即刻罰則犯規（放行受罰）」；<br/>• **極端邊界覆蓋**：明訂平手處理法則（若未寫則套用預設三輪收斂）與物件庫／資源耗盡之處置（如重洗棄置區或觸發終局）。 | 關鍵規則模糊導致引擎無法確定執行 ➔ `REJECTED` 並精準列出缺少項。 |
| **流程與階段 (`phases`) — 狀態機閉環深審** | 🔴 必填 | 必須通過 2 項狀態機可執行深審：<br/>• **狀態機閉環無死胡同**：具備明確起始階段 (`initial_phase`)，且**每一個階段皆有明確切換出口或終止點 (`__END__`)**，不可存在無法進入或無法離開的死階段；<br/>• **行動模式與步數明確**：每個階段指明執行模式（單線依序 `sequential`／同時暗中批次 `simultaneous_batch`／角色順序喚醒 `role_wakeup`／分步引導 `multi_step_guided`）與 `step_mode`。 | 出現無出口死胡同階段、懸空切換目標或無法判定階段行動順序 ➔ `REJECTED`。 |
| **獲勝與終止條件 (`victory`) — 優先級與歸屬深審** | 🔴 必填 | 必須通過 2 項終局可執行深審：<br/>• **終止時機與優先順序無衝突**：每條條件皆標註 `immediate`（中途立即停）或 `end_of_round`（輪末停止結算），**多條條件並存時必須具備不重複之 `priority` 順序**防同時觸發衝突；<br/>• **勝者歸屬範圍明確**：指明 `single`（單人）、`multi_tie`（平手並列）、`team_including_eliminated`（全陣營含已淘汰隊友）或 `coop_all`（全體合作共勝）。 | 無終止條件、未明訂時機或多重條件優先級衝突 ➔ `REJECTED`。 |
| **故事／題庫／秘密 (`story` / `questions` / `(C)`)** | 🟢 選填 | 純公開或無背景桌遊可完全留白；若填寫則進入層級 ② 引用檢驗。 | 留白 100% 合規。 |

---

### 層級 ②：跨板塊引用完整性與「有限／無限物件集合 × 必要屬性」硬性驗算
| 掃描類型 | 檢驗邏輯 | 處置方式 |
| :--- | :--- | :--- |
| **1. 正向引用掃描**<br/>*(規則提到 ➔ 清單漏寫)* | 掃描 `rules / phases / victory / other` 提及的所有功能元件（題庫答題、特定持有物／能力、公共物件、系統待解鎖庫），核對對應清單是否確實存在且數量足夠（例：規則寫「答對 5 題勝」但題庫不到 5 題）。 | 漏寫關鍵項目 ➔ 列入 `missing_fields` 攔截 (`REJECTED`)。 |
| **2. 所有有限與無限物件集合之必要執行屬性硬性驗算** | 凡規則運作須讀取物件之關鍵執行屬性（分類、數值、效果、觸發條件、消耗或能見度規則），AI 必須全面檢核以下兩類物件集合：<br/>• **有限物件集合**：逐項加總說明書明列之細項數量，核對是否 **100% 精確覆蓋宣告總數**且每件皆具備必要執行屬性。<br/>• **無限可重複供給物件集合**：核對是否明訂完整模板屬性（名稱、效果、數值範圍或變化規則、取得與消耗上限）。 | **嚴禁系統自行腦補或平均分配！** 凡有限集合明細覆蓋率不足、或無限集合缺乏完整模板定義 ➔ **立即攔截 (`REJECTED`) 並回報缺漏明細**，要求補齊後重傳。 |
| **3. 反向孤兒掃描**<br/>*(清單寫了 ➔ 規則沒寫怎麼用)* | 若 `(B)/(C)` 或系統清單定義了某持有物、能力或題庫，但 `rules / phases` 完全未說明使用時機、觸發方式或結算效果。 | 列入 `required_modifications` 要求補寫使用規則 (`REJECTED`)。 |
| **4. 執行子屬性掃描** | 檢查題庫是否漏寫標準答案、持有物是否漏寫持有人 (`owners`)／能見度／消耗方式（單次、冷卻、無限）、系統可發放項目是否漏寫供給方式或發放規則、是否漏寫「系統硬性違規 vs 規則內犯規罰則」。 | 缺關鍵執行屬性且無預設補底法則者 ➔ 列入 `required_modifications` (`REJECTED`)。 |

---

### 層級 ③：系統已知物理邊界與全桌遊通用之公私歸屬／防劇透硬性檢驗
| 檢驗類型 | 硬性限制（踩到直接 `REJECTED` 並給改寫建議） | 明文放行（嚴禁誤殺！） |
| :--- | :--- | :--- |
| **1. 純文字非空間物理邊界** | ❌ 依賴**場地地圖座標、空間移動、切換房間／換地點看線索**。<br/>❌ 依賴**即時限時搶答、反應速度競賽、實體動作、表情語氣或實體圖形辨識**。<br/>❌ 要求對局中途無限加開新看板，或多組人同時並行非回合制聊天。 | ✅ **純文字網格／編號展示陣列**（如 5×5 文字代號陣列，無任何空間移動規則）。<br/>✅ **純文字自由喊價／公開競標**（自動轉譯為「順時針輪流加價／Pass 之子回合，至連續無人加價即成交」）。 |
| **2. 全桌遊通用公私歸屬明確性與防劇透檢驗** | ❌ 誤將隱藏真相、未公開系統資訊或私密身分寫入公開區。<br/>❌ **凡屬於玩家個人、陣營或系統之任何資訊、狀態、持有物、能力或設定，未明確標示能見度歸屬（全場公開／僅本人或特定對象私密／僅他人可見／僅系統知曉）且可能涉及隱藏情報或劇透風險**（嚴禁 AI 自行猜測歸入公開層！）。 | 攔截並於 `required_modifications` 精確指明漏標歸屬或錯置之段落，要求作者補明能見度邊界。 |

---

### 層級 ④：7 大功能反推條件核對 ＋ 7 大 `System Tools` 語意掛載 ＋ 動態造版規則
1. **7 大核心功能必備條件核對**：逐一比對 [FRD.md 模組 1 附表](file:///c:/Users/user/MiroFish/docs/FRD.md#L74-L84)（① 基礎主循環與終止時機、② 非空間邊界、③ 多人會談結論聲明／表決方式、④ 持有物與數值規則、⑤ 暗中表態與公開邊界、⑥ 系統／公共空間層物件與答案、⑦ 三態行動狀態 `turn_status` 防死鎖）。
2. **7 大本質通用 `System Tools` 按需語意掛載準則（未命中即不掛載，0 算力消耗）**：
   - `numeric_calculator`：凡含任何加減乘除、資源點數／積分／生命值餘額比對、排行或輪次／冷卻／會談倒數計數時掛載。
   - `random_engine`：凡含隨機數產生、順序洗亂、無放回抽樣、隨機決定順序或可能觸發平手第三輪隨機裁決時掛載。
   - `batch_collector`：凡含同時暗中行動（同時提交數值、同時表決、同時暗中決策）待全員收齊統一結算時掛載。
   - `state_mutator`：凡含動態持有物增減／轉移／狀態切換 (`available / cooldown / exhausted / discarded`)、公共空間揭露 (`system_only ➔ public`) 或玩家狀態 (`turn_status`) 變更時掛載。
   - `sub_loop_controller`：凡含 `START_GROUP_SESSION` 多人會談、自由競標轉回合子回合，或被動插話響應（如質疑、反制）時掛載。
   - `secret_vault_dispatcher`：僅於系統隱藏物件庫含「對局中會抽取／發放之物件 (`status = 'in_vault'`)」或「需幕後核對之題庫標準答案」時掛載；若僅存終局復盤真相 (`status = 'system_locked'`) 則**不掛載（0 巡邏）**。
   - `semantic_evaluator`：僅於劇本存在「無法僅靠程式欄位比對、必須理解玩家自然語言內容」之判定規則（如自然語言提示合法性、開放式語意觸發條件、開放式任務評核）時掛載。
3. **功能單一分離動態造版準則（參考 4 大純互動 Few-Shot）**：
   - 依功能單一分離原則開立乾淨看板，嚴禁同一看板混雜聊天與技能／檯面操作；
   - 全場公開看板中**唯有主討論板 (`public_stream`)** 在「規則未明文禁止私聊」時預設開放 `WHISPER`，並在掛載 `sub_loop_controller` 且規則允許時開放 `START_GROUP_SESSION`；其他公開功能板一律不含 `WHISPER`。

---

## 三、 AI 審查與自動匯入完整 JSON Schema 規格

### 3.1 階段一輸出：`ValidationReport`（審查報告與開局確認契約）
```json
{
  "status": "APPROVED | NEEDS_USER_SETUP | REJECTED",
  "layer_checks": {
    "layer1_structure_and_scale": "PASS | WARN | FAIL",
    "layer2_cross_references": "PASS | FAIL",
    "layer3_boundaries_and_spoilers": "PASS | FAIL",
    "layer4_feature_completeness": "PASS | FAIL"
  },
  "missing_fields": [
    {
      "field_path": "(A) victory",
      "reason": "未說明遊戲終止條件與終止時機，將導致對局無限迴圈。"
    }
  ],
  "required_modifications": [
    {
      "layer": "layer2_cross_references",
      "location": "(A) story.hidden_pool",
      "issue": "規則宣告存在 70 件具關鍵執行屬性之有限物件，但說明書明細僅列出 0 件，覆蓋率不足 100%。",
      "suggestion": "請補齊全部 70 件物件之完整必要執行屬性明細後重新上傳（系統嚴禁自行腦補分配）。"
    },
    {
      "layer": "layer3_boundaries",
      "location": "(A) rules 第 3 段",
      "issue": "規則要求玩家移動至不同房間搜尋線索，違反本系統無場地地圖移動之物理限制。",
      "suggestion": "請改寫為純文字看板動作或依條件觸發系統分發對應物件。"
    }
  ],
  "setup_prompts": {
    "player_count_range": { "min": 3, "max": 10, "default": 5 },
    "role_selection": {
      "has_fixed_roles": true,
      "locked_core_roles": ["核心必備角色A", "核心必備角色B"],
      "optional_role_pool": ["可選角色C", "可選角色D", "可選角色E"],
      "selection_rule": "總選擇角色數須符合所選人數 N 與劇本配置規則"
    }
  },
  "applied_fallbacks": [
    "說明書未指定行動順序，系統將預設依玩家編號順時針行動。"
  ]
}
```

---

### 3.2 階段二輸出：`IngestedGameBundle`（單一來源精修並直接匯入 4 表 2 檔之完整規格）

> 通過審查（及使用者完成 `setup_prompts` 選定）後，LLM 一次性產出此標準 JSON，並由 Python 二次校驗後**原封不動分流寫入**：

| 頂層區塊 | 必填 | 直接寫入之目標資料庫表／JSON 檔案 | 核心子欄位規格 |
| :--- | :---: | :--- | :--- |
| **`session_config`** | 🔴 | 🗄️ **`game_sessions`** | `script_name`、`initial_phase`、`enabled_tools`（取自 7 大工具代號）、`active_boards`（每筆含 `board_id`, `lifecycle` [`PERMANENT`/`CYCLICAL`/`ONE_SHOT`], `scope` [`public`/`private_single`], `default_allowed_actions`）；`runtime_state` 由後端初始化為起始斷點 JSON |
| **`rulebook`** | 🔴 | 📄 **`game_rulebook.json`** | `world_view`（選填，無則省略）、`phases`、`rules`（已併入公開 `other` 特例）、`victory_conditions`（含終止時機）；*`core_axioms` 由後端固定寫死注入，不交由 LLM 改寫；絕不含 `game_title` 與 `other_rules`* |
| **`players`** | 🔴 | 🗄️ **`player_meta_personas`**<br/>📄 同步匯出 `agent_profiles.json` | 陣列（長度 $= N$），每筆含：`agent_id` (`Player_1..N`)、`display_name`、`public_background`、`public_objectives`、`private_background`、`private_objectives`、`playstyle_persona`（手動原文或空字串）、`initial_views_on_others`（Key 統一為對方 `agent_id`，直接預填進 `mind_notes` 區塊 A，不重複寫入背景） |
| **`session_assets`** | 🟢 | 🗄️ **`session_assets`**<br/>📄 玩家層同步匯出 `agent_profiles.json` | 陣列，每筆嚴格對齊 5 核心欄位＋歸屬與能見度：<br/>• `id`（由後端依**無語意中性流水編號** `item_001`... 統一配發；隨機物件庫配號前須先由 `random_engine` 洗亂順序）<br/>• `owners`（`["System"]` 或 `["Player_X", ...]`）<br/>• `title`、`effect_or_content`<br/>• `visibility`（系統／公共空間層：`public` 或 `system_only`；玩家持有層：`public` / `private` / `others_only`）<br/>• `status`（`available` / `cooldown` / `exhausted` / `in_vault` / `system_locked` / `discarded`）<br/>• `payload`（若屬公共空間且內容未知，標註 `in_public_space: true` 供機制公布存在於 `special_notices`；系統管理鍵如 `supply_mode` / `dispatch_rule` / `group` / `template_id` / `task_id` / `in_public_space` 於匯出 Profile 時由後端自動濾除） |
| **`questions_for_board`** | 🟢 | 🗄️ **`posts`** (`board_id = 'task_score_board'`) | 若劇本含題庫，僅放題幹與分值（`task_id`, `prompt`, `points`），以 `SYSTEM_NOTICE` 預置於 `task_score_board`；對應標準答案一律獨立存於上方 `session_assets` (`owners=["System"], visibility="system_only", status="system_locked"`, `payload.task_id` 精準配對)。**除此之外開局絕不寫入開局敲鐘雜訊貼文** |
| **`contract_rules`** | 🔴 | 🗄️ **`game_sessions.contract_rules`** | 供機制核心 Python 確定性執行之結構化規則契約：<br/>• `turn_order_rule`（起始順序、是否支援 `turn_direction` 反轉、子回合順序）<br/>• `phase_board_policies`（各階段哪些 `board_id` 開放哪些 5 大基礎動作、強制義務動作、`step_mode`）<br/>• `skip_round_reset_mode`（`"on_actual_skip"` 預設實際跳過一次即復原，或 `"on_hand_end"` 退出本局剩餘回合於換局復原）<br/>• `rule_level_penalties`（標註哪些行為屬「遊戲規則內可檢舉／即刻罰則犯規」，放行提交不免費重試）<br/>• `tie_breaker_rule`（劇本自訂平手規則優先；未寫才套用預設三階段收斂）<br/>• `termination_rule`（多條條件具不重複 `priority` ＋ 終止時機 `"immediate"` 或 `"end_of_round"` ＋ 勝者歸屬範圍） |

---

## 四、 Python 確定性二次校驗閘門 (`Deterministic Post-LLM Gate`)

在將 `IngestedGameBundle` 寫入資料庫前，後端 Python 必跑以下 7 道確定性程式碼檢查（任何一項失敗不寫入 DB，附精確錯誤退回 LLM 修正）：
1. **玩家數與 ID 完整性**：`len(players) == N >= 2`，所有 `agent_id` 唯一且格式一致；`initial_views_on_others` 的所有 Key 均為合法 `agent_id`。
2. **物件主鍵、無語意中性編號與歸屬合法性**：`session_assets` 內所有 `id` 唯一無重複、**一律為無語意中性流水編號（`item_001`、`item_002`...，隨機物件庫發配前須先由 `random_engine` 打亂順序，嚴禁將顏色／數值／秘密編入 `id`）**；`owners` 每個元素必為 `"System"` 或已存在之 `agent_id`；`owners == ["System"]` 時 `visibility` 僅允許 `"public"` 或 `"system_only"`；`owners` 含玩家時 `visibility` 僅允許 `"public"`、`"private"` 或 `"others_only"`。
3. **看板與動作白名單合規**：`active_boards` 內所有 `default_allowed_actions` 皆屬 5 大基礎動作；非 `public_stream` 之公開看板絕不含 `"WHISPER"` 或 `"START_GROUP_SESSION"`；未掛載 `sub_loop_controller` 時絕不含 `"START_GROUP_SESSION"`。
4. **規則書純淨檢查**：`rulebook` 必含 `phases / rules / victory_conditions`，絕不含 `game_title / other_rules`，且由 Python 固定寫死注入三條 `core_axioms`。
5. **公私防劇透檢查**：若 `questions_for_board` 存在，驗證其對應標準答案已存於 `session_assets` (`system_only + system_locked`) 且未外洩進 `rulebook` 或 `posts`。
6. **工具代號檢查**：`enabled_tools` 每個項目皆為合法 7 大工具代號之一。
7. **原子落庫**：7 道檢查全過後，以單一 SQLite Transaction 寫入 4 張核心表（含初始化 `game_sessions.runtime_state`；若無題庫則 `posts` 開局 0 貼文、不寫入開局敲鐘公告）、生成 `game_rulebook.json` 並執行初次 `sync_profiles_json()` 產出 `agent_profiles.json`。
