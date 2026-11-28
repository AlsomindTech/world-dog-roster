# 全世界狗狗認養與幫助名冊（每天自動更新）

這個專案每天自動到各國的認養網站與政府開放資料，讀取等待認養或需要幫助的狗，和前一天比對後更新網頁名冊。

網頁：https://alsomindtech.github.io/world-dog-roster/

網頁分兩區，同一隻狗只會出現在其中一區：
- 認養區：開放認養的狗
- 幫助區：受傷、生病、傷殘、需要醫療費或長期助養的狗。同一隻狗如果也開放認養，只放認養區

之前在名單上的狗，如果原網站明確寫出已被認養，會標上「已被認養」，在名單上留 30 天。只是從原網站消失、標示已預訂，或第一次讀到時就已被認養的狗，直接從名單移除，不顯示。

每隻狗都附上原網站的連結。照片與內容屬於原網站；認養或捐款前，請直接向原單位確認。

網頁有 8 種語言：繁體中文、English、日本語、Deutsch、Français、Polski、Español、Italiano。狗名、收容所名稱、城市保留原文，其他文字用免費的開源翻譯模型翻譯。

聯絡：support@alsomindtech.com（網頁上的「聯絡我們」表單也會寄到這個信箱）

贊助：https://ko-fi.com/ariescar

## 製作

由 cleonap 製作與維護。cleonap 是 Alsomind Tech 經營的狗狗線上紀念服務：為離開的狗狗建一頁紀念，親友可以點一盞燈、留一句話。

https://cleonap.com/?utm_source=github&utm_medium=referral&utm_campaign=dog-roster

## 資料來源

| 來源 | 地區 | 放在 | 讀取方式 |
| --- | --- | --- | --- |
| 農業部 動物認領養公開資料 | 台灣全部公立收容所 | 認養區 | 政府開放資料 |
| 台灣認養地圖 | 台灣（個人與團體刊登） | 認養區 | 公開列表頁 |
| Taiwan SPCA 台灣防止虐待動物協會 | 台灣 | 認養區 | 公開列表頁 |
| 金汪汪流浪動物家園 | 台灣新北 | 認養區＋幫助區（助養） | 公開列表頁 |
| 中華民國流浪動物花園協會 | 台灣台北 | 認養區 | 公開列表頁 |
| 台灣流浪動物救援協會 | 台灣嘉義、台南 | 認養區＋幫助區（醫療、助養） | 公開列表頁 |
| 台灣動物緊急救援小組 | 台灣 | 幫助區（仍在募款的醫療個案） | 公開列表頁 |
| CUDDLY | 美國為主 | 幫助區（收容所為傷病狗募款） | 網站公開的資料介面 |
| Montgomery County Adoptable Pets | 美國馬里蘭州 | 認養區 | 政府開放資料 |
| Rescue Me! | 美國各州（另有加拿大、英國等） | 認養區 | 公開列表頁 |
| TailHarbor | 歐洲約 40 國 | 認養區 | 各國「待認養的狗」列表頁 |
| ジモティー 犬の里親募集 | 日本全國 | 認養區 | 公開列表頁 |
| Soi Dog Foundation | 泰國 | 認養區 | 公開列表頁 |
| Battersea Dogs & Cats Home | 英國 | 認養區 | 公開列表頁 |

查過但沒有放進來的網站：有些需要先通過防機器人檢查（中華民國保護動物協會、Animals Taiwan、Mary's Doggies、台灣之心、Life of Hope Foundation），有些很久沒有更新（台灣收容動物關懷協會、台南市流浪動物愛護協會、台灣動物不再流浪協會、PTT Pet_Get），有些網站不允許程式讀取（韓國動物保護管理系統、紐西蘭 SPCA、Givealittle）。

讀取規則：
- 只讀各網站允許程式讀取的頁面，每個網站兩次讀取之間至少間隔 1 秒
- 某個來源當天讀取失敗，或筆數比前一天少一半以上，就沿用前一天的資料
- 個人刊登與募款平台只收刊登 180 天內的狗
- 每個來源每天隨機打開 8 隻狗的原始頁面與照片，打不開超過四分之一，該來源當天整批不列入

## 執行方式

