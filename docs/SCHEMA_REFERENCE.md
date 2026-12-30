# 通用桌遊模擬系統 — 4 張核心表（45 欄位）× 6 大結構終極規格對照手冊 (`SCHEMA_REFERENCE.md`)

> **對齊規格依據**：[FRD.md](file:///c:/Users/user/MiroFish/docs/FRD.md)、[ARCHITECTURE.md](file:///c:/Users/user/MiroFish/docs/ARCHITECTURE.md)、[AI_SCRIPT_GATEKEEPER_SPEC.md](file:///c:/Users/user/MiroFish/docs/AI_SCRIPT_GATEKEEPER_SPEC.md)、[script_template.md](file:///c:/Users/user/MiroFish/docs/script_template.md)  
> **用途說明**：本文件作為系統資料結構與欄位的**常駐對照基準**，完整收錄：
> 1. **Part 1**：`script.md` 每個欄位 ➔ 匯入後存放之目標 SQLite 表／檔案完整流向對照表；
> 2. **Part 2**：SQLite **4 張核心表（共 45 欄位）**全部欄位白話解釋 × **6 大結構** 1 對 1 同步對照表；
> 3. **Part 3**：**6 大結構**每一個欄位之型別、必選填與全部允許選項終極總表；
> 4. **Part 4**：**`posts` 表（永久歷史事件）vs `turn_guidance.special_notices`（當下一次性指令與盤面快照）**職責單一分界速查表。

---

## Part 1：`script.md` 每個欄位 ➔ 目標資料表／檔案完整流向對照表

> 所有原始自然語言桌遊說明書或標準範本 [script_template.md](file:///c:/Users/user/MiroFish/docs/script_template.md) 匯入後，100% 由 LLM Structured Output 依下列固定映射分流寫入硬碟（**1 個 SQLite 資料庫 4 張表 ＋ 2 個 JSON 檔，無任何其他資料庫**；玩家零資料庫直接存取權限）：

| `script.md` 板塊與欄位 | 必/選填 | 匯入後真正放入哪張表／哪個檔案？ | 補充處理規則 |
| :--- | :---: | :--- | :--- |
| `(A) 1. scale.script_name` | 🔴 必填 | 🗄️ **`game_sessions.script_name`** | 僅存此處與原劇本，**不放進 `game_rulebook.json`** |
| `(A) 1. scale.player_count` / `roster` | 🔴 必填 | 🗄️ **`player_meta_personas`** (`agent_id`, `display_name`)<br/>📄 同步導出至 **`agent_profiles.json`** | 支援固定人數 $N \ge 2$ 與人數區間（選定 $N$ 後：無角色遊戲自動建 `Player_1..N`；具角色劇本鎖死核心必備角色，剩餘由使用者自選配角色池挑選） |
| `(A) 2. story.world_view` | 🟢 選填 | 📄 **`game_rulebook.json`** (`world_view`) | 無故事純機制桌遊直接省略 |
| `(A) 2. story.hidden_pool` | 🟢 選填 | 🗄️ **`session_assets`**<br/>(`owners = '["System"]'`, `visibility = 'system_only'` 或 `'public'`, `status = 'in_vault'` 或 `'available'`) | 一律配發**無語意中性流水編號 (`item_001`...)**，隨機物件庫先以 `random_engine` 打亂再配號；待抽庫存設 `system_only + in_vault`，公共空間物件依內容是否已知設 `public` 或 `system_only` (`payload.in_public_space: true`) |
| `(A) 2. story.hidden_truths` | 🟢 選填 | 🗄️ **`session_assets`**<br/>(`owners = '["System"]'`, `visibility = 'system_only'`, `status = 'system_locked'`) | 對局中永不發放（不掛載 `secret_vault_dispatcher`，0 巡邏），專供終局復盤 `ReportAgent` 讀取 |
| `(A) 3. rules` | 🔴 必填 | 📄 **`game_rulebook.json`** (`rules`)<br/>🗄️ **`game_sessions.contract_rules`**（翻給 Python 看的結構化契約） | 決定動態造版白名單（規則未明禁私聊則討論板預設開放 `WHISPER`）與掛載哪些 `enabled_tools` |
| `(A) 4. phases` | 🔴 必填 | 📄 **`game_rulebook.json`** (`phases`)<br/>🗄️ **`game_sessions.current_phase`** & `contract_rules` | 控制每大輪內各階段狀態機切換與動作白名單 |
| `(A) 5. victory` | 🔴 必填 | 📄 **`game_rulebook.json`** (`victory_conditions`)<br/>🗄️ **`game_sessions.contract_rules`** | 供機制核心常駐統一終止檢查（依優先級與終止時機立即中途停止或等本輪結束停止結算，達標寫入 `winners`） |
| `(A) 6. questions` | 🟢 選填 | • **題幹與分值** ➔ 🗄️ **`posts`** (`board_id = 'task_score_board'`, `action_type = 'SYSTEM_NOTICE'`, `visible_to = '["ALL"]'`)<br/>• **標準答案** ➔ 🗄️ **`session_assets`** (`owners = '["System"]'`, `visibility = 'system_only'`, `status = 'system_locked'`) | 透過 `action_payload.task_id` 與答案 `payload.task_id` 精準配對核對 |
| `(A) 7. other` | 🟢 選填 | • **公開特例** ➔ 直接併入 📄 **`game_rulebook.json`** (`rules`)<br/>• **隱藏系統資料** ➔ 🗄️ **`session_assets`** (`owners = '["System"]'`, `visibility = 'system_only'`) | 不另立 `other_rules` 欄位 |
| `(B) 1. persona_and_intro` | 🔴 必填 | 🗄️ **`player_meta_personas.public_background`**<br/>📄 導出至 `agent_profiles.json` (`public_profile.background`) | 開局 100% 鎖死不改寫 |
| `(B) 2. public_status_and_history` | 🟢 選填 | 合併寫入 🗄️ **`player_meta_personas.public_background`** | 開局鎖死 |
| `(B) 3. public_holdings_and_objectives` | 🟢 選填 | • **公開目標** ➔ 🗄️ **`player_meta_personas.public_objectives`**<br/>• **公開持有物/數值** ➔ 🗄️ **`session_assets`** (`owners = '["Player_X"]'`, `visibility = 'public'`, `status = 'available'`) | 合併導出至 `agent_profiles.json` (`public_profile.objectives` 與 `holdings_and_status`) |
| `(B) 4. player_personality` | 🟢 選填 | 🗄️ **`player_meta_personas.playstyle_persona`**<br/>📄 導出至 `agent_profiles.json` (`playstyle_persona`) | 僅前端勾選 `auto_fill_player_personality` 時才 AI 補齊純文字；留白未勾選則於 Profile 省略 |
| `(B) 5. other` | 🟢 選填 | 合併寫入 🗄️ **`player_meta_personas.public_background`** | 開局鎖死 |
| `(C) 1. secret_objectives` | 🟢 選填 | 🗄️ **`player_meta_personas.private_objectives`**<br/>📄 導出至 `agent_profiles.json` (`private_profile.objectives`) | 純公開桌遊可整塊 `(C)` 留白 |
| `(C) 2. private_holdings` | 🟢 選填 | 🗄️ **`session_assets`** (`owners = '["Player_X"]'`, `visibility = 'private'` 或 `'others_only'`, `status = 'available'`) | `private` 導出至本人 `private_profile.holdings_and_status`；`others_only` 導出至選填欄位 **`others_only_holdings`**（Step 0 給他人看明文、給持有人本人自動遮罩僅留 `id` 與 `status`） |
| `(C) 3. private_background_and_intel` | 🟢 選填 | 🗄️ **`player_meta_personas.private_background`**<br/>📄 導出至 `agent_profiles.json` (`private_profile.background`) | 含開局單向視野與模糊視野情報 |
| `(C) 4. views_on_others` | 🟢 選填 | 🗄️ **`player_meta_personas.mind_notes`** (區塊 A `views_on_each_player`，Key 統一為對方 `agent_id`) | **不重複寫入 `private_background`** |
| `(C) 5. other` | 🟢 選填 | 合併寫入 🗄️ **`player_meta_personas.private_background`** | 開局鎖死 |

---

## Part 2：SQLite 4 張核心表（共 45 欄位）× 6 大結構 1 對 1 同步對照表

> **結構總覽**：`game_sessions`（13 欄）＋ `player_meta_personas`（12 欄）＋ `session_assets`（9 欄）＋ `posts`（11 欄）＝ **共 45 欄位**，與 6 大結構 100% 同名同步、0 命名衝突、0 冗餘廢欄、玩家零資料庫直連權限。

### 表 ①：`game_sessions`（對局總控表 — 13 欄）
| SQLite 欄位 | 型別 / 約束 | 欄位用途解釋（白話說明） | 對應之 6 大結構欄位 | 同步狀態 |
| :--- | :--- | :--- | :--- | :---: |
| `id` | `TEXT PRIMARY KEY` | 這一場模擬對局的唯一代碼（如 `sess_01`），用來讓單一 SQLite 檔案同時存多場對局而不互相干擾。 | 全系統 `session_id` 外鍵（後端隔離用，不餵玩家） | ✅ 一致 |
| `script_name` | `TEXT NOT NULL` | 這場遊戲的名稱，專供系統索引與前端標題顯示。 | `script.md` `(A) scale.script_name` | ✅ 一致 |
| `current_phase` | `TEXT NOT NULL` | 記錄同一大輪次內目前正走到哪一個劇本階段，讓機制知道該切換哪組看板白名單。 | `turn_guidance.current_phase`（對應 `game_rulebook.json.phases`） | ✅ 100% 同名同值 |
| `current_round` | `INTEGER DEFAULT 1` | 記錄目前遊戲進行到第幾個大輪次（`1, 2, 3...`），供貼文標記輪次與大輪次冷卻重置使用。 | `turn_guidance.current_round` | ✅ 100% 同名同值 |
| `active_boards` | `TEXT NOT NULL` (JSON) | 開局時 LLM 依功能單一分離原則決定「這局要開哪些看板」及其權限規則的設定清單。 | `turn_guidance.available_boards[].board_id` 來源 | ✅ 100% 同名 |
| `rulebook_path` | `TEXT NOT NULL` | 指向硬碟上本局專屬規則書 JSON 檔的儲存路徑，讓系統每回合讀取餵給玩家。 | 指向 `game_rulebook.json` | ✅ 一致 |
| `enabled_tools` | `TEXT DEFAULT '[]'` | 本局開局時由 LLM 判定實際需要掛載的系統外掛工具清單（從 7 大工具挑出；沒列到的整場 0 呼叫、0 算力消耗）。 | 後端 7 大 System Tools 開關 | ✅ 系統專用 |
| `user_enabled_options` | `TEXT DEFAULT '[]'` | 人類研究員在前端開局面板手動勾選的選配清單（決定是否 AI 補齊個性、是否終局自動寫長篇報告）。 | 前端手動選配清單 | ✅ 系統專用 |
| `contract_rules` | `TEXT NOT NULL` (JSON) | 開局時由 LLM 翻譯給「後端 Python 機制程式」讀的結構化規則契約（階段狀態機、白名單、罰則邊界、平手規則、終止優先級等）。 | 供機制核心 `if` 檢查與組裝 `turn_guidance` | ✅ 系統專用 |
| `runtime_state` | `TEXT DEFAULT '{}'` (JSON) | 保存引擎執行期斷點狀態（目前輪到誰 `current_turn_agent_id`、行動方向 `turn_direction`、子回合堆疊 `sub_loop_stack`、`batch_collector` 待收暫存、分步上下文），隨原子提交落庫確保暫停重啟零失憶。 | 後端機制斷點續跑狀態（不餵玩家） | ✅ 系統專用 |
| `winners` | `TEXT DEFAULT '[]'` | 存放最終獲勝者的 `agent_id` 陣列（單人贏存 1 個、多人/陣營贏存多個）；只要非空即代表對局已結束結算。 | 終局獲勝名單 | ✅ 通用 |
| `created_at` | `TIMESTAMP` | 這場對局建立的系統時間戳。 | 資料庫基礎稽核欄位 | ✅ 基礎欄 |
| `updated_at` | `TIMESTAMP` | 這場對局狀態最後一次更新的系統時間戳。 | 資料庫基礎稽核欄位 | ✅ 基礎欄 |

### 表 ②：`player_meta_personas`（玩家靜態檔案與心智筆記表 — 12 欄）
| SQLite 欄位 | 型別 / 約束 | 欄位用途解釋（白話說明） | 對應之 6 大結構欄位 | 同步狀態 |
| :--- | :--- | :--- | :--- | :---: |
| `session_id` | `TEXT NOT NULL` (複合主鍵) | 這名玩家屬於哪一場對局（搭配 `agent_id` 確保多場對局互不覆蓋）。 | 對應 `game_sessions.id` | ✅ 一致 |
| `agent_id` | `TEXT NOT NULL` (複合主鍵) | 該玩家在全系統的唯一機器識別碼（如 `Player_1`），所有動作對象、悄悄話名單與心智筆記 Key 全統一用它。 | `agent_profiles.json.agent_id`、`mind_notes` Key、`action_payload` 對象 ID | ✅ 100% 同名 |
| `display_name` | `TEXT NOT NULL` | 玩家在遊戲中對外顯示的角色稱謂（如 `1號玩家 (艾倫)`），方便人類與 AI 閱讀辨識。 | `agent_profiles.json.display_name`、`posts.author_display_name` | ✅ 100% 同名 |
| `public_background` | `TEXT NOT NULL` | 開局鎖死不改動的「公開角色人設、背景與開局狀態」，全場所有玩家皆可見。 | `agent_profiles.json` ➔ `public_profile.background` | ✅ 對應一致 |
| `public_objectives` | `TEXT DEFAULT ''` | 開局鎖死不改動的「檯面上公開目標」，全場皆可見。 | `agent_profiles.json` ➔ `public_profile.objectives` | ✅ 對應一致 |
| `private_background` | `TEXT DEFAULT ''` | 開局鎖死不改動的「個人私密身分、秘密事實與開局單向／模糊視野情報」，僅該玩家本人可見。 | `agent_profiles.json` ➔ `private_profile.background` | ✅ 對應一致 |
| `private_objectives` | `TEXT DEFAULT ''` | 開局鎖死不改動的「個人私密獲勝目標或暗線任務」，僅該玩家本人可見。 | `agent_profiles.json` ➔ `private_profile.objectives` | ✅ 對應一致 |
| `playstyle_persona` | `TEXT DEFAULT ''` | 全場公開的純文字「玩家遊玩脾氣與風格」（手動填或勾選 AI 補齊；留白則於 Profile 省略）。 | `agent_profiles.json.playstyle_persona` | ✅ 100% 同名 |
| `mind_notes` | `TEXT DEFAULT '{}'` | 該玩家最近一次「通過審核後」更新的純文字雙區塊心智筆記（違規草稿絕不寫入此欄）。 | `agent_turn_output.mind_notes` | ✅ 100% 同名 |
| `mind_notes_history` | `TEXT DEFAULT '[]'` | 該玩家從第 1 輪到最後一輪的所有心智筆記歷史陣列（每次合法提交僅追加 1 筆），專供終局復盤與賽後訪談調閱。 | 跨輪心智筆記歷史快照 | ✅ 一致 |
| `last_read_post_id` | `INTEGER DEFAULT 0` | 記錄這名玩家上次合法行動時看到 `posts` 表的第幾則貼文（審核通過後推進並停留於玩家自身剛提交之最後一則貼文 ID，嚴格早於事後 `SYSTEM_NOTICE`），用來切分「過往已讀歷史」與「🔥 本輪最新未讀動態」。 | 對應 `posts.id` | ✅ 一致 |
| `turn_status` | `TEXT DEFAULT 'active'` | 記錄玩家三態行動狀態：`'active'`（正常可行動）\| `'skip_round'`（略過行動 0 Token，由機制實際跳過一次的當下自動重置回 `'active'`，不於換大輪時提早洗掉；若屬退出本局剩餘回合則依劇本換局重置）\| `'eliminated'`（永久淘汰休眠 0 Token）。 | 三態行動與休眠狀態 | ✅ 通用 |

### 表 ③：`session_assets`（統一物件、公共空間與系統隱藏庫帳本表 — 9 欄）
> **僅機制核心 Python 可存取（玩家零資料庫權限）**；透過 `owners` 劃分兩大歸屬層（① 系統／公共空間層 `owners=["System"]`：公共空間已知 `public`、公開棄置區 `public + discarded` 與未知內容 `system_only + in_public_space` 物件公布於 `special_notices`，非公共不知情資料與暗棄置區靜默存檔不提示；② 玩家持有層 `owners` 含玩家 ID：`public` / `private` / `others_only` 匯出至 `agent_profiles.json`），**0 重複 ID、免跨表搬家、與 `agent_profiles.json` 零重疊**。

| SQLite 欄位 | 型別 / 約束 | 欄位用途解釋（白話說明） | 對應之 6 大結構欄位 | 同步狀態 |
| :--- | :--- | :--- | :--- | :---: |
| `session_id` | `TEXT NOT NULL` (複合主鍵) | 這件物件屬於哪一場對局（搭配 `id` 確保同一資料庫同時存多場同劇本對局時 0 主鍵衝突）。 | 對應 `game_sessions.id` | ✅ 一致 |
| `id` | `TEXT NOT NULL` (複合主鍵) | 物件的**無語意中性流水識別碼**（如 `item_001`、`item_002`...，隨機物件庫發配編號前先以 `random_engine` 打亂順序，嚴禁將顏色／數值／秘密編入 `id`），從系統層發到玩家手上全程沿用。 | `holdings_and_status[].id`、`others_only_holdings[].id`、`action_payload.asset_id` / `asset_ids` | ✅ 100% 同名 |
| `owners` | `TEXT NOT NULL` (JSON 陣列) | 標記這件物件目前歸屬：`["System"]` 代表系統／公共空間層（絕不進 Profile）；`["Player_1"]` 或多人陣列代表玩家持有層。 | 決定匯出至哪位玩家的 `agent_profiles.json` | ✅ 物理隔離 |
| `title` | `TEXT NOT NULL` | 物件、資源、情報或真相的名稱（僅機制可直查；對未知公共物件或盲持持有人本人時自動屏蔽或替換為占位標示，絕不外洩）。 | `holdings_and_status[].title`、`others_only_holdings[].title` | ✅ 100% 同名 |
| `effect_or_content` | `TEXT NOT NULL` | 清楚說明這件物件的「功能、使用效果、用途」或「情報／真相／標準答案本文」。 | `holdings_and_status[].effect_or_content`、`others_only_holdings[].effect_or_content` | ✅ 100% 同名 |
| `visibility` | `TEXT DEFAULT 'private'` | 控制物件能見度：`'system_only'`（僅系統可見：公共空間未知內容物件或非公共隱藏資料／暗棄置區）\| `'private'`（僅持有人看，進 `private_profile`）\| `'public'`（公共空間已知物件／公開棄置區，或玩家公開持有進 `public_profile`）\| `'others_only'`（僅他人可見盲持物件，獨立進選填 `others_only_holdings`，對他人明文、對本人自動遮罩僅留 `id` 與 `status`）。 | 決定 `public_profile` / `private_profile` / `others_only_holdings` / `special_notices` 分流 | ✅ 正交分流 |
| `status` | `TEXT DEFAULT 'available'` | 物件當下生命週期狀態：玩家／公共空間態為 `'available'`（可用）\| `'cooldown'`（冷卻中）\| `'exhausted'`（已耗盡／結案）；系統／棄置態為 `'in_vault'`（待抽／待發）\| `'system_locked'`（永不發放）\| `'discarded'`（搭配 `public`=公開棄置區 / `system_only`=暗棄置區）。 | `holdings_and_status[].status`、`others_only_holdings[].status` | ✅ 100% 同名 |
| `payload` | `TEXT DEFAULT '{}'` (JSON) | 通用結構化屬性包，放置機器運算或規則比對所需屬性（如 `amount`、`cooldown`，或系統管理鍵 `supply_mode` / `dispatch_rule` / `group` / `template_id` / `task_id` / `in_public_space`；導出給玩家時自動濾除所有系統管理鍵）。 | `holdings_and_status[].payload`（濾除系統鍵後若空則省略） | ✅ 100% 同名 |
| `created_at` | `TIMESTAMP` | 這筆物件建立的時間戳。 | 資料庫基礎稽核欄位 | ✅ 基礎欄 |

### 表 ④：`posts`（100% 純淨看板完整歷史表 — 11 欄）
| SQLite 欄位 | 型別 / 約束 | 欄位用途解釋（白話說明） | 對應之 6 大結構欄位 | 同步狀態 |
| :--- | :--- | :--- | :--- | :---: |
| `id` | `INTEGER PRIMARY KEY AUTOINCREMENT` | 嚴格遞增的貼文流水號（`1, 2, 3...`），讓玩家引述 `Post#ID` 防止腦補，並配合 `last_read_post_id` 切分已讀／未讀。 | 歷史標頭 `[Post#ID \| ...]` | ✅ 一致 |
| `session_id` | `TEXT NOT NULL` | 這則貼文屬於哪一場對局。 | 對應 `game_sessions.id` | ✅ 一致 |
| `board_id` | `TEXT NOT NULL` | 這則貼文發在哪一個功能看板（如 `public_stream`、`public_card_board`、`private_Player_1`、`task_score_board`）。 | `turn_guidance.available_boards[].board_id`、`actions[].board_id` | ✅ 100% 同名 |
| `visible_to` | `TEXT DEFAULT '["ALL"]'` | 決定誰有權限看到這則貼文：`["ALL"]` 為全場公開；悄悄話與私人會談為 `[發訊者, 對象..., "System"]`；個人私人板為 `[本人, "System"]`。 | 後端過濾歷史與前端權限顯示依據 | ✅ 後端自動過濾 |
| `author_id` | `TEXT NOT NULL` | 發出這則貼文的主體（玩家 `agent_id` 如 `Player_1`，或零 LLM 系統客觀歷史事件 `"System"`）。 | 歷史標頭 `[agent_id]` | ✅ 一致 |
| `author_display_name` | `TEXT NOT NULL` | 發文者的顯示稱謂（如 `1號玩家 (艾倫)`，系統事件固定為 `"系統機制"`），方便閱讀與前端渲染。 | 對應 `player_meta_personas.display_name` | ✅ 對齊 |
| `action_type` | `TEXT NOT NULL` | 對應 5 大基礎動作（`POST` / `WHISPER` / `USE_HOLDING` / `START_GROUP_SESSION` / `PASS`）或零 LLM 客觀系統歷史事件 `SYSTEM_NOTICE`（嚴禁寫入開局敲鐘、收件回執或終局重複宣告）。 | `agent_turn_output.actions[].action_type` | ✅ 100% 同名 |
| `content` | `TEXT NOT NULL` | 玩家發出的純文字發言、宣告、作答內容，或 Python 確定性模板寫入之客觀系統結算／揭露／題幹本文。 | `agent_turn_output.actions[].content` | ✅ 100% 同名 |
| `action_payload` | `TEXT DEFAULT '{}'` (JSON) | 該筆動作附帶的結構化參數原文（如 `{"asset_id": "item_003", "target": "Player_4"}`、`{"amount": 50}`、`{"choice": "Approve"}`）。 | `agent_turn_output.actions[].action_payload` | ✅ 100% 同名 |
| `round_number` | `INTEGER DEFAULT 1` | 這則貼文發生在第幾個大輪次，用來在歷史輸入中按輪次（R1, R2...）分層標註。 | 對應 `current_round` | ✅ 一致 |
| `created_at` | `TIMESTAMP` | 貼文寫入的系統時間戳。 | 資料庫基礎稽核欄位 | ✅ 基礎欄 |

---

## Part 3：6 大結構每個欄位與全部選項終極定稿總表

### 結構 1：`script.md`（劇本輸入結構）
完整 19 個欄位（`(A)` 9 欄、`(B)` 5 欄、`(C)` 5 欄）與流向詳見上方 **Part 1**，空白範本見 [script_template.md](file:///c:/Users/user/MiroFish/docs/script_template.md)。

### 結構 2：`game_rulebook.json`（單一精煉規則書 — 所有欄位完整輸入給玩家）
| 欄位名稱 | 型別 | 必/選填 | 允許選項 / 格式說明 |
| :--- | :--- | :---: | :--- |
| `core_axioms` | `ARRAY[STRING]` | 必填 | 固定 3 條萬用強硬公理：① 系統 100% 真實、② 預設高度懷疑並以獲勝為前提依 `agent_profiles.json` 與規則自主權衡對不同玩家之立場與應對方式、③ 獲勝導向 |
| `world_view` | `STRING` | 選填 | 世界觀或桌面背景（純機制無故事桌遊**省略此欄**） |
| `phases` | `STRING` | 必填 | 遊戲階段順序、切換規則與最大輪次上限 |
| `rules` | `STRING` | 必填 | 全場通用規則、公開/私密邊界、行動與會談規範、持有物與數值規則（**含 `(A) 7. other` 之公開特例**） |
| `victory_conditions` | `STRING` | 必填 | 全局獲勝門檻、終止條件與終止時機（達標當下立即中途停止，或等本輪結束再行停止結算） |

### 結構 3：`agent_profiles.json`（公私對稱動態角色快照 — 僅含玩家名下物件）
| 欄位名稱 | 型別 | 必/選填 | 允許選項 / 格式說明 |
| :--- | :--- | :---: | :--- |
| `agent_id` | `STRING` | 必填 | 🌐 全場公開，唯一識別碼（如 `"Player_1"`） |
| `display_name` | `STRING` | 必填 | 🌐 全場公開，角色顯示稱謂（如 `"1號玩家 (艾倫)"`） |
| `playstyle_persona` | `STRING` | 選填 | 🌐 全場公開純文字個性（留白且未勾選 AI 補齊時**直接省略**） |
| `public_profile` | `OBJECT` | 必填 | 🌐 全場公開層，結構與 `private_profile` 100% 對稱： |
| ↳ `background` | `STRING` | 必填 | 開局靜態鎖死不改動 |
| ↳ `objectives` | `STRING` | 必填 | 開局靜態鎖死不改動 |
| ↳ `holdings_and_status` | `ARRAY[OBJECT]` | 必填 | 來自 `session_assets` (`visibility='public'`, `owners` 含本人) 之動態陣列： |
| ↳↳ `id` | `STRING` | 必填 | 無語意中性流水編號（如 `"item_001"`，對齊 `session_assets.id`，供 `action_payload.asset_id` / `asset_ids` 引用） |
| ↳↳ `title` | `STRING` | 必填 | 名稱 |
| ↳↳ `effect_or_content` | `STRING` | 必填 | 功能、用途、使用效果或情報本文 |
| ↳↳ `status` | `ENUM` | 必填 | `"available"`（可用／進行中） \| `"cooldown"`（本輪已用／冷卻中） \| `"exhausted"`（已消耗／已達成結案） |
| ↳↳ `payload` | `OBJECT` | 選填 | 結構化屬性包（如 `{"amount": 100, "unit": "points"}`；導出時自動濾除系統內部管理鍵 `supply_mode` / `dispatch_rule` / `group` / `template_id` / `task_id` / `in_public_space`，濾後若空則**省略**） |
| `private_profile` | `OBJECT` | 條件必填 | 🔒 僅本人可見（傳給他人時剝除；若純公開桌遊本人三欄全空，組裝 Prompt 時亦省略以省 Token），子欄位與 `public_profile` 100% 相同 |
| `others_only_holdings` | `ARRAY[OBJECT]` | 選填 | 🙈 **僅當持有 `visibility='others_only'` 盲持物件時出現（無則省略）**，子欄位與 `holdings_and_status` 完全相同（5 核心欄位）：Step 0 直接讀 JSON 檔組裝——給**其他玩家**看時明文保留，給**持有人本人**看時自動遮罩為 `{"id": "item_XXX", "title": "【未知物件】", "status": "available"}` |

### 結構 4：`turn_guidance`（機制核心行動引導包 — 記憶體臨時傳入）
| 欄位名稱 | 型別 | 必/選填 | 允許選項 / 格式說明 |
| :--- | :--- | :---: | :--- |
| `current_round` | `INTEGER` | 必填 | 當前大輪次編號（`1, 2, 3...`） |
| `current_phase` | `STRING` | 必填 | 當前劇本內階段名稱（與 `game_sessions.current_phase` 同名同值） |
| `step_mode` | `ENUM` | 必填 | `"SINGLE_TURN_COMPLETE"`（預設單次完成） \| `"MULTI_STEP_GUIDED"`（分步確認模式） |
| `available_boards` | `ARRAY[OBJECT]` | 必填 | 本步合法看板白名單陣列： |
| ↳ `board_id` | `STRING` | 必填 | 看板唯一代碼（參考 4 大純互動範本：`public_stream`, `private_Player_X`, `public_card_board`, `task_score_board` 等） |
| ↳ `allowed_actions` | `ARRAY[ENUM]` | 必填 | **5 大通用基礎動作**：<br/>• `"POST"`（發文／宣告／檯面操作／數值操作／作答／私人暗中決策）<br/>• `"WHISPER"`（於主討論板發送單則定向悄悄話——規則未明禁私聊則非子回合預設一律開放）<br/>• `"USE_HOLDING"`（使用／亮出／打置／轉移持有物或操作公共物件）<br/>• `"START_GROUP_SESSION"`（發起私人屏蔽或公開多人連續會談子回合）<br/>• `"PASS"`（主動放棄行動或保持沉默——僅規則允許時出現） |
| `special_notices` | `STRING` | 選填 | **不累積歷史之「當下一次性行動指令 ＋ 公共空間即時盤面快照」**（依「不累積歷史 ➔ 進 `special_notices`」通用原則）：凡僅對當下這一步有效、過期或狀態改變即更新／消失之資訊皆放此欄（常見如強制/選用說明、合法對象限縮、子回合鎖定成員與剩餘輪數，以及此刻仍存在於公共空間之動態物件現況：待抽物件庫剩餘數、公開棄置區清單、公共進度數值、公共空間已知 `public` 或未知 `system_only` 物件之存在與中性 `asset_id`，未知者屏蔽 `title` 與內容；須累積歷史者一律走 `posts`）；無則省略 |
| `rejection_feedback` | `STRING` | 選填 | 僅系統硬性違規重試時帶入前次 `if` 關卡駁回原因；首次省略 |

### 結構 5：`agent_turn_output`（玩家標準輸出 JSON — 先審核後原子提交）
| 欄位名稱 | 型別 | 必/選填 | 允許選項 / 格式說明 |
| :--- | :--- | :---: | :--- |
| `mind_notes` | `OBJECT` | 必填 | 更新後純文字雙區塊心智筆記（詳見結構 6；驗證未過 0 資料庫寫入） |
| `actions` | `ARRAY[OBJECT]` | 必填 | 動作陣列（至少 1 筆，支援同輪跨不同功能看板多動作）： |
| ↳ `board_id` | `STRING` | 必填 | 須在 `turn_guidance.available_boards[].board_id` 白名單內 |
| ↳ `action_type` | `ENUM` | 必填 | 須在該看板 `allowed_actions` 白名單內：`"POST"` \| `"WHISPER"` \| `"USE_HOLDING"` \| `"START_GROUP_SESSION"` \| `"PASS"` |
| ↳ `content` | `STRING` | 必填 | 純文字內容（**非 `PASS` 動作不可為空字串；`PASS` 允許 `""`**） |
| ↳ `action_payload` | `OBJECT` | 條件選填 | 所有玩家對象統一填 `agent_id`，物件統一填單件 `asset_id` 或多件組合陣列 `asset_ids`：<br/>• `WHISPER` 必填鍵：`targets`（`agent_id[]`，禁含 `"ALL"`；後端自動補齊 `[author_id, ...targets, "System"]`）<br/>• `USE_HOLDING` 必填鍵：`asset_id` 或 `asset_ids`（二擇一）；選填鍵：`target` / `targets`、`amount`<br/>• `START_GROUP_SESSION` 必填鍵：`participants` (`agent_id[]`)、`is_private` (`BOOLEAN`)<br/>• `POST` 彈性鍵：依規則與 `special_notices`（如 `asset_id`、`asset_ids`、`amount`、`choice`、`task_id`、`answer`、`claimed_role`）<br/>• `PASS`：省略 |

### 結構 6：`mind_notes`（純主觀雙區塊心智筆記 — 純文字零數字評分）
| 區塊 / 欄位名稱 | 型別 | 必/選填 | 允許選項 / 格式說明 |
| :--- | :--- | :---: | :--- |
| **`block_a_subjective_notes_and_views`** | `OBJECT` | 必填 | **【區塊 A：純主觀筆記與看法】** |
| ↳ `round_key_notes` | `STRING` | 必填 | 主觀認為重要之每輪重點與歷輪官方結算關鍵點 |
| ↳ `changes_since_last_round` | `STRING` | 必填 | 相比上一輪場上發生的改變資訊、預期落差與最新局勢判斷 |
| ↳ `views_on_each_player` | `OBJECT` | 必填 | Key 統一為對方 **`agent_id`**，Value 為第一人稱純文字看法、矛盾觀察、動機推測與應對立場 |
| **`block_b_adaptive_victory_plan`** | `OBJECT` | 必填 | **【區塊 B：作戰計畫與動態調整】** |
| ↳ `current_victory_gap` | `STRING` | 必填 | 對照 Profile 目標與持有物，歷經上輪改變後距離獲勝還差幾步與主要威脅 |
| ↳ `plan_verdict` | `ENUM` | 必填 | 固定三選項：`"CONTINUE"`（繼續） \| `"ADAPT"`（微調） \| `"ABORT_AND_RE_SIMULATE"`（作廢重擬） |
| ↳ `selected_strategy` | `STRING` | 必填 | 本輪採取之應變策略與獲勝推進方式 |
| ↳ `current_action_and_if_else_outlook` | `STRING` | 必填 | 本回合動作、對外表達方式與下一輪 `IF/ELSE` 應變預案 |

---

## Part 4：路線 1 職責單一分界速查表（`posts` 表 vs `turn_guidance.special_notices`）

> **【唯一通用核心判斷原則（跨所有桌遊適用，不限下表舉例）】**  
> 決定任何一筆資訊該寫入 `posts` 表還是放入 `turn_guidance.special_notices`，**唯一通用分界依據為「是否需要累積歷史紀錄」**：
> 1. **需要累積歷史（須留存跨輪時間線供回顧查證，並靠各玩家 `last_read_post_id` 獨立追蹤已讀／未讀）➔ 寫入 `posts` 表**；
> 2. **不累積歷史（僅對當下這一步有效，過期或盤面狀態改變即自動更新或消失）➔ 放入 `turn_guidance.special_notices`**；
> 3. **不具實質資訊價值的純程序雜訊（開局敲鐘、收件回執、每輪點名、終局重複寫板）➔ 兩邊一律不寫**。

| 歸屬位置 | 通用判斷原則 | 產生方式 | 常見收錄範例（非窮舉清單，新桌遊一律依左欄原則歸類） | 明確排除項目 |
| :--- | :--- | :--- | :--- | :--- |
| **🗄️ `posts` 表**<br/>*(永久時間線歷史紀錄)* | **✅ 需要累積歷史**<br/>發生後須留存於跨輪時間線供查證，且須由各玩家以 `last_read_post_id` 獨立追蹤已讀／未讀 | • 玩家行動：AI 輸出經機制審核後寫入<br/>• 系統事件：**零 LLM、純 Python 確定性模板**直接寫入 (`author_id = "System"`, `action_type = "SYSTEM_NOTICE"`) | 1. 玩家 5 大基礎動作貼文（`POST` / `WHISPER` / `USE_HOLDING` / `START_GROUP_SESSION` / `PASS`）<br/>2. 官方結算、平手裁決與規則內犯規罰則（`public_stream`）<br/>3. 一次性公開揭露線索／事件本文（`public_stream`）<br/>4. 實質私密結算回饋（查驗結果、新解鎖私密資訊、個人任務計分，`private_Player_X`）<br/>5. 開局預置之任務題庫題幹與分值（`task_score_board`） | ❌ 開局敲鐘公告<br/>❌ 「已收到提交」無意義收件回執<br/>❌ 每輪點名催促<br/>❌ 終局重複公告貼文（終局由 `winners` + 前端復盤呈現） |
| **📋 `turn_guidance.special_notices`**<br/>*(當下回合記憶體一次性傳入)* | **❌ 不累積歷史**<br/>僅對當下這一步有效，無須留存過往輪次紀錄，過期或狀態改變即自動覆蓋／消失 | 後端機制 Python 即時組裝 | 1. 本步強制／選用動作指引、合法目標 `agent_id` 限縮<br/>2. 子回合鎖定成員／剩餘輪數、平手限縮、分步提示<br/>3. 此刻仍存在於公共空間之動態物件即時盤面快照（來源 `session_assets` `owners=["System"]`：公開物件、公開棄置區 `public + discarded`、公共待抽庫剩餘數量、未知內容公共物件之存在與中性 `asset_id`，未知者屏蔽 `title` 與內容） | ❌ 須累積歷史之過往事件與已揭露線索全文（一律走 `posts`）<br/>❌ 非公共且全場不知情之系統隱藏資料（`in_vault` 明細、`system_locked` 真相／答案、暗棄置區） |
