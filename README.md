# tw-stock-extra

台股研究用的補充資料，由 GitHub Actions 每天自動抓取公開資料：

| 資料夾 | 內容 | 來源 | 頻率 |
|---|---|---|---|
| `data/valuation/YYYY/YYYYMMDD.csv` | 本益比、股價淨值比、殖利率 | 證交所 BWIBBU、櫃買中心本益比 | 每個交易日 |
| `data/margin/YYYY/YYYYMMDD.csv` | 融資買賣與餘額、融資限額、融券買賣與餘額、資券互抵（張） | 證交所 MI_MARGN、櫃買中心融資融券餘額 | 每個交易日 |
| `data/daytrade/YYYY/YYYYMMDD.csv` | 當沖成交股數、當沖買賣金額 | 證交所 TWTB4U、櫃買中心當日沖銷 | 每個交易日 |
| `data/revenue/YYYYMM.csv` | 月營收、上月、去年同月、月增率、年增率、累計（千元） | 公開資訊觀測站 t21sc03 | 每月 |
| `data/holding/YYYY/YYYYMMDD.csv` | 發行股數、外資持股數與比例 | 證交所 MI_QFIIS、櫃買中心 | 歷史每週、之後每日 |
| `data/financials/YYYYQn.csv` | 累計營收、毛利、營益、淨利、EPS；資產、負債、權益、每股淨值 | 公開資訊觀測站 t163sb04/05 | 每季 |
| `data/buyback/YYYY.csv` | 庫藏股買回計畫與執行結果 | 公開資訊觀測站 t35sc09 | 每日更新當年 |
| `data/directors/YYYYMM_市場.csv` | 董監持股與設質合計（無歷史，逐月累積） | 證交所、櫃買 OpenAPI | 每月 |

- `daily` 工作流程：每個交易日 18:40（台北時間）更新最近幾天。
- `backfill` 工作流程：每小時回補缺少的歷史（從 2015-01 起），補完後只會快速檢查一下就結束。
- `data/_failed.json`：抓失敗的日期與次數，失敗 8 次以上的日期會跳過。

股價、三大法人另見 github.com/maxhse/tw-stock-data。資料僅供個人研究。
