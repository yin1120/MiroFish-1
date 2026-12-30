# 通用桌遊與多智能體博弈模擬系統 (Generic Board Game & Multi-Agent Simulation System)

# 功能需求規格書 (Functional Requirements Document - FRD)

---

## 1. 系統願景與目標 (Vision & Scope)

本系統旨在構建一套**通用型純文字桌遊、社交推理與多智能體策略博弈模擬平台**。系統可**通用相容任何不依賴場地地圖與空間移動之純文字桌遊與劇本**（包含各類社交推理、陣營博弈、拍賣競標、資源競爭、解謎對抗與策略談判題材）。本系統的核心基石為**「最高權限遊戲機制核心 (The Arbiter Mechanism Engine / `System`)」**：

- **純機制核心直接仲裁**：整個遊戲的規則編排、流程推進、每回合行動引導、狀態約束、數值計算、系統客觀事件結算與勝負裁決，全數由後端「最高權限遊戲機制核心 (`Mechanism Engine`)」以確定性程式邏輯直接執行（完全不需要任何主持人或關主 Agent）；凡遇到無法僅靠數值或固定欄位比對、而必須理解玩家自然語言內容方能判斷之情形，於幕後按需呼叫無狀態之「通用語意評估器」輔助判斷；
- **劇本匯入前置 AI 4 層合規預審（含 7 大功能反推審查條件表）與自動精修**：在劇本正式匯入系統前，先由 AI 依「必填完整性、7 大功能必備條件與跨板塊引用防漏寫、系統物理邊界審查（嚴禁場地地圖移動）、公私防劇透檢查」4 層標準檢驗；不合規即輸出缺少與修改清單退回；合規即由 AI 一次性去蕪存菁精修為無冗言贅字之標準格式，並按劇本需求自動勾選掛載本局所需之 `System Tools` 外掛工具箱（另有前端研究員手動勾選之選配清單 `user_enabled_options`）；
- **極致精簡、零重複之玩家 4 大輸入架構與 4 步驟思考閉環**：
  1. **`game_rulebook.json`**（匯入時即精煉整理完成的單一規則書，包含固定萬用強硬三公理、世界觀、流程階段、全場通用規則與公開特例、全局勝負條件——**所有欄位皆完整輸入給玩家，機制核心與所有玩家共讀同一份規則書**）；
  2. **`agent_profiles.json`**（公開層與私人層結構完全對稱之角色動態檔案，含公開遊玩個性；以 SQLite 為單一真實來源，僅於持有物或數值實際異動時同步寫回）；
  3. **SQLite 可見看板完整歷史 (`posts`)**（以 `visible_to` 過濾權限，並以 `last_read_post_id` 切分為過往已讀歷史區與本輪最新未讀動態區）；
  4. **上一輪純主觀雙區塊心智筆記 (`mind_notes`) ＋ 機制核心於行動前直接傳入之精簡行動引導包 (`turn_guidance`)**；
- **功能單一分離之動態造版（4 大純互動參考看板）與「僅討論板開放 `WHISPER` 與會談」**：開立不同看板的核心目的為**「區分功能、維持看板乾淨舒適」**；機制核心由 LLM 參考 **4 大經典純互動看板範例庫（Few-Shot）** 動態造版；全場所有公開看板中**僅負責討論與會談之主討論板 (`public_stream`) 開放 `WHISPER`（只要規則未明文禁止私聊，一律預設可用）與 `START_GROUP_SESSION`**，其他功能看板一律不開放屏蔽悄悄話；
- **5 大最通用基礎動作 ＋ 按需掛載之 7 大本質通用 `System Tools` 工具箱**：收斂為 **`POST`、`WHISPER`、`USE_HOLDING`、`START_GROUP_SESSION`、`PASS`** 五大最通用基礎動作；並由機制核心在開局依劇本需求由 LLM 判斷掛載 **`numeric_calculator`、`random_engine`、`batch_collector`、`state_mutator`、`sub_loop_controller`、`secret_vault_dispatcher`、`semantic_evaluator`** 七大本質型通用工具（未掛載則 0 算力、0 掃描消耗，已掛載工具可於同一動作自由疊加調用）；
- **前後端通訊原生相容（以「是否累積歷史」為唯一分界原則）**：沿用 MiroFish 原生 REST API 輪詢機制（每 2~3 秒拉取最新動作）。系統以**「是否需要累積歷史紀錄（供跨輪回顧查證並以 `last_read_post_id` 獨立追蹤已讀）」**作為唯一通用分界原則：凡須累積歷史之玩家行動與零 LLM 系統客觀事件一律寫入 SQLite `posts` 表；凡僅對當下回合有效、不累積歷史之行動指引與公共空間即時盤面快照一律放入 `turn_guidance.special_notices`；不具實質資訊價值的純程序雜訊（如開局敲鐘、收件回執、每輪點名或終局重複宣告）則兩邊一律不寫。

- **後端環境**：Python (FastAPI / 模組化機制引擎 / SQLite 4 張核心表 + `game_rulebook.json` + `agent_profiles.json`)
- **前端環境**：React (單一焦點運作看板、頂部暫存看板分頁、最右側可收納滑動直排抽屜導航、純文字雙區塊心智筆記卡片)
- **核心設計哲學**：拒絕全知視角（Fog of War 戰爭迷霧）、純機制最高權限（Mechanism-Direct Control）、看板功能單一分離、非空間移動純文字博弈、100% 跨桌遊通用。

---

## 2. 角色與權限定義 (Roles & Permissions)

| 角色 / 中樞 | 定位 | 認知邊界與權限 |
| :--- | :--- | :--- |
| **最高機制核心<br/>(Mechanism Engine / `System`)** | 世界底層物理法則、唯一裁判與編排中樞 | **全場最高權限**。負責劇本匯入前置 AI 合規審查與精修、生成 `game_rulebook.json` 與 `agent_profiles.json`、依「功能單一分離原則」動態造版、統一維護 `session_assets` 兩大歸屬層帳本（系統／公共空間層與玩家持有層）；每回合內建動態順序決定（支援順／逆時針反轉與子回合堆疊）並在玩家行動前直接整理傳入精簡行動引導包 (`turn_guidance`，以 `special_notices` 傳遞當下一次性指令與公共空間動態物件即時快照，非公共且全場不知情之系統資料則不提示)；針對玩家輸出 JSON 之 `board_id`、`action_type` 與 `action_payload` 執行循序 `if` 關卡審查（含同輪多動作累計資源檢核）與 Python 確定性數值計算；僅於需要留存歷史紀錄之客觀系統事件（官方結算／罰則、新揭露資訊／私密查驗結果、任務題幹）以零 LLM Python 模板寫入 `posts` (`author_id = "System"`, `action_type = "SYSTEM_NOTICE"`)，絕不產生開局敲鐘或無意義收件回執；必要時於幕後呼叫無狀態 `evaluate_semantic_rule` 判定玩家自然語言條件。 |
| **玩家 (Agent / Player)** | 第一人稱參賽者 (扮演特定角色) | **零資料庫直接存取權限**：玩家永不直接查詢 SQLite，每次思考僅接收由機制核心依權限過濾並組裝之 4 大輸入塊（`game_rulebook.json` ＋ 公私分流 `agent_profiles.json` ＋ 經 `visible_to` 過濾之可見看板完整歷史 ＋ 自身 `mind_notes` 與 `turn_guidance`）；執行 4 步驟思考閉環，輸出標準 JSON，**所有動作必須經機制核心審查後方可生效**。 |
| **人類研究員<br/>(Researcher / User)** | 模擬發起與觀測者 | 上傳原始劇本檔案（並依 AI 合規審查報告修訂缺漏）、控制推演流程、隨時查閱 `game_rulebook.json` / `agent_profiles.json` / 各功能看板與玩家心智筆記、檢視終局復盤報告與賽後一對一訪談。 |

---

## 3. 功能模組詳細規格 (Functional Requirements)

### 模組 1：劇本匯入前置 AI 4 層合規審查精修、單一規則書與對稱 Profile 合成 (AI Script Gatekeeper, Rulebook & Profile Synthesis)

- **需求代碼**：`FRD-01`
- **架構地位**：遊戲機制核心坐鎮後端最高權力層，透過前置 AI 4 層合規審查與自動精修，將任意純文字桌遊劇本一次整理為標準、無冗言贅字的 `game_rulebook.json`、`agent_profiles.json`、SQLite 4 張核心表與動態看板契約。

