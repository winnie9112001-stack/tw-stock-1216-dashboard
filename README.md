# 食品股 AI 價值投資戰情室｜1216 統一企業（每日 15:00 自動更新版）

本專案依據《具體做法》四步驟與 ①～⑫ 號標準化指令打造，並透過 GitHub Actions 每天下午 **15:00 (UTC+8)** 自動抓取公開資料更新 `data.json`。

## 檔案結構
- `index.html`：互動戰情室主網頁（自動讀取 `data.json` 並更新市價、本益比、殖利率、最新月營收、EPS 圖表與新聞情緒）。
- `data.json`：每日 15:00 自動產出的最新公開數據快照。
- `scripts/fetch_public_data.py`：Python 公開資料抓取腳本（無需額外安裝第三方套件，直接串接 **TWSE 證交所 OpenAPI**、**FinMind 公開財報/月營收 API** 與 **Google News 公開 RSS**）。
- `.github/workflows/daily_update.yml`：GitHub Actions 自動排程設定檔（`0 7 * * *` UTC = 台灣時間每日 15:00）。

## GitHub 上傳與啟用自動更新步驟
1. 將本資料夾內的所有檔案（包含隱藏資料夾 `.github`）上傳到你的 GitHub 倉庫。
2. 到倉庫的 **Settings → Pages**，將 Source 設為 `Deploy from a branch`（`main` / `/ (root)`）即可取得公開網址。
3. 到倉庫的 **Settings → Actions → General**，確認最下方 **Workflow permissions** 勾選 **Read and write permissions** 並按 Save，每日 15:00 就會自動抓取最新公開數據並推上網站。
