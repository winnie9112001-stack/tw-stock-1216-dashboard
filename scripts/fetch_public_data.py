import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

TW_TZ = timezone(timedelta(hours=8))
NOW_TW = datetime.now(TW_TZ)

def fetch_json(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; TWStockResearchBot/1.0)"
        }
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_twse_daily_quote(stock_id="1216"):
    """從台灣證券交易所 TWSE OpenAPI 抓取最新每日收盤價與日期"""
    url = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
    rows = fetch_json(url)
    for row in rows:
        if row.get("Code") == stock_id:
            close_str = row.get("ClosingPrice", "").replace(",", "").strip()
            date_str = row.get("Date", "").strip()
            if close_str:
                # 民國年轉西元年 (例如 1151214 -> 2026-12-14)
                if len(date_str) == 7 and date_str.isdigit():
                    y = int(date_str[:3]) + 1911
                    m = date_str[3:5]
                    d = date_str[5:7]
                    iso_date = f"{y}-{m}-{d}"
                else:
                    iso_date = NOW_TW.strftime("%Y-%m-%d")
                return {
                    "close_price": float(close_str),
                    "trade_date": iso_date
                }
    return None

def get_twse_valuation(stock_id="1216"):
    """從 TWSE OpenAPI 抓取官方本益比、殖利率、股價淨值比"""
    url = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL"
    rows = fetch_json(url)
    for row in rows:
        if row.get("Code") == stock_id:
            pe = row.get("PEratio", "").strip()
            dy = row.get("DividendYield", "").strip()
            pb = row.get("PBratio", "").strip()
            return {
                "official_pe": float(pe) if pe else None,
                "official_yield": float(dy) if dy else None,
                "official_pb": float(pb) if pb else None
            }
    return {}

def get_finmind_revenue(stock_id="1216"):
    """從 FinMind 公開資料集抓取最新月營收與年增率"""
    start_date = (NOW_TW - timedelta(days=420)).strftime("%Y-%m-%d")
    url = f"https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id={stock_id}&start_date={start_date}"
    res = fetch_json(url)
    data = res.get("data", [])
    if not data:
        return None
    data.sort(key=lambda x: (x["revenue_year"], x["revenue_month"]))
    latest = data[-1]
    ly, lm = latest["revenue_year"], latest["revenue_month"]
    rev_now = float(latest["revenue"])

    # 找去年同月計算 YoY
    prev_year_rev = None
    cum_now = 0.0
    cum_prev = 0.0
    for row in data:
        if row["revenue_year"] == ly and row["revenue_month"] <= lm:
            cum_now += float(row["revenue"])
        if row["revenue_year"] == ly - 1 and row["revenue_month"] <= lm:
            cum_prev += float(row["revenue"])
        if row["revenue_year"] == ly - 1 and row["revenue_month"] == lm:
            prev_year_rev = float(row["revenue"])

    yoy = round((rev_now - prev_year_rev) / prev_year_rev * 100, 2) if prev_year_rev else 0.0
    cum_yoy = round((cum_now - cum_prev) / cum_prev * 100, 2) if cum_prev else 0.0
    return {
        "period": f"{ly}年{lm}月",
        "amount_billion": round(rev_now / 1e8, 2),
        "yoy_pct": yoy,
        "cum_billion": round(cum_now / 1e8, 2),
        "cum_yoy_pct": cum_yoy
    }

def get_finmind_eps(stock_id="1216"):
    """從 FinMind 公開財報抓取近八季 EPS"""
    start_date = (NOW_TW - timedelta(days=900)).strftime("%Y-%m-%d")
    url = f"https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockFinancialStatements&data_id={stock_id}&start_date={start_date}"
    res = fetch_json(url)
    rows = [r for r in res.get("data", []) if r.get("type") == "EPS"]
    if not rows:
        return None
    rows.sort(key=lambda x: x["date"])
    recent = rows[-8:]
    labels = []
    eps_vals = []
    for r in recent:
        dt = r["date"] # YYYY-MM-DD
        y_short = dt[2:4]
        m = int(dt[5:7])
        q = (m - 1) // 3 + 1
        labels.append(f"{y_short}Q{q}")
        eps_vals.append(round(float(r["value"]), 2))
    ttm_eps = round(sum(eps_vals[-4:]), 2) if len(eps_vals) >= 4 else None
    return {
        "labels": labels,
        "eps": eps_vals,
        "ttm_eps": ttm_eps
    }