- **第一步：劇本匯入前置「AI 4 層合規審查 ➔ 缺漏修改報告 ➔ 自動精修標準化」流水線 (`script_validator_and_refiner.py`)**：
  1. **層級 ①（結構、必填欄位與 `rules` / `phases` / `victory` 6 大深層可執行邏輯審查 — 支援人數區間與選角鎖定）**：檢查是否具備系統可運行之必要基礎欄位與可執行邏輯：
     - **🔴 必填欄位**：`(A) scale`（遊戲名稱、參賽人數 $N \ge 2$ 或合法「人數區間」如 `2~4 人`／`5~10 人`，以及角色名單或角色池）、`(A) rules`（核心玩法與公開/私密邊界）、`(A) phases`（回合或階段推進方式）、`(A) victory`（明確獲勝或終止條件及終止時機，防無限迴圈）、`(B) persona_and_intro`（固定人數須對應 $N$ 位角色；若為人數區間則於使用者開局選定人數 $N$ 後自動對應）。
     - **🔴 三大核心區塊（`rules` / `phases` / `victory`）6 大深層邏輯必審項**（缺一即退回修訂，防對局執行死鎖或衝突）：
       1. **`phases` 狀態機閉環無死胡同**：具備明確起始階段，且每個階段皆有合法切換出口或終止點 (`__END__`)，不可存在無法進入或無法離開的死階段；
       2. **`phases` 行動模式明確**：每個階段皆須明確為「單線依序輪流」、「多人同時暗中批次」、「特定角色順序喚醒」或「連續分步引導 (`MULTI_STEP_GUIDED`)」；
       3. **`rules` 動作邊界無歧義**：明訂私聊政策、是否允許 `PASS`、公私結算邊界，並區分「系統硬性違規（駁回重試）」與「遊戲規則內可檢舉／即刻罰則犯規（放行受罰）」；
       4. **`rules` 極端邊界覆蓋**：明訂平手處理法則（或套用預設三輪收斂）與系統待分發物件庫／資源耗盡時之處置方式；
       5. **`victory` 終止時機與優先級無衝突**：每條終止條件皆明訂 `immediate`（中途立即停）或 `end_of_round`（輪末停止結算），多條條件並存時具備不重複之優先順序 (`priority`)；
       6. **`victory` 勝者歸屬範圍明確**：指明單人勝、平手並列、全陣營（含已淘汰隊友）或全體合作共勝。
     - **人數區間與開局選角規則**：當劇本提供人數區間時，AI 審查不予阻斷，改於開局由使用者選定實際參賽人數 $N$：
       - **無特定角色劇本（如純機制、數值競速等通用席位遊戲）**：選定人數 $N$ 後直接由系統自動建立 `Player_1` ～ `Player_N`，不影響規則運作；
       - **具特定角色劇本（如含獨立人設或專屬技能之陣營／角色桌遊）**：系統依劇本規則將**影響全局規則的核心必備角色鎖死（強制保留）**，剩餘名額則**開放使用者從可選角色池中自行挑選**補足至 $N$ 人（確保規則完整並保留角色人設選擇彈性）。
     - **🟢 選填欄位**：`(A) story`（世界觀、待解鎖庫 `hidden_pool`、隱藏真相）、`(A) questions`、`(A) other`、`(B) public_status_and_history / public_holdings_and_objectives / player_personality / other`、以及 `(C)` 整塊秘密部分（純公開桌遊留白完全合規）。
  2. **層級 ②（跨板塊引用完整性與「所有有限／無限物件集合 × 必要屬性」硬性驗算）**：
     - **正向引用掃描（規則提到 ➔ 清單卻漏寫）**：AI 掃描 `(A) rules / phases / victory / other` 中提及的所有功能元件（如任務題庫、特定持有物／能力、公共物件、系統待解鎖庫），交叉比對對應清單；凡規則引用但清單空白、不足或未定義者立即攔截報錯！
     - **🔴 有限與無限物件集合之必要執行屬性硬性驗算（全桌遊通用，嚴禁系統自行腦補）**：凡規則運作須讀取物件之關鍵執行屬性（如分類、數值、效果、觸發條件、消耗或能見度規則），AI 審查須同時檢核以下兩類物件集合：
       - **有限物件集合**：逐項加總說明書已明列之各類物件明細數量，核對是否 **100% 精確覆蓋宣告之物件總數**，且每件物件皆具備規則運作所需之必要屬性；覆蓋不足或明細缺漏時，**嚴禁系統自行腦補或平均分配**，立即攔截回報缺漏明細！
       - **無限可重複供給物件集合**：核對是否明確定義該類物件之完整模板屬性（名稱、功能效果、數值範圍或變化規則、取得與消耗上限），防範生成無定義內容之空殼物件！
     - **反向孤兒掃描（清單寫了 ➔ 規則卻沒寫怎麼用）**：若 `(B)/(C)` 或系統清單寫了某物件、能力或題庫，但規則完全未說明使用時機、判定標準或結算效果，立即報錯要求補寫規則！
     - **屬性完整掃描（有寫清單 ➔ 漏寫必要執行子屬性）**：例如題庫漏寫標準答案、持有物漏寫持有人 (`owners`) 或消耗方式（單次消耗／冷卻／無限）、系統倉庫物件漏寫供給方式或發放規則，或固定人數劇本之名單前後對不上，均精準點名攔截！
  3. **層級 ③（系統已知物理邊界與全桌遊通用之公私歸屬／防劇透硬性檢驗）**：
     - **🔴 已知系統限制（無場地地圖與空間移動）**：本系統專注於純文字無場地桌遊，**嚴禁依賴「場地地圖座標、切換房間／換地點觀看線索、實體感官或即時限時搶答」之規則**；凡劇本出現上述設計，AI 立即判定不符合系統並於修改報告中建議改寫為「非空間移動之純文字條件觸發或看板動作」；**（註：純文字拍賣之「自由喊價／公開競標」不屬即時反應搶答，系統合規接納並自動轉譯為「順時針輪流加價／Pass 之子回合，直到連續無人加價即成交」；純文字網格編號展示亦無空間移動，合規通過）**；
     - **🔴 全桌遊通用公私歸屬明確性與防劇透硬性檢驗**：① 凡原始劇本誤將隱藏真相、系統未公開資訊或私密身分寫入公開區，立即攔截並指明應移至隱藏／私密層；② **凡原始劇本或規則中記載之任何屬於玩家個人、陣營或系統之資訊、狀態、持有物、能力或設定，若未明確標示其能見度歸屬（全場公開／僅本人或特定對象私密／僅他人可見／僅系統知曉）且可能涉及隱藏情報或劇透風險，AI 嚴禁自行猜測歸入公開層，必須於審查報告攔截要求明訂歸屬邊界**！
  4. **不合規攔截報告 vs 合規自動精修與工具掛載（全面由 LLM 結構化輸出執行，嚴禁關鍵字比對）**：
     - **全 LLM 語意化解析原則**：劇本 4 層合規審查、去蕪存菁精修、判斷本局需掛載哪些 `System Tools`、動態決定看板群，以及將劇本內容拆解填入 `game_rulebook.json`、`agent_profiles.json` 與 SQLite 4 張表欄位，**100% 皆交由 LLM 結構化輸出（JSON Schema）語意理解完成，嚴禁使用脆弱的關鍵字或正則比對**（徹底杜絕如否定句「無多人會談」誤判或空行格式吞字問題）；
     - **不合規**：阻斷匯入並輸出結構化報告，清楚列出 **`missing_fields`（缺少的欄位與項目）** 與 **`required_modifications`（需修改或補充的具體原因與建議）** 供使用者修訂重傳；
     - **合規通過（單一來源精修一致原則）**：AI 先將整份原始劇本去除冗言贅字與重複段落，精修成唯一一份**系統標準精修劇本**；隨後系統僅按權限將內容**原封不動分流放置**至 `game_rulebook.json`、`agent_profiles.json` 及 SQLite 4 張核心資料表（待抽取／待分發物件庫、隱藏真相與題庫答案以 `owners = ["System"]`, `visibility = "system_only"` 歸入 `session_assets`；**絕不二次改寫**），並依本局劇本實際需求由 LLM 語意判斷勾選掛載 **`System Tools` 外掛工具 (`game_sessions.enabled_tools`)**（無需用到之工具如 `semantic_evaluator` 則不掛載，0 算力消耗）。

- **【附表：從系統 7 大核心功能反推之 AI 合規審查條件與硬性限制表】**：

| 系統功能模組 | 劇本若啟用此功能，AI 必須檢查其「具備哪些條件」（缺即報錯退回） | 系統硬性限制（踩到直接攔截要求改寫） |
| :--- | :--- | :--- |
| **① 基礎主循環與勝負終止** | • 總人數 $N \ge 2$（或合法「人數區間」，開局選定 $N$ 後：無特定角色遊戲直接建立 `Player_1..N`；具角色遊戲鎖死影響全局的核心角色、其餘開放由可選角色池自行挑選）<br/>• 必須具備明確的「獲勝／終止條件」與終止時機（達標當下立即中途停止，或等本輪結束再行停止結算）<br/>• 說明行動順序（未寫則告知系統預設順時針補底） | ❌ 不支援無任何終止條件的無限沙盒<br/>❌ 不支援即時搶答、限時反應速度、肢體或語氣判定 |
| **② 純文字非空間邊界** | • 所有探索、行動、情報獲取皆能透過純文字看板與宣告完成 | ❌ **嚴禁依賴場地地圖、空間座標移動、換房間看線索或實體圖形辨識** |
| **③ 多人會談子回合 (`START_GROUP_SESSION`)** | • **發起時機、單次人數範圍、是私人屏蔽還是公開會談**<br/>• **結論與執行方式**：若該會談需達成共同結論，必須寫明「**結論是由哪位代表玩家聲明／執行，還是透過表決方式決定**」（若無須結論則標明為純自由交流）<br/>• 未寫輪數上限時，提示系統預設 4 輪安全上限 | ❌ 不可要求對局中途無限自由加開新看板<br/>❌ 不可要求多組人同時並行非回合制聊天 |
| **④ 持有物／能力與數值資源 (`USE_HOLDING` / 數值)** | • **初始持有人 (`owners`)**（單人或多人共有）與初始能見度（公開 `public`／私密 `private`／僅他人可見 `others_only`）<br/>• **使用時機與次數約束**（單次消耗／每輪限一次／無限次；共有項目未寫預設單輪限一人代表）<br/>• **具體效果、對象範圍與數值規則**（使用後改變誰的狀態、怎麼加減數值、公開或私下生效） | ❌ 禁止規則提到某關鍵持有物卻全場沒人持有也未放入待解鎖庫<br/>❌ 禁止寫了持有物卻未在規則寫怎麼用（孤兒持有物） |
| **⑤ 暗中表態與同時決策** | • **參與對象、觸發時機、是否允許棄權 (`PASS`)**<br/>• **公開邊界**：結算公布時「哪些結果可公開」、「哪些私人隱私嚴禁公開」<br/>• 未寫平手規則時，提示系統預設三階段收斂仲裁 | ❌ 不可曖昧不清導致系統無法判斷結算時該具名還是匿名 |
| **⑥ 系統／公共空間層物件 (`session_assets`, `owners=["System"]`)** | • 區分**置於公共空間之物件（內容已公開 `visibility="public"` 或內容未知待揭露 `visibility="system_only"`，一律公布於 `turn_guidance.special_notices`，未知者不洩漏內容）**與**非公共空間且全場不知情之系統資料（待抽／待發物件庫 `status="in_vault"`、永不發放真相與標準答案 `status="system_locked"`，靜默存檔不提示）**<br/>• 若於對局中發放，須寫明供給方式（唯一單件／有限庫存／無限重複模板）、發放後之能見度（`private` / `public` / `others_only`）與抽取或觸發規則（`payload.dispatch_rule`，禁地圖移動）<br/>• 若有題庫或計分，必須附上**標準答案或給分標準** | ❌ 嚴禁將隱藏真相或角色秘密誤寫進 `(A) world_view` 或 `(B) 公開角色劇本`（防劇透） |
| **⑦ 淘汰／受限狀態 (`turn_status`)** | • **觸發進入與解除復原的條件**<br/>• **處於該狀態時為「略過行動、由機制實際跳過一次當下即自動復原 (`skip_round`，若規則屬退出本局剩餘回合則於換局復原)」、「永久淘汰休眠 (`eliminated`)」還是「仍保有特定動作 (`active` 搭配白名單)」** | ❌ 不可導致流程死鎖（如規則強制要求徹底出局者執行下一步） |

