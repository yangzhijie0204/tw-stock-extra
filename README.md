# tw-stock-extra

台股研究用的補充資料。每個交易日的隔天早上，由 GitHub Actions 從證交所與櫃買中心的官方開放資料 API 取得最新一天。

| 資料夾 | 內容 | 來源（OpenAPI） | 更新 |
|---|---|---|---|
| `data/valuation/YYYY/YYYYMMDD.csv` | 本益比、股價淨值比、殖利率 | BWIBBU_ALL、tpex_mainboard_peratio_analysis | 每個交易日 |
| `data/margin/YYYY/YYYYMMDD.csv` | 融資買賣與餘額、限額、融券買賣與餘額、資券互抵（張） | MI_MARGN、tpex_mainboard_margin_balance | 每個交易日 |
| `data/holding/YYYY/YYYYMMDD.csv` | 發行股數；外資持股只有上櫃（上市 API 只給前 20 名，欄位留空） | t187ap03_L、tpex_3insti_qfii | 每個交易日 |
| `data/revenue/YYYYMM.csv` | 月營收、月增率、年增率、累計（千元） | t187ap05_L、mopsfin_t187ap05_O | 每月 |
| `data/financials/YYYYQn.csv` | 累計營收、毛利、營益、淨利、EPS；資產、負債、權益、每股淨值 | t187ap06／07 各業別 | 每季 |
| `data/directors/YYYYMM_市場.csv` | 董監持股與設質合計 | t187ap11_L、mopsfin_t187ap11_O | 每月 |
| `data/daytrade/` | 個股當沖（2015-01～2026-12-24） | 開放資料沒有每檔當沖，已停止更新 | 停止 |
| `data/buyback/` | 庫藏股（2015～2026-12） | 沒有對應的開放資料，已停止更新 | 停止 |

- API 只給最新一天，漏掉的交易日無法補抓；每天會跑兩次，第二次是備援。
- 證交所的融資檔沒有日期，程式會跟前一天的餘額比對，確認不是舊資料才存。
- 資料來源：臺灣證券交易所、證券櫃檯買賣中心。股價、三大法人另見 github.com/maxhse/tw-stock-data。僅供個人研究。