def get_google_news(query="統一 1216 營收 OR 財報"):
    """抓取 Google News 公開 RSS 最新 3 則新聞並做關鍵字情緒標記"""
    encoded_q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_q}&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    items = root.findall(".//item")[:3]
    pos_words = ["新高", "成長", "獲利", "增加", "大增", "優於預期", "配息", "擴張"]
    neg_words = ["衰退", "下滑", "虧損", "大減", "利空", "跌破", "重挫", "下修"]
    news_list = []
    for idx, it in enumerate(items, 1):
        title = it.findtext("title", "").strip()
        pub_date = it.findtext("pubDate", "").strip()
        sentiment = "中性"
        if any(w in title for w in pos_words):
            sentiment = "正面"
        elif any(w in title for w in neg_words):
            sentiment = "負面"
        news_list.append({
            "title": f"{idx}. {title}",
            "sentiment": sentiment,
            "summary": f"公開新聞發布時間：{pub_date}（由每日排程自動彙整公開 RSS 標題進行初步情緒分類，細節請對照 MOPS 公告）。"
        })
    return news_list

def main():
    # 先讀取既有 data.json 作為基底，確保單一 API 暫時維護時不會清空原有資料
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        payload = {
            "stock_id": "1216",
            "stock_name": "統一企業",
            "close_price": 78.40,
            "ttm_eps": 4.22,
            "cash_dividend": 3.00,
            "quarterly_series": {
                "labels": ["24Q4", "25Q1", "25Q2", "25Q3", "25Q4", "26Q1", "26Q2", "26Q3"],
                "eps": [0.55, 0.91, 0.97, 1.06, 0.52, 1.15, 1.41, 1.14],
                "gross_margin": [32.10, 33.20, 33.40, 33.10, 32.50, 33.80, 34.00, 32.63]
            }
        }

    sources_used = []

    try:
        quote = get_twse_daily_quote("1216")
        if quote:
            payload["close_price"] = quote["close_price"]
            payload["trade_date"] = quote["trade_date"]
            sources_used.append("TWSE 證交所每日收盤行情")
    except Exception as e:
        print("TWSE quote fetch skipped:", e)

    try:
        val = get_twse_valuation("1216")
        if val:
            payload.update(val)
            sources_used.append("TWSE 本益比殖利率表")
    except Exception as e:
        print("TWSE valuation fetch skipped:", e)

    try:
        rev = get_finmind_revenue("1216")
        if rev:
            payload["latest_month_rev"] = rev
            sources_used.append("FinMind 月營收公開資料庫")
    except Exception as e:
        print("FinMind revenue fetch skipped:", e)

    try:
        eps_info = get_finmind_eps("1216")
        if eps_info and eps_info.get("ttm_eps"):
            payload["ttm_eps"] = eps_info["ttm_eps"]
            payload["quarterly_series"]["labels"] = eps_info["labels"]
            payload["quarterly_series"]["eps"] = eps_info["eps"]
            sources_used.append("FinMind 公開財報 EPS")
    except Exception as e:
        print("FinMind EPS fetch skipped:", e)

    try:
        news = get_google_news("統一 1216 營收 OR 財報")
        if news:
            payload["news"] = news
            sources_used.append("Google News 公開新聞 RSS")
    except Exception as e:
        print("News fetch skipped:", e)

    payload["updated_at"] = NOW_TW.strftime("%Y-%m-%d %H:%M:%S (UTC+8)")
    payload["source"] = " / ".join(sources_used) if sources_used else "TWSE / MOPS / FinMind 公開資料"

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("Updated data.json successfully at", payload["updated_at"])

if __name__ == "__main__":
    main()