- **第二步：單一劇本檔案 (`script.md`) 結構化三大板塊規格（通用中性命名＋`other` 擴充槽）**：
  #### (A) 全局規則與系統設定部分 (Global & System Realm)
  1. **規模 (`scale`)**：遊戲主題與名稱、參賽人數（固定人數 $N \ge 2$ 或合法「人數區間」如 `2~4 人`、`5~10 人`）、角色名稱與 ID 名單（若具特定角色且為人數區間，標註須鎖死之核心必備角色與可供使用者挑選之選配角色池）。
  2. **故事與全局背景設定 (`story`)**：
     - *世界觀與桌面背景 (`world_view`)*：時代環境或桌面背景（無故事之純桌遊可填「無」）；
     - *待解鎖／待抽取之隱藏物件、事件或資訊庫 (`hidden_pool`)*：不在玩家手上的待分發物件、資源、事件或隱藏情報，明訂供給方式與抽取／發放規則（**不得依賴場地移動**），匯入 `session_assets`（`owners = ["System"]`, `visibility = "system_only"`, `status = "in_vault"`）；
     - *全局隱藏設定／核心真相 (`hidden_truths`)*：遊戲之全局隱藏真相或秘密設定（歸檔於 `session_assets`，`owners = ["System"]`, `visibility = "system_only"`, `status = "system_locked"`，對局中永不發放）。
  3. **規則 (`rules`)**：行動與發言法則、表態／決策與公開邊界（哪些可公開、哪些屬私人隱私嚴禁公開）、持有物與數值變更約束、計分或結算方式。
  4. **流程 (`phases`)**：階段劃分、多人會談時段限制、階段切換時機。
  5. **獲勝機制 (`victory`)**：陣營或個人通用勝利門檻、終止條件與終止時機（達標當下立即中途停止，或等本輪結束再行停止結算）。
  6. **題庫 (`questions`)**：任務題目、標準答案、分值（無則填「無」或留白）。匯入後**題目題幹與分值自動寫入動態開立之 `task_score_board` (`posts` 表) 供玩家查閱作答；標準答案則隔離存於 `session_assets`（`owners = ["System"]`, `visibility = "system_only"`, `status = "system_locked"`）**。
  7. **其他 (`other`)**：通用擴充欄位——凡特殊桌遊機制、數值計算公式、全域特例或隱藏系統資料皆填寫於此（匯入分流時，屬公開特殊規則者直接併入 `game_rulebook.json.rules`，屬隱藏機密者歸入 `session_assets` 系統倉庫）。

  #### (B) 公開角色劇本 (Public Character Realm，每位角色獨立一組)
  1. **人設與公開身分介紹 (`persona_and_intro`)**：姓名或玩家編號、表面公開角色設定、公開人際關係與表面背景（與 `public_status_and_history`、`other` 合併寫入 `public_profile.background` 與 `public_background` 鎖定欄位）。
  2. **初始公開狀態與經歷 (`public_status_and_history`)**：開局前之公開經歷或初始公開狀態（無則留白）。
  3. **公開持有物與公開目標 (`public_holdings_and_objectives`)**：公開持有物、初始公開資源與數值、表面公開目標（無則留白）。
  4. **玩家遊玩個性設定 (`player_personality`)**：手動填入玩家遊玩脾氣與風格（可留空），僅當前端 `user_enabled_options` 手動勾選 `"auto_fill_player_personality"` 時由 AI 補齊留白處，生成公開欄位 `playstyle_persona`（全場公開；若留白且未勾選則於 `agent_profiles.json` 中省略該欄位）。
  5. **其他 (`other`)**：公開角色擴充欄位（無則留白）。

  #### (C) 角色劇本秘密部分 (Private Secret Realm，每位角色獨立一組)
  1. **秘密目標與個人獲勝條件 (`secret_objectives`)**：個人專屬獲勝條件或陣營暗線目標（寫入 `private_profile.objectives`）。
  2. **私密持有物與專屬能力 (`private_holdings`)**：私密或反向盲持之持有物、隱藏身分或專屬能力，標註持有人 (`owners`)、能見度（`private` / `others_only`）與使用約束（寫入 `session_assets`；`private` 導出至 `private_profile.holdings_and_status`，`others_only` 導出至 `others_only_holdings`）。
  3. **私密背景、隱藏事實與開局專屬情報 (`private_background_and_intel`)**：個人隱藏事實、開局單向或模糊視野情報（與 `other` 合併寫入 `private_profile.background`）。
  4. **對其他人的初始私下看法 (`views_on_others`)**：開局預填至心智筆記【區塊 A】之 `views_on_each_player` 中（Key 統一使用對方 `agent_id`），**不重複寫入 `private_profile.background`**（無則留白）。
  5. **其他 (`other`)**：私密角色擴充欄位（無則留白）。

- **第三步：核心雙檔案架構（`game_rulebook.json` ＋ 公私對稱 `agent_profiles.json`）與 `session_assets` 統一物件帳本（含系統倉庫與公共空間物件）**：
  1. **單一精煉規則書 `game_rulebook.json`（機制核心與所有玩家共享同一份規則，固定萬用強硬三公理 100% 跨桌遊適用）**：
     - 包含 `core_axioms`（三條固定寫死、不預設「陣營」且根治 AI 輕信之萬用強硬公理）：
       1. **【系統真實公理】**：系統機制 (`System`) 發布之公告、本規則書與角色 Profile 標示之客觀資訊為 100% 絕對真實。
       2. **【預設高度懷疑與依 Profile 自主權衡公理】**：默認場上所有其他玩家的言論皆不可輕信，極可能帶有策略性說謊、隱瞞、偽裝或誤導，你必須抱持強烈懷疑並對照看板歷史反覆查證言行矛盾；在以達成自身獲勝條件為最高前提下，你須綜合依據 `agent_profiles.json` 中可用的客觀資訊（雙方公開與私密背景、目標、遊玩個性、持有物與狀態）以及規則書，自主判斷每位玩家與你的利害關係，對不同對象彈性採取合作、利用、防備、施壓或欺騙等最有利之立場與應對方式，切勿無條件輕信任何人。
       3. **【獲勝導向公理】**：你的一切思考與行動皆以達成你的獲勝目標為最高前提。
     - 其餘固定欄位：`world_view`（選填，無則省略）、`phases`、`rules`（含劇本 `(A) 7. other` 中屬公開之特殊規則）、`victory_conditions`（**不放 `game_title`，遊戲名稱僅存於原劇本檔與 `game_sessions.script_name`**）；
     - **所有欄位皆完整輸入給玩家**，每輪直接由 Step 0 載入永不沉底；**開局時系統不發布任何「開局敲鐘公告」、規則牆或角色簡介貼文**，直接進入第一位玩家之回合（若有題庫則僅於 `task_score_board` 預置題幹與分值）。
  2. **公私完全對稱之 `agent_profiles.json`（靜態表 ＋ 動態帳本「玩家名下」合併快照，寫入事件驅動同步）**：
     - 基礎公開識別與個性（🌐 全場公開）：`agent_id`、`display_name`、`playstyle_persona`（純文字，選填：若 `(B) player_personality` 留白且未勾選 `auto_fill_player_personality` 則省略）；
     - `public_profile`（🌐 公開層 — 全場可見）與 `private_profile`（🔒 私人層 — 僅本人可見）結構完全相同，皆含：
       - `background`（開局靜態鎖死不改動）、`objectives`（開局靜態鎖死不改動）；
       - `holdings_and_status`（動態陣列：僅匯出 `session_assets` 中 `owners` 包含該玩家之紀錄，絕不與 `owners = ["System"]` 的系統／公共空間層重疊；每筆統一採 5 核心通用欄位：`id`、`title`、`effect_or_content`、`status` [`"available" | "cooldown" | "exhausted"`]、選填 `payload`。`visibility == "public"` 進 `public_profile.holdings_and_status`；`visibility == "private"` 進 `private_profile.holdings_and_status`。**導出給玩家時，系統自動過濾所有僅供後端機制內部使用之管理鍵，包含 `supply_mode`、`dispatch_rule`、`group`、`template_id`、`task_id`、`in_public_space` 等，僅保留與遊玩相關之屬性如 `amount`、`cooldown` 等，空則省略 `payload`**）；
     - **`others_only_holdings`（🙈 反向盲持選填區 — 與 `public_profile` / `private_profile` 並列；僅當該玩家持有 `visibility == "others_only"` 物件時才出現，無此類物件之桌遊直接省略）**：採用與上述完全相同之 5 核心通用欄位；Step 0 直接由 `agent_profiles.json` 組裝 Prompt（**玩家零資料庫存取權限，對資產表 0 查詢**）——給**其他玩家**看時完整明文保留，給**持有人本人**看時自動將此區每筆物件遮罩為僅保留 `id`、`status` 與盲持占位標示（隱藏 `title` / `effect_or_content` / `payload`），確保本人可憑 `asset_id` 合法操作且零劇透；
     - **寫入事件驅動 ＋ 讀取零比對機制（零浪費、零髒讀）**：不額外維護複雜記憶體快取，亦不每輪查表比對有無變動。純聊天輪次完全不呼叫 `state_mutator` 或 `numeric_calculator`（對資產表 **0 查詢**、對 `agent_profiles.json` **0 寫檔**）；唯有當持有物或數值實際發生異動而觸發 `state_mutator` / `numeric_calculator` 完成 SQLite 更新時，才於同一函式結尾順手覆寫一次 `agent_profiles.json`。
  3. **統一物件與系統帳本兩大歸屬層管理（全面歸入 `session_assets`，100% 跨桌遊通用）**：
     - **🔒 無語意中性流水編號 `id` 防劇透鐵律**：系統為所有物件配發 `session_assets.id` 時，**一律採無語意中性流水編號（如 `item_001`、`item_002`...），嚴禁將顏色、數值、真實身分或秘密內容編碼進 `id` 字串**；對於隨機物件庫，**發配編號前須先由 `random_engine` 徹底打亂順序再依序編號**，杜絕從編號區間反推隱藏內容！公開物件與他人可見之盲持物件會同時呈現 `id` 與明文 `title`，故玩家一看即知該 `id` 代表什麼，完全不影響辨識。
     - **層級一：系統／公共空間層 (`owners = ["System"]`，不屬任一玩家個人持有、絕不進 `agent_profiles.json`)**：
       - **置於公共空間之物件（不論內容已公開 `visibility = "public"`，或內容尚未揭露／未知 `visibility = "system_only"`）**：統一存於 `session_assets`，並**公布於 `turn_guidance.special_notices`**（內容已公開者註明其 `title` / 內容與 `asset_id`；內容未知者**屏蔽 `title` 與內容**，僅公告其存在、數量或中性 `asset_id`，絕不洩漏隱藏內容；待對局中揭露時直接原地將 `visibility` 由 `"system_only"` 改為 `"public"` 即可，不額外洗版發貼文）；
       - **公開棄置區 vs 暗棄置區 (`status = "discarded"`)**：若劇本規定已棄置物件為全場公開可隨時查閱，設為 `owners = ["System"], visibility = "public", status = "discarded"` 並由機制整理呈現於 `turn_guidance.special_notices` 防止長下文漏數；若為不可查閱之暗棄置區，設為 `visibility = "system_only", status = "discarded"` 靜默存檔不提示；
       - **非公共空間且全場皆不知情之純系統隱藏資料 (`visibility = "system_only"`)**：存放未觸發或待抽取之隱藏物件庫（`status = "in_vault"`）、終局真相與題庫答案（`status = "system_locked"`）以及全場無從察覺之系統暗記狀態——**直接靜默存於 `session_assets`，不做任何提示**。
     - **層級二：玩家持有層 (`owners` 含玩家 ID，唯一匯出至 `agent_profiles.json` 之層級)**：
       - 唯一物件自系統發放給玩家時無須跨表搬家或刪除：直接原地更新同一筆紀錄之 `owners` 為目標玩家、`visibility` 為 `"public"`（全場可見）、`"private"`（僅本人可見）或 `"others_only"`（僅他人可見、本人見遮罩與中性 `id`）、`status` 為 `"available"`，並順手同步 `agent_profiles.json`（若為無限重複模板 `payload.supply_mode == "repeatable"` 則自動複製出帶流水號之新實例 ID，如 `item_001__1`）。