- 每天台灣時間 04:17 自動執行（`.github/workflows/daily.yml`），也可以在 Actions 頁面手動執行
- 每天的資料存在 `state` 分支，網頁從那份資料產生
- 網頁上的「資料來源」頁面（`#sources`）每天跟著更新：上半部是這份說明的前兩段，下半部是當天實際讀到的來源與數量
- 翻譯：品種名稱用人工對照表（`scraper/translate.py` 的 `BREEDS`），其他文字用 quickmt 開源翻譯模型（CC BY 4.0，在 GitHub 的機器上執行，不使用 AI 服務）。翻過的文字存在 `data/i18n/cache4.json`，之後只翻新出現的文字
- 離開名單的狗記錄在 `data/events/`，不顯示在網頁上。種類：`adopted`（之前在名單上、原網站明確寫出已被認養）、`left`（只是消失）、`reserved`（已預訂）、`hidden`（第一次讀到就已被認養）
- 算「明確寫出已被認養」的情況：原網站資料的認養狀態（農業部、TailHarbor）、刊登標題寫已送出或找到家了（台灣認養地圖）、標題寫里親決定（ジモティー，消失的貼文每天最多打開 100 篇確認）、金汪汪「找到幸福的家」頁列出同名的狗是這個月或上個月已送養

## 給遊戲或其他程式使用的資料

網址開頭：`https://alsomindtech.github.io/world-dog-roster/data/game/`

- `manifest.json`：格式版本（`schema`）、更新時間、有效規則、欄位說明（`fields`）、三級資料各有幾筆、每個檔案的位置（先讀這個）
- `t1/<國家代碼>-<n>.json`：第 1 級，單隻狗＋照片
- `t2/<國家代碼>-<n>.json`：第 2 級，單隻狗、沒有照片
- `t3.json`：第 3 級，組織（沒有單隻狗的資料）
- `sample.json`：每天固定抽出的第 1 級認養區狗，最多 1,000 隻，每個國家至少 5 隻（不足 5 隻就全部）
- `adopted.json`：之前在名單上、之後原網站明確寫出已被認養的狗，保留 30 天（`adopted_on` 確認日期、`adopted_proof` 依據），用 `id` 對照舊資料

這裡只放「目前有效」的資料：
1. 程式在今天或昨天，於原網站目前的名單上實際看到（欄位 `checked`）
2. 原網站標示已被認養、已結案、已過世、已送出的不放
3. 個人刊登與募款平台只放刊登 180 天內的；台灣流浪動物救援協會只放 365 天內的個案（欄位 `since`）
4. 每個來源每天隨機打開 8 隻狗的原始頁面與照片，打不開超過四分之一，該來源當天整批不放
5. 組織：網站今天打得開，而且頁面上看得到一年內的日期
6. `link_kind` 是 `page` 時，`link` 是這隻狗自己的頁面；是 `shelter` 時，找不到這隻狗自己的頁面，用 `ref`（收容編號）和 `contact` 向收容所查詢

主要欄位：`id`、`tier`（1/2/3）、`list`（adopt 認養／help 幫助）、`cc`（國家）、`name`、`photo`、`link`、`link_kind`、`org`、`place`、`sex`、`age`、`breed`、`status`、`since`（刊登或入所日）、`first`（第一次看到）、`checked`（最後確認日）、`src`（來源）

原網站有寫才有的欄位：
- `color`：毛色，原網站的寫法（農業部、TailHarbor、Montgomery County）
- `size`：S / M / L / XL（農業部、TailHarbor、Montgomery County）
- `neutered`：true 已結紮 / false 未結紮
- `need`：幫助區的募款目標與已募金額（數字）

從原網站文字算出來的欄位（算不出來就不給）：
- `sex_code`：M 公 / F 母
- `age_months`：知道歲數時的月數（「約 3 歲」算 36 個月）
- `stage`：puppy 未滿 1 歲 / adult 1 到 7 歲 / senior 7 歲以上，分法照全國動物收容管理系統；原網站只寫幼犬、成犬、老犬時照它
- `breed_std`：品種的標準英文名（`scraper/translate.py` 的品種對照表找得到才給）
- `mix`：true 混種 / false 標示為單一品種

欄位只會增加；改變意思或拿掉欄位時，`manifest.json` 的 `schema` 會加 1。

## 檔案

- `scraper/run.py`：每天執行的主程式
- `scraper/sources/*.py`：每個來源一個檔案
- `scraper/translate.py`：翻譯
- `scraper/probe.py`：快速檢查每個來源第一頁
- `scraper/discover.py` 與 `scraper/discover_list.txt`：檢查候選網站（修改清單後自動執行，結果放在 `discover-results` 分支）
- `docs/index.html`：名冊網頁（含資料來源頁面）
- `scraper/orgs.txt`：第 3 級組織名單（一行一個，可自行增加）
- `run_now.txt`：寫上來源名稱存檔，就會立刻只重抓這些來源
