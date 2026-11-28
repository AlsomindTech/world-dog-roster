# 全世界狗狗認養名冊（每天自動更新）

這個專案每天自動到各國的認養網站與政府開放資料讀取「有照片的待認養狗狗」，
和前一天比對，找出新上架、被認養、離開名單的狗，然後更新網頁名冊。

- 網頁：GitHub Pages（設定好後網址為 https://alsomindtech.github.io/world-dog-roster/）
- 每天台灣時間 04:17 自動執行（`.github/workflows/daily.yml`），也可以在 Actions 頁面手動執行
- 每天的資料存在 `state` 分支，網頁從那份資料產生

## 資料來源

| 來源 | 地區 | 讀取方式 |
| --- | --- | --- |
| 農業部 動物認領養公開資料 | 台灣全部公立收容所 | 政府開放資料 |
| Montgomery County Adoptable Pets | 美國馬里蘭州 | 政府開放資料 |
| Rescue Me! | 美國各州（另有加拿大、英國等） | 公開列表頁 |
| TailHarbor | 歐洲約 40 國 | 各國「待認養的狗」列表頁 |
| ジモティー 犬の里親募集 | 日本全國 | 公開列表頁 |
| Soi Dog Foundation | 泰國 | 公開列表頁 |
| Battersea Dogs & Cats Home | 英國 | 公開列表頁 |

讀取規則：
- 只讀各網站 robots.txt 允許的頁面，每個網站兩次讀取之間至少間隔 1 秒
- 某個來源當天讀取失敗，或筆數比前一天少一半以上，就沿用前一天的資料，不把狗算成「離開名單」
- 照片與資料屬於原網站，網頁上每隻狗都有連到原始頁面

## 檔案

- `scraper/run.py`：每天執行的主程式
- `scraper/sources/*.py`：每個來源一個檔案
- `scraper/probe.py`：測試新來源用（推到 `probe` 分支時執行，結果放在 `probe-results` 分支）
- `docs/index.html`：名冊網頁