- **規則缺失防呆與預設補底機制**：
  1. *缺行動順序* ➔ 預設玩家序號順時針依序行動；
  2. *缺會談時限與收束規則* ➔ 預設最多 4 輪安全上限；**表決 100% 是劇本需要才啟動**（自由會談達上限直接由系統結束回主線；唯有劇本規定須共同決議且無共識時才引導表決）；
  3. *缺平手處理* ➔ 首輪平手 ➔ 二輪限縮僅能選第一輪平手選項 ➔ 三輪由 Python `random` 隨機裁決；
  4. *缺題庫* ➔ 自動不開 `task_score_board`；
  5. *缺淘汰／受限細節* ➔ 預設全員正常推進；僅徹底無可用動作 (`eliminated`) 者 0 Token 永久休眠。

---

### 模組 2：純機制核心約束、5 大通用基礎動作與按需掛載之 7 大本質通用 `System Tools` 工具箱 (Mechanism Constraints, 5 Core Universal Actions & 7 On-Demand System Tools)

- **需求代碼**：`FRD-02`
- **5 大最通用基礎動作設計（所有純文字桌遊皆由此 5 動作搭配「功能看板 ＋ `action_payload` ＋ `System Tools`」延伸）**：
  系統捨棄針對特定桌遊的冗餘動作列舉，所有桌遊操作統一收斂為 **5 個最通用基礎動作**：
  1. **`POST`（發文／宣告／檯面操作／提交）**：在指定功能看板發表純文字內容，或結合 `action_payload` 執行該看板定義之任何專屬互動（例如：在公開操作板 `POST` 搭配 `{"amount": 50}` 提交數值出價；在答題板 `POST` 搭配 `{"task_id": "Q1", "answer": "..."}` 作答；在個人私人板 `POST` 搭配 `{"choice": "Player_4"}` 提交暗中決策）；可見範圍完全由看板屬性（或系統鎖定之子回合）決定，無須填 `visible_to`；
  2. **`WHISPER`（單發定向屏蔽悄悄話 — 只要規則未明文禁止私聊，主討論板預設一律開放）**：在主討論板 (`public_stream`) 對 1 或多位指定對象發送單則屏蔽悄悄話（不暫停主線輪次），於 `action_payload` 填寫 `{"targets": ["Player_2", ...]}`（禁含 `"ALL"`），後端寫入 `posts.visible_to` 前自動補齊 `[author_id, ...targets, "System"]` 並去重；唯有劇本明文規定「僅限公開討論／禁止私聊」或處於系統鎖定之會談子回合中時，才從 `allowed_actions` 白名單移除；
  3. **`USE_HOLDING`（使用／亮出／打置／轉移持有物或操作公共物件）**：凡牽涉資料庫 `session_assets` 帳本審查（`owners` 歸屬、可用狀態、冷卻次數、公開亮出、持有人轉移或操作公共物件）之動作，統一執行 `USE_HOLDING` 並於 `action_payload` 填寫單件 `{"asset_id": "..."}` 或多件整體組合陣列 `{"asset_ids": ["...", "..."]}`（同時相容打包組合操作／支付與同輪多動作連擊）；
  4. **`START_GROUP_SESSION`（發起多人會談子回合 — 僅當掛載 `sub_loop_controller` 時於主討論板開放）**：於主討論板執行 `START_GROUP_SESSION` 並於 `action_payload` 指定 `{"participants": ["Player_1", "Player_2"], "is_private": true/false}`，暫停主線進入連續對話子回合——若 `is_private: true` 則子回合期間系統自動鎖定 `posts.visible_to` 為受邀名單＋`"System"`（且白名單不含 `WHISPER`，徹底杜絕偷改對象）；若 `is_private: false` 則全場可見 (`["ALL"]`) 但限定受邀成員連續交鋒！*(會談產出結論後，落實「看板功能單一分離原則」：需發動技能或暗中提交結論者前往個人專屬私人看板；需公開宣布結論或執行檯面操作者前往對應功能看板)*；
  5. **`PASS`（主動放棄本步行動或保持沉默）**：僅在劇本與當前階段規則允許略過時，出現在該看板之 `allowed_actions` 白名單中。

- **【雙軌功能控制：系統自動按需掛載之 7 大本質通用 `System Tools` (`enabled_tools`) ＋ 前端手動勾選清單 (`user_enabled_options`)】**：
  - **軌道 A：系統依劇本需求自動掛載之 7 大本質通用工具箱 (`game_sessions.enabled_tools`)**（未掛載工具整場 0 呼叫、0 算力、0 掃描消耗；已掛載工具可於同一動作自由疊加串聯調用；而「勝負終止與死鎖檢查」屬機制主循環每局必跑之常駐心臟，不列為外掛工具）：

| 工具代號 (`tool_id`) | 底層引擎 | 不可再拆之通用設計原則與掛載時機 |
| :--- | :--- | :--- |
| **1. `numeric_calculator`**<br/>（通用數值與計數運算工具） | 🐍 **Python**<br/>(0 Token) | **一切涉及數字加減乘除、餘額防透支、比大小排序、以及輪次／倒數／上限計數之情形**（舉凡資源點數、積分、競價數值、物件數量、生命值、狀態持續輪數倒數、冷卻輪數、多人會談輪數計數皆統一由本工具精準運算）。劇本含任何數值、積分或輪次倒數規則時掛載。 |
| **2. `random_engine`**<br/>（通用真隨機與抽樣工具） | 🐍 **Python `random`**<br/>(0 Token) | **一切涉及不可預測隨機性之情形**（隨機數產生 `randint`、順序洗亂 `shuffle`、從未知物件庫無放回抽樣 `sample`、隨機選位、平手第三輪真隨機裁決）。劇本具隨機元素或可能觸發平手隨機裁決時掛載。 |
| **3. `batch_collector`**<br/>（通用批次收集與同步結算工具） | 🐍 **Python**<br/>(0 Token) | **一切需要「先暗中或同步收齊多人輸入、待全員交齊後再一次性統計／比對／過濾隱私公布」之情形**（涵蓋同時出價、同時暗中提交、表決、共同決議等；若劇本自訂平手規則則優先依劇本執行，未寫才套用預設三階段收斂，並以零 LLM Python 確定性模板發布零洩密 `SYSTEM_NOTICE` 結算紀錄）。劇本含同時暗中行動或批次表決時掛載。 |
| **4. `state_mutator`**<br/>（通用結構化狀態異動與同步工具） | 🐍 **Python**<br/>(0 Token) | **一切需要原子修改資料庫結構化狀態欄位並寫回 `agent_profiles.json` 之操作**（涵蓋持有物 `owners` 轉移、`visibility` 切換 `system_only ⇄ private ⇄ public ⇄ others_only`、`status` 變更 `available / cooldown / exhausted / in_vault / discarded` 與大輪次批次重置、以及玩家三態行動狀態 `turn_status` [`active / skip_round / eliminated`] 更新與跳過復原；僅在實際 SQLite 異動成功後順手同步覆寫 `agent_profiles.json`）。劇本含動態持有物或角色狀態變更時掛載。 |
| **5. `sub_loop_controller`**<br/>（通用子回合與主線堆疊控制工具） | 🐍 **Python**<br/>(0 Token) | **一切需要「暫停主線順序（壓入堆疊 Stack）、切入指定幾位玩家之連續互動子回合、結束後自動彈回原本主線」之情形**（統一涵蓋 `START_GROUP_SESSION` 私人屏蔽／公開多人會談子回合，以及劇本規定之被動響應插話）。劇本含多人會談或被動插話機制時掛載；未掛載時主循環純單線執行，0 堆疊檢查。 |
| **6. `secret_vault_dispatcher`**<br/>（通用系統隱藏物件庫巡邏與分發工具） | 🐍 **Python**<br/>(0 Token) | **「開局靜態存檔」與「對局中每回合巡邏」解耦**：僅當 `session_assets` 中系統／公共空間層 (`owners = ["System"]`) 包含「對局中會被抽取／發放之隱藏項目 (`status = "in_vault"`)」或「需幕後核對之題庫標準答案」時，才掛載本工具進行對局中巡邏與分發；若僅存放供終局復盤用之真相 (`status = "system_locked"`)，則開局靜態封存即可，**不掛載本工具（對局期間 0 巡邏）**。 |
| **7. `semantic_evaluator`**<br/>（通用無狀態自然語意判斷工具） | 🧠 **按需 LLM**<br/>(`evaluate_semantic_rule`) | **一切無法僅靠程式欄位或數值比對、必須理解「玩家自然語言內容」方能做出判定之情形**（問完即忘之無狀態純函式：輸入 `rule_condition`, `context_text`, `expected_output_schema`，回傳嚴格 JSON 供 Python 執行）。**僅當劇本確實包含自然語言條件時才掛載啟用**（無則徹底關閉，0 算力消耗），且可與上述 6 個 Python 工具自由疊加調用！ |

  - **軌道 B：人類研究員於前端手動勾選之選配功能清單 (`game_sessions.user_enabled_options`)**：
    由使用者在開局面板直接勾選所需 function 名稱放入清單，無需系統自動猜測：
    1. `"auto_fill_player_personality"`：勾選時，針對劇本 `(B) player_personality` 留白或簡略處呼叫 AI 補齊純文字公開遊玩個性 (`playstyle_persona`)；未勾選則直接使用劇本原文或留白（0 開局個性生成 Token）；
    2. `"auto_generate_final_report"`：勾選時，對局結束自動呼叫 `ReportAgent` 生成長篇終局復盤報告；未勾選則僅保存完整對局資料，待需要時再手動點擊生成。

- **【最高機制核心之循序 `if` 關卡檢驗管線：通用五大物理法則】**：
  ```python
  def inspect_and_commit_turn_actions(actions_list, mind_notes_draft, session_rules, turn_guidance, enabled_tools, retry_count=0):
      # Pre-Action 事前守門（僅攔截系統／物理硬性違規；凡屬劇本明訂之「規則內可檢舉／即刻罰則犯規」則不駁回，直接放行提交至 Post-Action 結算懲罰）
      # 建立記憶體臨時模擬帳本 (working_ledger)，對同回合 actions_list 中所有動作執行累計資源與物件可用狀態檢核，防止多動作合計超過實際資源或重複消耗同一受限物件
      working_ledger = snapshot_player_and_public_assets_in_memory(session_id, current_agent_id)
      for action in actions_list:
          if not check_principle_1_authority_and_compliance(action, session_rules, turn_guidance):
              return reject_with_feedback(
                  actions_list, retry_count, session_rules,
                  reason="違反原則1：時序不符 / 角色狀態受限 / board_id 不在 available_boards 內 / action_type 不在該看板 allowed_actions 白名單內"
              )
          if action_touches_assets_or_numbers(action) or ("state_mutator" in enabled_tools or "numeric_calculator" in enabled_tools):
              if not check_and_deduct_in_working_ledger(action, working_ledger, session_rules, enabled_tools):
                  return reject_with_feedback(
                      actions_list, retry_count, session_rules,
                      reason="違反原則2：非合法持有人或未授權之公共物件操作 / 物件狀態非 available / 同回合多動作合計超過持有資源餘額或重複消耗受限物件"
                  )
      if not check_principle_4_mandatory_phase_action(actions_list, session_rules, turn_guidance):
          return reject_with_feedback(
              actions_list, retry_count, session_rules,
              reason="違反原則4：未完成本步引導包規定之強制義務動作"
          )

      # 事前三道 if 全數通過 ➔ 單一 SQLite Transaction 原子提交：
      # 1. 寫入玩家 posts、持久化 mind_notes 並追加 1 筆 history、更新 game_sessions.runtime_state 斷點
      # 2. last_read_post_id 推進並停留於本次玩家自身合法提交之最後一則貼文 ID（嚴格早於下方 Post-Action 可能寫入之 SYSTEM_NOTICE）
      # 3. 僅實際異動物件/數值時由 state_mutator / numeric_calculator 順手覆寫 agent_profiles.json
      committed_posts = atomic_commit_posts_mind_notes_runtime_and_python_tools(actions_list, mind_notes_draft, enabled_tools)

      # Post-Action 事後結算（所有非必跑模組皆依 enabled_tools 按需調用，未掛載即跳過）
      for post in committed_posts:
          if "semantic_evaluator" in enabled_tools:
              run_semantic_evaluator_if_applicable(post, session_rules)
          if "secret_vault_dispatcher" in enabled_tools:
              scan_and_dispatch_secret_vault(post, session_rules, enabled_tools)
          if "sub_loop_controller" in enabled_tools:
              handle_group_session_or_reaction_interrupt(post, session_rules)

      # 常駐核心主循環（原則 5）：統一勝負終止判定與死鎖熔斷（每局必跑，不屬外掛工具）
      # 依劇本規則支援「達標當下立即中途停止」或「待本輪結束再行停止結算」，統一寫入 winners 並結束
      if check_principle_5_victory_or_termination(session_rules):
          return finish_game_and_enter_debriefing()
      elif check_principle_5_deadlock(session_rules):
          resolve_deadlock_fallback(session_rules)

      if turn_guidance.has_remaining_approved_steps(actions_list):
          return keep_current_agent_for_next_guided_step()
      return advance_to_next_agent_by_dynamic_order()
  ```

- **【先審核通過、最後一次原子提交寫入 (`Atomic Commit After Validation`) 與重試防重複原則（區分「系統硬性違規」vs「規則內犯規罰則」）】**：
  - 玩家每次思考回傳之 JSON（含 `mind_notes` 草稿與 `actions`）僅暫存於執行記憶體，**在尚未通過循序 `if` 關卡審查前，絕對不寫入資料庫（不寫 `posts`、不覆寫 `mind_notes`、不追加 `mind_notes_history`、不更新 `last_read_post_id`）**；
  - **系統與物理硬性違規（事前駁回重試，0 寫入）**：凡屬填錯看板 `board_id`、使用白名單外 `action_type`、操作非自身持有或不可用之 `asset_id`、數值餘額透支、JSON 格式缺欄等系統級違規，直接丟棄該次記憶體草稿（資料庫完全未被改動，自然 100% 停留在上一輪乾淨版本），並帶回上一輪 `mind_notes` 與錯誤原因 `rejection_feedback` 供玩家重試（上限 `MAX_ACTION_RETRY = 2`；達上限僅當白名單含 `"PASS"` 才降級 `PASS`，否則合規保底）；
  - **遊戲規則內定義之「可檢舉／即刻罰則行為」（放行提交 ➔ 事後結算懲罰）**：若劇本明文規定某犯規行為附帶**遊戲內懲罰或對手質疑機制**（例如規則允許冒險作出違規宣告待對手質疑受罰，或給出違規自然語言提示即直接作廢本回合並送對手得分），則**不給予免費重試**，直接通過事前審核提交至看板，再由 Post-Action 工具（如 `semantic_evaluator` / `sub_loop_controller`）依劇本規則立即執行懲罰或開啟質疑流程；
  - **唯有全部事前 `if` 關卡審核通過後**，才一次性原子提交：`posts` 寫入 ➔ 執行 Python 工具與同步 `agent_profiles.json` ➔ 持久化最終版 `mind_notes` 並追加 1 筆至 `mind_notes_history` ➔ 落庫 `game_sessions.runtime_state` ➔ **將該玩家之 `last_read_post_id` 推進並停留在本次玩家自身合法提交之最後一則貼文 ID（嚴格早於隨後 Post-Action 才產生的任何 `SYSTEM_NOTICE`，確保玩家下一輪能於未讀動態區看到事後系統回饋）**。
- **步數、大輪次與 `skip_round` 重置原則**：預設 `SINGLE_TURN_COMPLETE` 單次輸出完成，僅必要多步時設為 `MULTI_STEP_GUIDED`；大輪次切換時，由 `state_mutator` 自動將 `session_assets` 之 `cooldown` 批次重置回 `available`（並順手覆寫 `agent_profiles.json`）。而 `player_meta_personas.turn_status == 'skip_round'` **不在大輪次切換時一刀切洗掉**（防尾家對首家施放跳過效果在換輪瞬間失效），改為**由機制核心在實際輪到該玩家並完成跳過（0 Token）的當下立即自動重置回 `'active'`**（若劇本明訂為退出本局剩餘全部回合之情境，則依劇本契約於該局結束切換新局時重置）。

---

### 模組 3：公私對稱儲存、私人看板互動與統一物件及系統倉庫帳本 (Symmetric Profile, Private Board & Unified Asset Ledger)

- **需求代碼**：`FRD-03`
- **公私對稱分流與即時同步原則**：
  - 每位玩家的 `public_profile`（背景、目標、持有物與狀態）與 `playstyle_persona`（純文字遊玩個性）全場公開；結構完全對稱的 `private_profile` 僅本人於 Step 0 載入；
  - **【個人專屬私人看板 (`1-on-1`, `membership = [agent_id, 'System']`)】** 不存放遊玩個性或靜態人設，專職用於對局進行時的：① 玩家暗中發動個人／共有持有物或專屬能力 (`USE_HOLDING`)、② 玩家向系統提交暗中表態或決策 (`POST`)、③ 系統 (`System`) 僅於產生實質私密結算結果（如查驗回饋、新解鎖私密資訊、任務個人計分結果）時以零 LLM Python 模板寫入私密 `SYSTEM_NOTICE`（**嚴禁寫入「已收到提交」等無意義收件回執貼文**）；
  - **【統一物件帳本 (`session_assets`) 之兩大歸屬層隔離職責（僅機制核心可存取，玩家零資料庫權限）】**：
    - **① 系統／公共空間層 (`owners = ["System"]`，絕不進 `agent_profiles.json`)**：凡**此刻仍置於公共空間**之動態物件（包含內容已公開 `visibility = "public"`、**公開可查閱之棄置區 `visibility = "public", status = "discarded"`**，以及內容尚未揭露／未知 `visibility = "system_only"` 且 `payload.in_public_space == true`）一律存於本表並由機制即時組裝公布於 **`turn_guidance.special_notices`**（未知內容者屏蔽 `title` 與內容，僅公告存在、數量與中性 `asset_id`；註：一次性公開揭露之純文字線索／事件本文走 `posts` `SYSTEM_NOTICE` 留存歷史，不重複塞進 `special_notices`）；凡**不在公共空間且全場皆不知情**之系統資料（未觸發庫存 `in_vault`、終局真相與標準答案 `system_locked`、暗棄置區 `system_only + discarded`、系統暗記狀態）直接靜默存放於本表，**不做任何提示**。
    - **② 玩家持有層 (`owners` 含玩家 ID，匯出至 `agent_profiles.json`)**：支援 `public`（進 `public_profile.holdings_and_status`）、`private`（進 `private_profile.holdings_and_status`）與 `others_only`（進選填區塊 `others_only_holdings`，無則省略；對他人完整明文、對持有人本人自動遮罩內容僅保留 `id` 與 `status`，玩家只讀 JSON 檔零資料庫存取權限）。
- **後端原子帳本 (`session_assets`) 之寫入事件驅動同步機制**：
  - 系統採用「寫入事件驅動 ＋ 讀取零比對」架構（不維護複雜記憶體快取、不每輪查表比對有無變動）：純聊天輪次對資產表為 **0 查詢**、對 `agent_profiles.json` 為 **0 寫入**；唯有當 `state_mutator` 或 `numeric_calculator` 實際完成 SQLite 寫入異動（抽取發放、放置至公共空間、消耗、大輪次重置、持有人轉移、數值加減或私密轉公開亮出）時，才於同一函式結尾順手同步覆寫 `agent_profiles.json`，使下一位玩家於 Step 0 直接讀取即為 100% 最新乾淨狀態。

---

### 模組 4：功能單一分離原則與 LLM「功能與屬性聯合判斷」動態造版架構 (Single-Purpose Board Separation & LLM-Driven Dynamic Board Synthesis)

- **需求代碼**：`FRD-04`
- **最高造版原則 — 【看板功能單一分離、乾淨舒適，且僅討論板開放 `WHISPER`】**：
  - **為什麼要開不同的看板？** 核心目的是**清楚區分不同遊戲功能、保持每個看板乾淨舒適，絕不讓同一個看板混雜多種不同性質的行為**（例如嚴禁在同一個看板一邊自由討論聊天、一邊發動個人技能或執行專屬檯面操作／答題／數值競價）！
  - **多公開看板下之屏蔽唯一入口原則**：在所有公開看板之中，**唯有負責「討論與會談」之看板（預設即 `public_stream`）開放 `WHISPER`（只要規則未明文禁止私聊，一律預設可用）與 `START_GROUP_SESSION`**；其他公開功能看板（公開檯面操作、任務答題板等）之白名單一律不含 `WHISPER`，讓玩家透過 `turn_guidance.available_boards` 一眼即知悄悄話的唯一入口，絕不混淆！
  - 機制核心驅動 LLM 聯合評估劇本的「功能意圖」與「屬性邊界（全場公開 / 單人專屬 1-on-1）」，為每種獨立遊戲功能開立職責單一的專屬看板與 `BoardPolicy`（開局造版一次定案，對局中途不加開新看板）。
- **收斂為「4 大經典純互動看板能力庫」作為 AI 提示詞之 Few-Shot 參考基準（僅供格式參考，非必開清單）**：
  1. `public_stream` (公開主討論與會談範本)：專供公開對話交流、系統結算公告、單發屏蔽悄悄話 (`WHISPER`)，以及透過 `START_GROUP_SESSION` 發起之多人連續會談；
  2. `private_item_board` (個人專屬私人行動板範本，`membership=[agent_id, 'System']`)：專供個人暗中發動持有物／能力 (`USE_HOLDING`)、提交暗中決策 (`POST`) 與接收系統私密結算結果；
  3. `public_card_board` (公開檯面專屬操作板範本)：專供與自由聊天分離之公開檯面互動（如公開打置／亮出持有物、公開數值競價、公共資源操作等）；
  4. `task_score_board` (任務與進度專屬板範本)：專供任務題目認領、作答與進度展示。
- **看板三大生命週期形態**：永久常駐型 (`PERMANENT`)、週期休眠/重啟型 (`CYCLICAL`)、單次時效唯讀封存型 (`ONE_SHOT` ➔ `READ_ONLY`)。

---

### 模組 5：系統主動事件觸發、多層級定向分發與嚴禁詢問規則原則 (System-Driven Multi-Tier Dispatch & Zero-Query Execution)

- **需求代碼**：`FRD-05`
- **互動邊界與 `posts` vs `special_notices` 通用單一分界原則（以「是否累積歷史」為唯一判斷依據；零關主 Agent、零雜訊貼文）**：
  - 所有規則已於匯入精修完成並放進 `game_rulebook.json`，每步合法看板與動作白名單亦透過 `turn_guidance` 直接傳入，不開放玩家向系統詢問規則；
  - **【通用核心判斷原則（跨所有桌遊適用，不限以下舉例）】**：無論未來遇到任何新桌遊機制或新事件類型，決定資訊該進 `posts` 表或 `turn_guidance.special_notices` 的**唯一通用標準**為——**「這筆資訊是否需要『累積歷史紀錄』並讓玩家跨輪回顧查證（且須追蹤各自已讀／未讀）？」**
    1. **需要累積歷史 ➔ 寫入 `posts` 表（永久時間線歷史紀錄，靠各玩家 `last_read_post_id` 獨立追蹤已讀／未讀）**：凡發生後須留存於全場或個人時間線供跨輪回顧查證之有意義事件，一律寫入 `posts` 表——包含 ① 玩家 5 大基礎動作貼文，以及 ② **零 LLM、純 Python 確定性模板寫入之客觀系統歷史事件 (`author_id = "System"`, `action_type = "SYSTEM_NOTICE"`)**（常見例：官方批次結算／平手裁決／規則內犯規罰則、公開新揭露線索／事件本文、個人私人板之實質私密查驗或解鎖結果、開局預置之任務題庫題幹等）；
    2. **不累積歷史（僅對當下有效，過期或狀態改變即更新／消失）➔ 放入 `turn_guidance.special_notices`（當下回合記憶體一次性傳入）**：凡僅服務於本步決策、無須留存在過去輪次歷史中之即時資訊，一律放入 `special_notices`（常見例：本步強制／選用動作指引、合法目標限縮、子回合／平手／分步提醒，以及此刻仍存在於公共空間之 `session_assets` 動態物件即時盤面快照等）；
    3. **不具實質資訊價值的純程序雜訊 ➔ 兩邊一律不寫**：嚴禁寫入開局敲鐘公告、無意義收件回執（「已收到提交」）、每輪點名催促或終局重複寫板宣告。
- **多層級定向分發機制（零重複、自動追蹤已讀）**：當本局掛載 `secret_vault_dispatcher` 且 `session_assets` 中系統隱藏庫項目 (`owners = ["System"]`, `visibility = "system_only"`, `status = "in_vault"`) 命中抽取或發放條件時，機制核心直接於同一張表原地更新 `owners`、`visibility` 與 `status`：
  - **定向私發給特定玩家**：將 `owners` 改為目標玩家、`visibility` 改為 `"private"`（或 `"others_only"`）、`status` 改為 `"available"`，順手覆寫 `agent_profiles.json`，並於該玩家之個人專屬私人看板 (`private_Player_X`) 以零 LLM Python 模板寫入私密 `SYSTEM_NOTICE`（透過該玩家自身 `last_read_post_id` 確保下輪於未讀區看到）；
  - **公開揭露一次性資訊／線索給全場**：維持 `owners = ["System"]`、將 `visibility` 原地改為 `"public"`、`status` 改為 `"available"`，並以零 LLM Python 模板在公開主討論板 (`public_stream`) **寫入一次 `SYSTEM_NOTICE` 永久留存於 `posts` 歷史**——每位玩家各自靠自己的 `last_read_post_id` 判斷是否已讀（首次讀到出現於「🔥本輪最新未讀動態區」，之後自動歸入「過往已讀歷史區」），**不將一次性長文線索每輪重複塞進 `turn_guidance.special_notices`**；
  - **置於公共空間之動態可操作／可查詢物件**：`turn_guidance.special_notices` 專職作為**「當下這一刻之公共空間即時盤面快照」**（僅動態列出此刻仍存在於公共空間之物件現況，如待抽物件庫剩餘數量、公開棄置區清單、公共進度數值、當前檯面可操作之公開或未知物件與中性 `asset_id`；物件離開公共空間即自然從快照消失，無須追蹤已讀）；若為無限重複模板則複製出新流水號實例 ID。

---

### 模組 6：角色雙層鎖定、`agent_profiles.json` 生成與「手動優先 ➔ AI 補齊」玩家純文字個性架構 (Dual-Layer Profile & Pure-Text Playstyle)

- **需求代碼**：`FRD-06`
- **物理雙層鎖定**：
  1. **角色劇本設定層 (`public_profile.background` & `private_profile.background` — 100% 鎖死劇本，AI 零改寫)**：嚴禁 AI 自行編造年齡、國籍、職業或額外背景。
  2. **玩家遊玩個性層 (`playstyle_persona` — 全場公開純文字)**：優先讀取 `(B) player_personality` 手動設定；僅當研究員於 `user_enabled_options` 手動勾選 `"auto_fill_player_personality"` 時，方針對留白或簡略處由 AI 生態平衡補全一段純文字遊玩個性，嚴禁偷看 `(C)` 秘密部分。

---

### 模組 7：玩家極致精簡 4 大輸入、行動引導包 (`turn_guidance`) 與輸出 JSON 完整欄位規格及 4 步驟思考閉環 (Agent Turn I/O Contract & 4-Step Reasoning Loop)

- **需求代碼**：`FRD-07`
- **單次呼叫極致精簡 4 大輸入架構（同視窗一次性輸入，零重複）**：
  1. **【輸入塊 1：單一精煉規則與公理書 (`game_rulebook.json`)】**：含固定萬用強硬三公理 `core_axioms`、`world_view`（無則省略）、`phases`、`rules`（含公開特例）、`victory_conditions`（機制核心與所有玩家讀取完全同一份）。
  2. **【輸入塊 2：公私對稱且即時同步之角色檔案 (`agent_profiles.json` 依視角分流視圖，零資料庫存取)】**：本人完整（`agent_id`, `display_name`, `playstyle_persona`, `public_profile`, `private_profile`；**若含 `others_only_holdings` 則組裝本人視圖時自動將該區每筆遮罩僅留 `id` 與 `status`**；**若純公開桌遊使本人 `private_profile` 三欄全空，組裝 Prompt 時直接省略不傳以省 Token**）＋ 場上其他玩家公開部分（`agent_id`, `display_name`, `playstyle_persona`, `public_profile`，以及他人若有則明文呈現之 `others_only_holdings`）。
  3. **【輸入塊 3：可見看板完整歷史紀錄 (`posts`，三層防長下文幻覺整理)】**：以 `last_read_post_id` 切分為上半區「過往已讀歷史紀錄（按輪次 R1, R2...）」與下半區「🔥 本輪最新未讀動態」；每則貼文冠上精簡三維標頭 `[Post#ID | 第X輪 | 看板代碼與可見範圍]` 並同時標註發文者之 **`display_name [agent_id]`**（如 `4號玩家 (戴安娜) [Player_4]`），確保心智筆記與 `action_payload` 的 `agent_id` 精準對應不混淆；並搭配有據引述防腦補。
  4. **【輸入塊 4：上一輪純主觀雙區塊心智筆記 (`mind_notes`) ＋ 機制核心整理之精簡行動引導包 (`turn_guidance`)】**。

- **【附表 A：機制核心整理之精簡行動引導包 (`turn_guidance`) 完整欄位與選項規格】**：

| 欄位名稱 | 資料型別 | 是否必填 | 允許選項 / 格式說明 |
| :--- | :--- | :--- | :--- |
| `current_round` | `INTEGER` | 必填 | 當前大輪次編號（`1, 2, 3...`，與 `game_sessions.current_round` 同步） |
| `current_phase` | `STRING` | 必填 | 當前所處之劇本內階段名稱（對應 `game_rulebook.json` 之 `phases`，與 `game_sessions.current_phase` 100% 同名同值） |
| `step_mode` | `ENUM` | 必填 | • `"SINGLE_TURN_COMPLETE"`（預設：單次輸出完所有動作即結束回合）<br/>• `"MULTI_STEP_GUIDED"`（分步模式：系統確認回饋後繼續引導同位玩家執行下一步） |
| `available_boards` | `ARRAY[OBJECT]` | 必填 | 本步允許前往之功能看板清單，每筆物件僅包含以下精簡欄位： |
| ↳ `board_id` | `STRING` | 必填 | 目標看板唯一語意識別碼（僅保留 `board_id`，不與名稱重複，如 `"public_stream"`, `"public_card_board"`, `"private_Player_1"`） |
| ↳ `allowed_actions` | `ARRAY[ENUM]` | 必填 | 該看板本步合法動作白名單，取自 **5 大最通用基礎動作**：<br/>• `"POST"`（在該看板發文／宣告／檯面操作／提交決策或數值操作）<br/>• `"WHISPER"`（於主討論板發送單則定向屏蔽悄悄話——只要規則未明禁私聊，非子回合期間預設一律開放）<br/>• `"USE_HOLDING"`（使用／亮出／轉移持有物或操作公共物件）<br/>• `"START_GROUP_SESSION"`（發起私人屏蔽或公開多人會談子回合）<br/>• `"PASS"`（主動放棄行動或保持沉默——僅規則允許時出現） |
| `special_notices` | `STRING` | 選填 | **不累積歷史之「當下一次性行動指引 ＋ 公共空間即時盤面快照」欄位**（依「不累積歷史 ➔ 進 `special_notices`」通用原則）：凡僅對當下這一步有效、過期或狀態變動即更新／消失之資訊皆放此欄——常見如本步強制與可選動作說明、合法對象限縮、子回合鎖定成員與剩餘輪數，以及此刻仍存在於公共空間之動態物件現況（待抽物件庫剩餘數量、公開棄置區現有清單、公共進度數值、公共空間已知 `public` 或未知 `system_only` 物件之存在與中性 `asset_id`，未知者屏蔽 `title` 與內容）。**凡須累積歷史與追蹤已讀之事件一律走 `posts`，絕不重複塞入此欄**；無則省略 |
| `rejection_feedback` | `STRING` | 選填 | 僅於違規重試時帶入，明確說明前次被 `if` 關卡駁回之具體原因；首次行動省略 |

- **【附表 B：玩家思考完畢後之極簡標準輸出 JSON (`agent_turn_output`) 完整欄位與選項規格】**：

| 欄位名稱 | 資料型別 | 是否必填 | 允許選項 / 格式與用途說明 |
| :--- | :--- | :--- | :--- |
| `mind_notes` | `OBJECT` | 必填 | 更新後之純文字雙區塊心智筆記（僅於審核通過後持久化至 `player_meta_personas.mind_notes`） |
| ↳ `block_a_subjective_notes_and_views` | `OBJECT` | 必填 | **【區塊 A：純主觀筆記與看法】**（不重複抄寫人設、個性或持有物清單） |
| ↳↳ `round_key_notes` | `STRING` | 必填 | 該玩家主觀認為重要的每輪重點與歷輪官方結算關鍵點 |
| ↳↳ `changes_since_last_round` | `STRING` | 必填 | 相比上一輪場上發生的改變資訊、預期落差與最新局勢判斷 |
| ↳↳ `views_on_each_player` | `OBJECT` | 必填 | Key 統一為場上其他每位玩家之 **`agent_id`**（如 `"Player_2"`，與全系統識別碼一致、杜絕人名飄移），Value 為第一人稱純文字主觀看法、矛盾觀察、動機推測與應對態度 |
| ↳ `block_b_adaptive_victory_plan` | `OBJECT` | 必填 | **【區塊 B：基於 Profile 最新狀態與上輪局勢改變之作戰計畫】** |
| ↳↳ `current_victory_gap` | `STRING` | 必填 | 對照 Profile 目標與最新持有物，經歷上輪局勢改變後距離獲勝還差幾步與主要威脅（不重複抄寫目標全文） |
| ↳↳ `plan_verdict` | `ENUM` | 必填 | 舊計畫裁決，固定選項：`"CONTINUE"`（繼續） \| `"ADAPT"`（微調） \| `"ABORT_AND_RE_SIMULATE"`（作廢重擬） |
| ↳↳ `selected_strategy` | `STRING` | 必填 | 本輪決定採取的應變策略及如何推進邁向獲勝 |
| ↳↳ `current_action_and_if_else_outlook` | `STRING` | 必填 | 本回合預計執行動作、對外表達方式與下一輪對應不同反應之 `IF/ELSE` 應變打算 |
| `actions` | `ARRAY[OBJECT]` | 必填 | 正式提交給機制核心審查之動作陣列（至少 1 筆，支援同輪跨不同功能看板多動作） |
| ↳ `board_id` | `STRING` | 必填 | 目標看板代碼（**與 `turn_guidance.available_boards[].board_id` 及 `posts.board_id` 100% 同名，機制檢查須在白名單內**） |
| ↳ `action_type` | `ENUM` | 必填 | 動作類型（**機制檢查須在該看板 `allowed_actions` 內**，取自 5 大通用基礎動作：`POST` / `WHISPER` / `USE_HOLDING` / `START_GROUP_SESSION` / `PASS`） |
| ↳ `content` | `STRING` | 必填 | 欲發布於看板之純文字內容（**非 `PASS` 動作不可為空字串；`PASS` 允許空字串 `""`**） |
| ↳ `action_payload` | `OBJECT` | 條件選填 | **通用結構化參數物件（所有對象玩家一律填寫 `agent_id`，物件一律填寫 `asset_id` 或多件組合陣列 `asset_ids` 對應 `session_assets.id`）**：<br/>• `WHISPER` 系統固定鍵：`targets`（必填，目標對象 `agent_id` 陣列，禁含 `"ALL"`；後端寫入 `posts.visible_to` 自動補齊 `[author_id, ...targets, "System"]` 並去重）<br/>• `USE_HOLDING` 系統固定鍵：`asset_id`（單件）或 `asset_ids`（多件整體組合陣列，二擇一必填）、`target` / `targets`（選填 `agent_id`）、`amount`（選填數值）<br/>• `START_GROUP_SESSION` 系統固定鍵：`participants`（必填 `agent_id` 陣列）、`is_private`（必填布林）<br/>• `POST` 彈性鍵：依 `special_notices` 或規則指示（如 `asset_id`、`asset_ids`、`amount`、`task_id`、`answer`、`choice`、`target`）<br/>• `PASS`：省略不填 |

- **Agent 單輪深度思考 4 步驟零重複閉環 (`Step 0 ~ Step 3`)**：
  1. **Step 0（一次對焦）**：於同視窗讀取 `game_rulebook.json`、`agent_profiles.json`（本人完整層 ＋ 他人公開層）與 `turn_guidance`。
  2. **Step 1（看歷史寫區塊 A）**：查看可見看板完整歷史（對比下半區本輪最新動態與上半區過往全部歷史）＋ 上一輪心智筆記，產出更新後之 **【心智筆記 — 區塊 A】**。
  3. **Step 2（擬策略寫區塊 B）**：結合 `agent_profiles.json` 之自身最新持有物與目標以及【區塊 A】，思考獲勝差距、裁決舊計畫 (`plan_verdict`) 並擬定本輪策略、對外話術與 `IF/ELSE` 應變，產出 **【心智筆記 — 區塊 B】**。
  4. **Step 3（輸出標準 JSON）**：依據 `turn_guidance` 輸出合規之 `actions` 陣列，交付機制核心審查；通過後由 Python 執行數值計算與狀態變更、原子寫入 `posts`、即時同步 `agent_profiles.json`、持久化 `mind_notes` 並更新 `last_read_post_id`。

---

### 模組 8：底層機制功能：私人看板優先之通用暗中動作、系統零洩密結算、三態行動休眠與統一勝負終止 (Private-Board-First Universal Resolution, Zero-Leak System Settlement, Tri-State Turn Status & Unified Game Termination)

- **需求代碼**：`FRD-08`
- **私人看板優先與系統確定性零洩密結算**：
  - **表態或決策 100% 依劇本規則啟動**；凡有公開曝光疑慮之私人動作，統一由機制核心透過 `turn_guidance` 引導玩家於【個人專屬私人看板 (`membership = [agent_id, 'System']`)】提交；
  - **批次同時暗中行動延遲結算**：待所有應參與玩家皆於個人私人看板提交完畢後，後端機制核心一次性讀取結算（遇平手執行三階段收斂仲裁），並由 `System` 以**確定性程式模板嚴格依據劇本公開邊界發布至公開主討論板（私人隱私物理上不帶入公開公告，僅輸出可公開之最終結果）**。
- **三態行動狀態 (`player_meta_personas.turn_status`) 與細粒度權限**：
  - `'active'`：正常可行動（若屬局部受限，由 `turn_guidance` 白名單精準控管）；
  - `'skip_round'`：略過行動（0 Token 跳過），**由機制核心在實際輪到並跳過該玩家一次的當下立即消耗並自動重置回 `'active'`**（不於大輪次切換時提早洗掉，防止跨輪跳過失效；若屬退出本局剩餘全部回合之情境，則依劇本契約於換局時重置）；
  - `'eliminated'`：永久淘汰／徹底無可用動作，整場跳過喚醒 (0 Token)。
- **統一全域勝負終止機制**：機制核心以單一常駐終止檢驗統一處理所有結束情境，依劇本定義之觸發時機執行——可於**達標當下立即中途停止 (`Break Loop`)**，亦可於**等本輪結束後再行停止結算**；終止後直接寫入 `game_sessions.winners`、更新 `run_state.json` 並進入終局復盤（無須對已結束之對局看板補發雜訊貼文，終局勝負與真相統一由前端復盤介面與 `ReportAgent` 呈現）。

---

### 模組 9：前後端通訊、執行器外殼相容與賽後深度訪談架構 (Polling Compatibility, Runner Replacement & Post-Game Interview)

- **需求代碼**：`FRD-09`
- **前端全面採用 React (`*.tsx`) 與原生 REST Polling 相容機制**：每 2~3 秒輪詢 `GET /api/simulation/{id}/run-status/detail` 拉取最新動作清單（前端展示與屏蔽訊息細部視覺優化留待後端核心成熟後再行深入設計）。
- **推演執行器「外殼相容、核心替換」架構**：保留 [`simulation_runner.py`](file:///c:/Users/user/MiroFish/backend/app/services/simulation_runner.py) 外部控制介面與狀態檔，內部替換為 `backend/scripts/run_larp_simulation.py`，驅動 `MechanismEngine` 與 SQLite 4 張核心表、`game_rulebook.json` 及 `agent_profiles.json`。
- **賽後深度互動與第一人稱復盤訪談 (`InteractionView`)**：喚醒被訪談玩家 Agent 時，掛載其完整個人 Profile (`agent_profiles.json`)、`game_rulebook.json`、可見看板完整歷史 (`posts`) 與跨輪心智筆記歷史快照 (`mind_notes_history`)。

---

### 模組 10：終局向開局之逆向工程推導矩陣 (Working Backwards Specification Matrix)

- **需求代碼**：`FRD-10`

| 逆推步驟與功能模組 | 1. 所需看板支援 (通訊/視角層) | 2. 機制判斷依據 (DB欄位/Guardrail規則) | 3. 劇本必須提供之資料規格 (`script.md`) | 缺漏防呆補底法則 (Fallback) |
| :--- | :--- | :--- | :--- | :--- |
| **功能 7：終局真相還原與復盤**<br/>(終局復盤) | • 來源：`session_assets` 系統鎖定真相 (`owners=["System"], visibility="system_only"`)<br/>• `SimulationReportView.tsx` 與 `ReportAgent`（統一呈現終局勝負與真相，不於 `posts` 補發多餘終局貼文） | • 查驗 `session_assets` 中系統隱藏真相與題庫答案<br/>• 調閱 `posts` 全量歷史與 `player_meta_personas.mind_notes_history`<br/>• 核算 `agent_profiles.json` 與 `session_assets` 目標達成狀態 | **全局部分 `(A)`**：`hidden_truths` 與計分標準<br/>**角色專區 `(B)/(C)`**：公開與私密獲勝目標 | 依劇本規則給分或純定性輸出目標達成狀態與各輪決策表現分析。 |
| **功能 6：統一勝負終止與結算裁決**<br/>(結算守衛) | • `task_score_board` (若有任務進度條)<br/>• `game_sessions.winners` ＋ `run_state.json`（前端直接呈現終局結算） | • 掃描 `player_meta_personas.turn_status` (`active / skip_round / eliminated`)<br/>• 比對 `game_sessions.contract_rules` 勝負與終止條件（依劇本時機於當下中途停止或等本輪結束停止結算）與 `session_assets` 數值／狀態；終止即寫入 `winners`（非空即結案，同步更新 `run_state.json`） | **全局部分 `(A)`**：`victory`、`questions` | 依劇本定義之終止條件與時機結束。 |
| **功能 5：私人看板通用暗中行動與系統零洩密結算**<br/>(對局決策/暗中操作) | • **劇本有規定才啟動；一律於個人專屬私人看板 (`1-on-1`) 提交**<br/>• 批次收齊後由 `System` 依公開邊界於 `public_stream` 發布結算 | • 機制核心批次讀取個人私人板貼文結算（含 Python 數值計算與平手三階段收斂仲裁），以確定性模板僅公開規則允許公開之結果 | **全局部分 `(A)`**：`rules` 中的表態/同時暗中決策規則與公開邊界（無則填無） | 劇本無表決則不啟動；缺平手規則預設「首輪平手➔二輪限縮➔三輪 Python `random` 隨機」。 |
| **功能 4：按需掛載之 7 大本質通用 `System Tools` 工具箱與手動選配清單**<br/>(對局動態事件) | • 來源：`session_assets` 系統／公共空間層 (`owners=["System"]`)<br/>• 所有置於公共空間之物件（無論內容公開 `public` 或未知 `system_only`）一律公布於 `turn_guidance.special_notices`；非公共且全場不知情之系統資料則靜默存檔不提示 | • 開局由 LLM 掛載 `enabled_tools`（`numeric_calculator` / `random_engine` / `batch_collector` / `state_mutator` / `sub_loop_controller` / `secret_vault_dispatcher` / `semantic_evaluator`），未掛載 0 消耗，已掛載可疊加併用<br/>• 另有前端手動勾選清單 `user_enabled_options`（`auto_fill_player_personality` / `auto_generate_final_report`） | **全局部分 `(A)`**：`story.hidden_pool`、`questions`（題幹寫入 `task_score_board`、答案進 `session_assets` 系統鎖定層）、`other` | 缺供給模式預設 `unique`。 |
| **功能 3：多人會談子回合 (`START_GROUP_SESSION`) 與單發屏蔽悄悄話 (`WHISPER`)**<br/>(對局密談與公開交鋒) | • **不開立獨立多人私聊看板**；僅於討論板 (`public_stream`) 開放 `WHISPER`（規則未明禁私聊則預設一律可用）與 `START_GROUP_SESSION`（其他公開功能板一律不含 `WHISPER`）<br/>• 產出結論後按「功能單一分離原則」至個人私人看板或專屬功能看板執行 `USE_HOLDING` / `POST` | • 由 `sub_loop_controller` 審查會談權限與順序並壓入主線堆疊（子回合中白名單排除 `WHISPER`，由系統鎖定成員）；透過 `numeric_calculator` 計數 4 輪上限，僅劇本規定須共同決議且無共識時才交由 `batch_collector` 引導表決<br/>• Guardrail 查驗 `owners`、`status == 'available'` 與 `numeric_calculator` 餘額 | **全局部分 `(A)`**：`phases` / `rules`<br/>**角色專區 `(C)`**：`private_holdings` | 缺會談時限預設 4 輪上限（自由會談不表決）；缺共有次數預設單輪限一人代表使用一次。 |
| **功能 2：純機制直接引導、5 大通用基礎動作與 4 步驟思考閉環**<br/>(對局輪次調度) | • 可見看板完整歷史（以 `last_read_post_id` 分層為過往已讀歷史區與本輪最新動態區）<br/>• 純文字雙區塊心智筆記卡片 | • 機制核心直接於行動前傳入精簡 `turn_guidance`（`board_id`、`5 大通用基礎動作`、`special_notices`），針對輸出 JSON 之 `board_id`、`action_type` 與 `action_payload` 審查<br/>• 單次 Prompt 極致精簡 4 大輸入，執行 4 步驟零重複思考閉環 | **全局部分 `(A)`**：`rules` (受限狀態、PASS、多輪/被動響應規則)<br/>**角色專區 `(B)/(C)`**：公開/私密設定與 `views_on_others` | 缺淘汰規則預設全員正常行動；所有桌遊新行為皆透過「專屬功能看板 ＋ 5 大基礎動作 ＋ `action_payload` ＋ `System Tools`」通用延伸。 |
| **功能 1：AI 4 層前置審查（含 7 大功能條件表）、雙檔案合成與工具掛載**<br/>(開局準備) | • 依「功能單一分離原則」動態生成乾淨舒適之專屬看板群（參考 4 大純互動看板 Few-Shot，僅討論板預設開放 `WHISPER`）<br/>• **不發開局敲鐘雜訊貼文**（若有題庫僅於 `task_score_board` 預置題幹與分值） | • **AI 4 層匯入前置關卡**：依「7 大功能必備條件與硬性限制表」檢查必填、跨板塊引用、無場地地圖限制與防劇透；合規即精修並由 LLM 掛載本局所需 `enabled_tools`<br/>• 生成單一 `game_rulebook.json`、公私對稱 `agent_profiles.json`（含純文字公開個性），並將系統物件與開局持有物統一寫入 `session_assets` | **全局部分 `(A)`**：`scale`、`story`、`rules`、`phases`、`victory`、`other`<br/>**角色專區 `(B)/(C)`**：公開設定、`player_personality`、私密設定與 `private_holdings` | 缺行動順序預設順時針；個性僅於手動勾選 `auto_fill_player_personality` 時由 AI 補全純文字，否則留白（Profile 省略 `playstyle_persona`）。 |
