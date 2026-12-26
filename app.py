import html
import math
import os
import zlib
from urllib.parse import urlparse
from datetime import datetime, timedelta

import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium

# ==========================================
# 頁面基本設定與本地快取檔案路徑
# ==========================================
st.set_page_config(
    page_title="全台全聯生鮮地圖・溯源與菜價雷達",
    page_icon="🥬",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORES_CACHE_FILE = os.path.join(BASE_DIR, "pxmart_stores_cache.csv")
REPORTS_CSV_FILE = os.path.join(BASE_DIR, "retail_reports.csv")
TAP_CACHE_FILE = os.path.join(BASE_DIR, "tap_certs_cache.csv")

# ==========================================
# 🎨 全站客製化 CSS 美編（生鮮森林綠 × 全聯藍 × 現代卡片風）
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* 主背景與頂部留白優化 */
.stApp {
    background: linear-gradient(180deg, #EEF6F0 0%, #F8FAF9 45%, #F4F7F6 100%);
    color: #1E293B;
}
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1400px;
}

/* 隱藏預設頁尾浮水印 */
footer {visibility: hidden;}

/* 側邊欄美編 */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF !important;
    border-right: 1px solid #E2ECE5;
}
section[data-testid="stSidebar"] .stButton button {
    border-radius: 10px;
    border: 1px solid #CBD5E1;
    background-color: #F8FAFC;
    color: #0F172A;
    font-weight: 600;
    transition: all 0.2s ease;
}
section[data-testid="stSidebar"] .stButton button:hover {
    border-color: #15803D;
    color: #15803D;
    background-color: #F0FDF4;
}

/* Hero 頂部漸層橫幅 */
.hero-banner {
    background: linear-gradient(135deg, #065F46 0%, #15803D 48%, #005BAC 100%);
    border-radius: 20px;
    padding: 28px 34px;
    color: #FFFFFF;
    box-shadow: 0 12px 28px rgba(6, 95, 70, 0.16);
    margin-bottom: 22px;
    position: relative;
    overflow: hidden;
}
.hero-title {
    font-size: 2.05rem;
    font-weight: 900;
    letter-spacing: 0.5px;
    margin: 0 0 8px 0;
    color: #FFFFFF;
}
.hero-sub {
    font-size: 0.98rem;
    color: rgba(255, 255, 255, 0.9);
    margin: 0 0 16px 0;
}
.hero-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}
.hero-pill {
    background: rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(6px);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 999px;
    padding: 5px 14px;
    font-size: 0.84rem;
    font-weight: 600;
    color: #FFFFFF;
}

/* 膠囊式分頁標籤 (Tabs) */
.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    background-color: #FFFFFF;
    padding: 8px;
    border-radius: 16px;
    border: 1px solid #E2ECE5;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    margin-bottom: 18px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 11px !important;
    padding: 10px 18px !important;
    font-weight: 700 !important;
    font-size: 0.94rem !important;
    color: #475569 !important;
    border: none !important;
    background-color: transparent !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #15803D, #0D9488) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(21, 128, 61, 0.25);
}
.stTabs [data-baseweb="tab-highlight"] {
    display: none;
}

/* 主按鈕美化 */
.stButton button[kind="primary"] {
    background: linear-gradient(135deg, #15803D, #16A34A) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 10px rgba(21, 128, 61, 0.22);
}
.stButton button[kind="secondary"] {
    border-radius: 10px !important;
    border: 1px solid #CBD5E1 !important;
    background-color: #FFFFFF !important;
    font-weight: 600 !important;
    color: #334155 !important;
}

/* KPI 數據卡 (st.metric) */
div[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E2ECE5;
    border-left: 5px solid #15803D;
    border-radius: 14px;
    padding: 16px 20px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}
div[data-testid="stMetricLabel"] {
    font-size: 0.88rem !important;
    font-weight: 700 !important;
    color: #64748B !important;
}
div[data-testid="stMetricValue"] {
    font-size: 1.65rem !important;
    font-weight: 900 !important;
    color: #0F172A !important;
}

/* 門市標題卡片 */
.store-header-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 100%);
    border: 1px solid #BAE6FD;
    border-left: 6px solid #005BAC;
    border-radius: 16px;
    padding: 18px 20px;
    margin-bottom: 14px;
    box-shadow: 0 4px 14px rgba(0, 91, 172, 0.06);
}
.store-title {
    font-size: 1.32rem;
    font-weight: 900;
    color: #004A8F;
    margin: 0 0 6px 0;
}
.store-meta {
    font-size: 0.9rem;
    color: #475569;
    line-height: 1.6;
}

/* 生鮮商品單品資訊卡（取代原本擁擠的右側表格） */
.veggie-card {
    background: #FFFFFF;
    border: 1px solid #E2ECE5;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.veggie-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(21, 128, 61, 0.10);
    border-color: #86EFAC;
}
.veggie-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
}
.veggie-name {
    font-size: 1.03rem;
    font-weight: 800;
    color: #0F172A;
}
.price-real {
    background: #DCFCE7;
    color: #166534;
    border: 1px solid #86EFAC;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.86rem;
    font-weight: 800;
    white-space: nowrap;
}
.price-est {
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.84rem;
    font-weight: 700;
    white-space: nowrap;
}
.veggie-sub {
    font-size: 0.86rem;
    color: #475569;
    line-height: 1.65;
}

/* 政府認證彩色徽章 */
.cert-badge {
    display: inline-block;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-right: 6px;
}
.cert-tap { background: #DCFCE7; color: #15803D; border: 1px solid #86EFAC; }
.cert-org { background: #FEF3C7; color: #B45309; border: 1px solid #FCD34D; }
.cert-cas { background: #DBEAFE; color: #1D4ED8; border: 1px solid #93C5FD; }
.cert-gen { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
/* 資料來源與作物分類小標籤 */
.src-tag {
    display: inline-block;
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 0.74rem;
    font-weight: 700;
    margin-left: 6px;
}
.src-real { background: #DCFCE7; color: #166534; border: 1px solid #86EFAC; }
.src-api  { background: #E0F2FE; color: #0369A1; border: 1px solid #7DD3FC; }
.src-demo { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
.cat-pill {
    display: inline-block;
    background: #F8FAFC;
    color: #475569;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 1px 7px;
    font-size: 0.74rem;
    font-weight: 600;
    margin-left: 6px;
    vertical-align: middle;
}

/* 認證查詢大卡片 (Tab 2) */
.tap-card {
    background: #FFFFFF;
    border: 1px solid #E2ECE5;
    border-radius: 16px;
    padding: 18px 22px;
    margin-bottom: 12px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
}
.tap-status {
    background: #ECFDF5;
    color: #047857;
    border: 1px solid #6EE7B7;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 700;
    white-space: nowrap;
}
.tap-card {
    flex-wrap: wrap;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.tap-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(21, 128, 61, 0.10);
    border-color: #86EFAC;
}
.tap-card-main {
    flex: 1 1 320px;
    min-width: 0;
}
.tap-card-title {
    font-size: 1.08rem;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 6px;
    line-height: 1.5;
}
.tap-card-row {
    font-size: 0.91rem;
    color: #334155;
    margin-bottom: 4px;
    line-height: 1.55;
}
.tap-card-foot {
    font-size: 0.83rem;
    color: #64748B;
    line-height: 1.55;
}
.tap-code {
    background: #F1F5F9;
    color: #0F172A;
    padding: 2px 7px;
    border-radius: 6px;
    font-size: 0.82rem;
    border: 1px solid #E2E8F0;
}
.tap-status-info {
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
}
.tap-status-warn {
    background: #FEF3C7;
    color: #B45309;
    border: 1px solid #FCD34D;
}
.tap-status-exp {
    background: #FEE2E2;
    color: #B91C1C;
    border: 1px solid #FCA5A5;
}
.tap-status-demo {
    background: #F1F5F9;
    color: #475569;
    border: 1px solid #CBD5E1;
}
.tap-official-link {
    display: inline-block;
    margin-left: 8px;
    color: #0369A1 !important;
    font-weight: 700;
    text-decoration: none;
    border-bottom: 1px dashed #7DD3FC;
}
.tap-official-link:hover {
    color: #0C4A6E !important;
    border-bottom-style: solid;
}
.quick-result-card {
    background: linear-gradient(135deg, #F0FDF4 0%, #FFFFFF 100%);
    border: 1px solid #86EFAC;
    border-left: 5px solid #15803D;
    border-radius: 12px;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: 0.9rem;
    color: #1E293B;
    line-height: 1.65;
}

/* AI 顧問回覆盒 (Tab 3) */
.ai-box {
    background: linear-gradient(135deg, #FFFFFF 0%, #F0FDF4 100%);
    border: 1px solid #86EFAC;
    border-left: 6px solid #15803D;
    border-radius: 16px;
    padding: 22px 26px;
    box-shadow: 0 6px 20px rgba(21, 128, 61, 0.08);
    line-height: 1.8;
    font-size: 0.98rem;
    color: #1E293B;
}

/* 側邊欄狀態小卡 */
.sidebar-stat {
    background: #F8FAF9;
    border: 1px solid #E2ECE5;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
    font-size: 0.85rem;
    color: #334155;
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)

# 台灣各縣市中心座標與對應批發市場關鍵字
TW_COUNTIES = [
    ("台北市", "台北", 25.0330, 121.5654),
    ("新北市", "台北", 25.0120, 121.4657),
    ("基隆市", "台北", 25.1276, 121.7392),
    ("桃園市", "桃園", 24.9936, 121.3010),
    ("新竹市", "新竹", 24.8138, 120.9675),
    ("新竹縣", "新竹", 24.8387, 121.0177),
    ("苗栗縣", "台中", 24.5602, 120.8214),
    ("台中市", "台中", 24.1477, 120.6736),
    ("彰化縣", "溪湖", 24.0518, 120.5161),
    ("南投縣", "台中", 23.9609, 120.9718),
    ("雲林縣", "西螺", 23.7092, 120.4313),
    ("嘉義市", "嘉義", 23.4800, 120.4491),
    ("嘉義縣", "嘉義", 23.4518, 120.2555),
    ("台南市", "台南", 22.9997, 120.2270),
    ("高雄市", "高雄", 22.6273, 120.3014),
    ("屏東縣", "屏東", 22.6762, 120.4929),
    ("宜蘭縣", "宜蘭", 24.7570, 121.7530),
    ("花蓮縣", "花蓮", 23.9872, 121.6016),
    ("台東縣", "台東", 22.7583, 121.1444),
    ("澎湖縣", "高雄", 23.5711, 119.5793),
    ("金門縣", "台北", 24.4493, 118.3767),
]


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def nearest_distances_km(df, lat, lon):
    return [haversine_km(lat, lon, r_lat, r_lon) for r_lat, r_lon in zip(df["lat"], df["lon"])]


def infer_county_and_market(text, lat, lon):
    normalized = (text or "").replace("臺", "台")
    for county, market, _, _ in TW_COUNTIES:
        if county[:2] in normalized:
            return county, market
    nearest = min(TW_COUNTIES, key=lambda c: haversine_km(lat, lon, c[2], c[3]))
    return nearest[0], nearest[1]


def cert_badge_html(cert_name):
    c = str(cert_name)
    if "產銷履歷" in c or "TAP" in c:
        cls = "cert-tap"
    elif "有機" in c:
        cls = "cert-org"
    elif "CAS" in c:
        cls = "cert-cas"
    else:
        cls = "cert-gen"
    return f"<span class='cert-badge {cls}'>{html.escape(c)}</span>"


# ==========================================
# 1. 資料層：全台全聯門市（Overpass API ＋ 本地快取）
# ==========================================
@st.cache_data(ttl=86400)
def fetch_all_pxmart_stores(force_refresh=False):
    if not force_refresh and os.path.exists(STORES_CACHE_FILE):
        try:
            df = pd.read_csv(STORES_CACHE_FILE)
            df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
            df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
            df = df.dropna(subset=["lat", "lon"]).reset_index(drop=True)
            if len(df) >= 30:
                return df, f"本地快取（{len(df)} 間門市）"
        except Exception:
            pass

    overpass_query = """
    [out:json][timeout:25];
    (
      node["shop"]["name"~"全聯"](21.8,118.2,26.3,122.1);
      way["shop"]["name"~"全聯"](21.8,118.2,26.3,122.1);
    );
    out center tags;
    """
    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ]
    headers = {"User-Agent": "TaiwanPXMartVeggieRadar/1.0 (edu-project)"}
    rows = []
    for ep in endpoints:
        try:
            res = requests.post(ep, data={"data": overpass_query}, headers=headers, timeout=28)
            res.raise_for_status()
            elements = res.json().get("elements", [])
            seen = set()
            for el in elements:
                tags = el.get("tags", {})
                name = tags.get("name", "全聯福利中心").strip()
                branch = tags.get("branch", "").strip()
                if branch and branch not in name:
                    name = f"{name} {branch}"
                lat = el.get("lat") or el.get("center", {}).get("lat")
                lon = el.get("lon") or el.get("center", {}).get("lon")
                if lat is None or lon is None:
                    continue
                dedup_key = (round(float(lat), 4), round(float(lon), 4))
                if dedup_key in seen:
                    continue
                seen.add(dedup_key)
                addr_parts = [
                    tags.get("addr:city", ""),
                    tags.get("addr:district", ""),
                    tags.get("addr:street", ""),
                    tags.get("addr:housenumber", ""),
                ]
                address = tags.get("addr:full") or "".join(addr_parts).strip()
                county, market = infer_county_and_market(f"{name} {address}", float(lat), float(lon))
                if not address:
                    address = f"{county}（OpenStreetMap 定位點）"
                rows.append({
                    "門市ID": f"PX-{el.get('id')}",
                    "門市名稱": name,
                    "縣市": county,
                    "地址": address,
                    "對應批發市場": market,
                    "lat": round(float(lat), 6),
                    "lon": round(float(lon), 6),
                })
            if len(rows) > 0:
                df = pd.DataFrame(rows)
                df.to_csv(STORES_CACHE_FILE, index=False, encoding="utf-8-sig")
                return df, f"Overpass 即時抓取（{len(df)} 間門市）"
        except Exception:
            continue

    fallback = pd.DataFrame([
        {"門市ID": "PX-01", "門市名稱": "全聯福利中心 淡水學府店", "縣市": "新北市", "地址": "新北市淡水區學府路136號", "對應批發市場": "台北", "lat": 25.1712, "lon": 121.4481},
        {"門市ID": "PX-02", "門市名稱": "全聯福利中心 中壢內壢店", "縣市": "桃園市", "地址": "桃園市中壢區中華路一段", "對應批發市場": "桃園", "lat": 24.9728, "lon": 121.2586},
        {"門市ID": "PX-03", "門市名稱": "全聯福利中心 台北信義松隆店", "縣市": "台北市", "地址": "台北市信義區松隆路", "對應批發市場": "台北", "lat": 25.0445, "lon": 121.5694},
        {"門市ID": "PX-04", "門市名稱": "全聯福利中心 台中公益店", "縣市": "台中市", "地址": "台中市西區公益路", "對應批發市場": "台中", "lat": 24.1508, "lon": 120.6517},
        {"門市ID": "PX-05", "門市名稱": "全聯福利中心 高雄左營博愛店", "縣市": "高雄市", "地址": "高雄市左營區博愛二路", "對應批發市場": "高雄", "lat": 22.6685, "lon": 120.3046},
    ])
    return fallback, "備援示範門市"


def geocode_taiwan_address(query):
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": f"{query}, 台灣", "format": "json", "limit": 1, "accept-language": "zh-TW"}
    headers = {"User-Agent": "TaiwanPXMartVeggieRadar/1.0 (edu-project)"}
    try:
        res = requests.get(url, params=params, headers=headers, timeout=8)
        res.raise_for_status()
        data = res.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", query)
    except Exception:
        pass
    return None, None, None


# ==========================================
# 2. 資料層：農業部批發菜價與產銷履歷 API
# ==========================================
@st.cache_data(ttl=1800)
def fetch_wholesale_prices():
    url = "https://data.moa.gov.tw/Service/OpenData/FromM/FarmTransData.aspx"
    try:
        res = requests.get(url, params={"$top": 600}, timeout=8)
        res.raise_for_status()
        data = res.json()
        if isinstance(data, list) and len(data) > 0:
            df = pd.DataFrame(data)
            df = df[df["作物名稱"].notna() & (df["作物名稱"] != "休市")]
            df["平均價"] = pd.to_numeric(df["平均價"], errors="coerce")
            df["交易量"] = pd.to_numeric(df["交易量"], errors="coerce")
            return df.dropna(subset=["平均價"]), "農業部即時 API"
    except Exception:
        pass

    fallback = pd.DataFrame([
        {"交易日期": "115.12.26", "作物名稱": "甘藍-初秋", "市場名稱": "台北一", "平均價": 26.5, "交易量": 124500},
        {"交易日期": "115.12.26", "作物名稱": "甘藍-改良種", "市場名稱": "桃園市", "平均價": 24.8, "交易量": 45200},
        {"交易日期": "115.12.26", "作物名稱": "蕹菜-小葉", "市場名稱": "台北一", "平均價": 38.0, "交易量": 18600},
        {"交易日期": "115.12.26", "作物名稱": "小白菜-土白菜", "市場名稱": "桃園市", "平均價": 31.0, "交易量": 21300},
        {"交易日期": "115.12.26", "作物名稱": "青江白菜-小梗", "市場名稱": "高雄市", "平均價": 29.4, "交易量": 19800},
        {"交易日期": "115.12.26", "作物名稱": "花椰菜-青梗", "市場名稱": "台北一", "平均價": 48.5, "交易量": 22100},
    ])
    return fallback, "系統備援資料"


def extract_county_from_origin(origin_text):
    text = str(origin_text or "").replace("臺", "台")
    for county, _, _, _ in TW_COUNTIES:
        if county[:2] in text:
            return county
    return "其他 / 未標示"


def evaluate_cert_status(raw_expiry, is_sample=False):
    if is_sample:
        return "示範範例（非即時）", "demo"
    if raw_expiry is None or str(raw_expiry).strip() == "":
        return "API 收錄（未附效期）", "info"
    s = str(raw_expiry).strip().split(" ")[0].split("T")[0]
    s = s.replace("年", "-").replace("月", "-").replace("日", "").replace("/", "-").replace(".", "-")
    parts = [p for p in s.split("-") if p.isdigit()]
    if len(parts) >= 3:
        try:
            y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
            if y < 1911:
                y += 1911
            exp_date = datetime(y, m, d).date()
            today = datetime.now().date()
            if exp_date < today:
                return f"已逾期（{exp_date}）", "exp"
            if (exp_date - today).days <= 30:
                return f"即將到期（{exp_date}）", "warn"
            return f"有效至 {exp_date}", "ok"
        except ValueError:
            pass
    return f"效期：{str(raw_expiry).strip()}", "info"


# ⚠️ 請先在瀏覽器點開確認以下 5 個官方查驗網址皆可正常開啟（若改版可直接在此替換）
OFFICIAL_PORTALS = {
    "產銷履歷 (TAP)": {
        "short": "產銷履歷網",
        "url": "https://taft.moa.gov.tw/",
        "tip": "進入網站後，將複製的追溯碼貼入查詢欄送出即可查核批次與驗證狀態。",
    },
    "臺灣農產品生產追溯 (QR)": {
        "short": "生產追溯系統",
        "url": "https://qrc.moa.gov.tw/",
        "tip": "進入後輸入包裝上的追溯編號（通常為數字編碼），可查生產者與產地資訊。",
    },
    "台灣有機農產品": {
        "short": "有機資訊網",
        "url": "https://info.organic.org.tw/",
        "tip": "進入有機驗證查詢專區，輸入驗證證書字號或農場／業者名稱查詢。",
    },
    "CAS 台灣優良農產品": {
        "short": "CAS 協會網",
        "url": "https://www.cas.org.tw/",
        "tip": "進入驗證產品查詢區，輸入產品編號或廠商名稱確認認證資格。",
    },
    "食藥署 (食安抽驗)": {
        "short": "食藥署官網",
        "url": "https://www.fda.gov.tw/",
        "tip": "可利用站內搜尋查市售蔬果農藥殘留抽驗與不合格公告資訊。",
    },
}


def get_portal_for_cert(cert_name):
    c = str(cert_name or "")
    if "有機" in c:
        return OFFICIAL_PORTALS["台灣有機農產品"]
    if "CAS" in c:
        return OFFICIAL_PORTALS["CAS 台灣優良農產品"]
    if "生產追溯" in c or "QR" in c:
        return OFFICIAL_PORTALS["臺灣農產品生產追溯 (QR)"]
    if "食藥署" in c or "抽驗" in c:
        return OFFICIAL_PORTALS["食藥署 (食安抽驗)"]
    return OFFICIAL_PORTALS["產銷履歷 (TAP)"]


def validate_external_url(raw_url):
    try:
        parsed = urlparse(raw_url.strip())
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            return None, "", False
        host = parsed.netloc.lower().split(":")[0]
        is_gov = host.endswith(".gov.tw") or host.endswith(".org.tw")
        return parsed.geturl(), host, is_gov
    except Exception:
        return None, "", False


@st.cache_data(ttl=3600)
def fetch_tap_certifications():
    sample_raw = [
        {"追溯碼": "115098210442", "產品名稱": "履歷高麗菜 (甘藍)", "生產者/農場": "雲林西螺漢光果菜生產合作社", "產地": "雲林縣西螺鎮", "驗證機構": "財團法人農糧認證中心", "政府認證標章": "產銷履歷 (TAP)"},
        {"追溯碼": "115077319820", "產品名稱": "有機青江菜 (250g/包)", "生產者/農場": "桃園八德有機蔬菜產銷班", "產地": "桃園市八德區", "驗證機構": "慈心有機驗證股份有限公司", "政府認證標章": "台灣有機農產品"},
        {"追溯碼": "115066102938", "產品名稱": "履歷空心菜 (蕹菜)", "生產者/農場": "嘉義新港精緻農業合作社", "產地": "嘉義縣新港鄉", "驗證機構": "環球國際驗證股份有限公司", "政府認證標章": "產銷履歷 (TAP)"},
        {"追溯碼": "115055829104", "產品名稱": "履歷小白菜 (250g/包)", "生產者/農場": "雲林二崙青農蔬菜產銷班", "產地": "雲林縣二崙鄉", "驗證機構": "采園生態驗證有限公司", "政府認證標章": "產銷履歷 (TAP)"},
        {"追溯碼": "CAS-041209", "產品名稱": "嚴選截切花椰菜", "生產者/農場": "彰化溪湖農產加工中心", "產地": "彰化縣溪湖鎮", "驗證機構": "台灣優良農產品發展協會", "政府認證標章": "CAS 台灣優良農產品"},
    ]
    sample_certs = []
    for s in sample_raw:
        st_text, st_level = evaluate_cert_status(None, is_sample=True)
        sample_certs.append({
            **s,
            "產地縣市": extract_county_from_origin(s["產地"]),
            "效期狀態": st_text,
            "效期等級": st_level,
            "資料來源類型": "示範範例",
        })

    # 1) 優先讀取本地官方快取 CSV（比照 pxmart_stores_cache.csv，最穩定）
    if os.path.exists(TAP_CACHE_FILE):
        try:
            cache_df = pd.read_csv(TAP_CACHE_FILE, dtype=str).fillna("")
            required = ["追溯碼", "產品名稱", "生產者/農場", "產地", "驗證機構", "政府認證標章", "效期狀態"]
            if len(cache_df) > 0 and all(col in cache_df.columns for col in required):
                if "產地縣市" not in cache_df.columns:
                    cache_df["產地縣市"] = cache_df["產地"].apply(extract_county_from_origin)
                if "效期等級" not in cache_df.columns:
                    cache_df["效期等級"] = "info"
                if "資料來源類型" not in cache_df.columns:
                    cache_df["資料來源類型"] = "官方快取"
                df = pd.concat([cache_df, pd.DataFrame(sample_certs)], ignore_index=True)
                df = df.drop_duplicates(subset=["追溯碼", "產品名稱", "生產者/農場"]).reset_index(drop=True)
                source_label = f"本地官方快取（{len(cache_df)} 筆）+ 示範庫（{len(sample_certs)} 筆）"
                return df, source_label
        except Exception:
            pass

    # 2) 無快取時才即時呼叫農業部產銷履歷 API
    url = "https://data.moa.gov.tw/Service/OpenData/Resume/ResumeData_Plus.aspx"
    records = []
    api_err = None
    first_keys_hint = ""
    try:
        res = requests.get(url, params={"$top": 300}, timeout=12)
        res.raise_for_status()
        data = res.json()
        if isinstance(data, list) and len(data) > 0:
            if isinstance(data[0], dict):
                first_keys_hint = ", ".join(list(data[0].keys())[:6])
            for item in data:
                if not isinstance(item, dict):
                    continue
                trace = item.get("Tracecode") or item.get("追溯號碼") or item.get("追溯碼") or ""
                product = item.get("ProductName") or item.get("產品名稱") or item.get("品名") or ""
                producer = (
                    item.get("Producer") or item.get("經營業者")
                    or item.get("農產品經營業者") or item.get("農產品經營者") or ""
                )
                origin = item.get("Place") or item.get("產地") or item.get("產地縣市") or ""
                org = item.get("CertificationName") or item.get("驗證機構") or ""
                raw_expiry = (
                    item.get("ValidDate") or item.get("ExpiryDate") or item.get("EndDate")
                    or item.get("有效日期") or item.get("驗證有效期限")
                    or item.get("有效期限") or item.get("ExpireDate") or item.get("認證到期日")
                )
                status_text, status_level = evaluate_cert_status(raw_expiry, is_sample=False)
                origin_str = str(origin).strip() if origin else "未提供"
                records.append({
                    "追溯碼": str(trace).strip() if trace else "未提供",
                    "產品名稱": str(product).strip() if product else "未標示",
                    "生產者/農場": str(producer).strip() if producer else "未標示",
                    "產地": origin_str,
                    "產地縣市": extract_county_from_origin(origin_str),
                    "驗證機構": str(org).strip() if org else "未標示",
                    "政府認證標章": "產銷履歷 (TAP)",
                    "效期狀態": status_text,
                    "效期等級": status_level,
                    "資料來源類型": "官方 API",
                })
        else:
            api_err = "API 回傳空資料"
    except Exception as e:
        api_err = str(e)[:60]

    df = pd.DataFrame(records + sample_certs)
    if not df.empty:
        df = df.drop_duplicates(subset=["追溯碼", "產品名稱", "生產者/農場"]).reset_index(drop=True)

    if records:
        all_unmapped = all(r["產品名稱"] == "未標示" and r["追溯碼"] == "未提供" for r in records)
        if all_unmapped:
            source_label = f"農業部 API 有回應（{len(records)} 筆）但欄位待確認（{first_keys_hint}）+ 示範庫"
        else:
            source_label = f"農業部產銷履歷 API（{len(records)} 筆）+ 示範庫（{len(sample_certs)} 筆）"
    else:
        reason = f"API 暫無法讀取：{api_err}" if api_err else "API 無資料"
        source_label = f"示範認證資料庫（{len(sample_certs)} 筆｜{reason}）"
    return df, source_label


SAMPLE_TRACE_CODES = {
    "115098210442", "115077319820", "115066102938", "115055829104", "CAS-041209"
}

REGION_GROUPS = [
    ["台北市", "新北市", "基隆市", "桃園市", "新竹市", "新竹縣", "宜蘭縣"],
    ["苗栗縣", "台中市", "彰化縣", "南投縣", "雲林縣"],
    ["嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣", "澎湖縣"],
    ["花蓮縣", "台東縣"],
    ["金門縣", "連江縣", "澎湖縣"],
]

# 12 項常見全聯蔬果（每類 3 項，對齊 Tab 4 漲價預測分類）
STAPLE_ITEMS = [
    # 短期葉菜類
    {"name": "🥗 有機青江菜 (250g/包)", "report_name": "青江菜", "category": "短期葉菜類",
     "ws_kw": "青江", "report_kw": "青江", "match_name_kw": "青江", "tap_kw": "青江",
     "weight_kg": 0.25, "def_ws": 29.4, "def_origin": "桃園市八德區", "def_farm": "八德有機蔬菜產銷班",
     "def_cert": "台灣有機農產品", "def_code": "115077319820"},
    {"name": "🌿 履歷空心菜 (250g/包)", "report_name": "空心菜 (蕹菜)", "category": "短期葉菜類",
     "ws_kw": "蕹菜", "report_kw": "蕹菜", "match_name_kw": "蕹菜|空心菜", "tap_kw": "蕹菜|空心菜",
     "weight_kg": 0.25, "def_ws": 38.0, "def_origin": "嘉義縣新港鄉", "def_farm": "新港精緻農業合作社",
     "def_cert": "產銷履歷 (TAP)", "def_code": "115066102938"},
    {"name": "🌱 履歷小白菜 (250g/包)", "report_name": "小白菜", "category": "短期葉菜類",
     "ws_kw": "小白菜", "report_kw": "小白菜", "match_name_kw": "小白菜", "tap_kw": "小白菜",
     "weight_kg": 0.25, "def_ws": 31.0, "def_origin": "雲林縣二崙鄉", "def_farm": "二崙青農產銷班",
     "def_cert": "產銷履歷 (TAP)", "def_code": "115055829104"},
    # 高冷／包葉菜
    {"name": "🥬 履歷高麗菜 (約 1.2kg/顆)", "report_name": "甘藍 (高麗菜)", "category": "高冷／包葉菜",
     "ws_kw": "甘藍", "report_kw": "甘藍", "match_name_kw": "甘藍|高麗菜", "tap_kw": "甘藍|高麗菜",
     "weight_kg": 1.20, "def_ws": 26.5, "def_origin": "雲林縣西螺鎮", "def_farm": "漢光果菜生產合作社",
     "def_cert": "產銷履歷 (TAP)", "def_code": "115098210442"},
    {"name": "🥦 嚴選花椰菜 (約 450g/顆)", "report_name": "花椰菜", "category": "高冷／包葉菜",
     "ws_kw": "花椰菜", "report_kw": "花椰菜", "match_name_kw": "花椰菜", "tap_kw": "花椰菜",
     "weight_kg": 0.45, "def_ws": 48.5, "def_origin": "彰化縣溪湖鎮", "def_farm": "溪湖農產加工中心",
     "def_cert": "CAS 台灣優良農產品", "def_code": "CAS-041209"},
    {"name": "🥬 包心大白菜 (約 900g/顆)", "report_name": "大白菜 (包心白)", "category": "高冷／包葉菜",
     "ws_kw": "包心|大白菜|結球白", "report_kw": "包心|大白菜", "match_name_kw": "大白菜|包心|結球白", "tap_kw": "大白菜|包心|結球白",
     "weight_kg": 0.90, "def_ws": 24.0, "def_origin": "雲林縣（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-CAB"},
    # 瓜果／水果類
    {"name": "🥒 小黃瓜 (約 300g/盒)", "report_name": "小黃瓜 (花胡瓜)", "category": "瓜果／水果類",
     "ws_kw": "花胡瓜|胡瓜", "report_kw": "胡瓜", "match_name_kw": "小黃瓜|胡瓜", "tap_kw": "小黃瓜|花胡瓜|胡瓜",
     "weight_kg": 0.30, "def_ws": 45.0, "def_origin": "雲林／屏東（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-CUC"},
    {"name": "🍅 牛番茄 (約 600g/盒)", "report_name": "牛番茄 (番茄)", "category": "瓜果／水果類",
     "ws_kw": "番茄", "report_kw": "番茄", "match_name_kw": "番茄", "tap_kw": "番茄",
     "weight_kg": 0.60, "def_ws": 50.0, "def_origin": "嘉義／南投（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-TOM"},
    {"name": "🍌 香蕉 (約 600g/串)", "report_name": "香蕉", "category": "瓜果／水果類",
     "ws_kw": "香蕉", "report_kw": "香蕉", "match_name_kw": "香蕉", "tap_kw": "香蕉",
     "weight_kg": 0.60, "def_ws": 36.0, "def_origin": "屏東／高雄（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-BAN"},
    # 根莖／菇類（避險）
    {"name": "🥕 紅蘿蔔 (約 600g/袋)", "report_name": "紅蘿蔔 (胡蘿蔔)", "category": "根莖／菇類（避險）",
     "ws_kw": "胡蘿蔔", "report_kw": "胡蘿蔔", "match_name_kw": "紅蘿蔔|胡蘿蔔", "tap_kw": "胡蘿蔔|紅蘿蔔",
     "weight_kg": 0.60, "def_ws": 22.0, "def_origin": "雲林／彰化（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-CAR"},
    {"name": "🧅 洋蔥 (約 600g/袋)", "report_name": "洋蔥", "category": "根莖／菇類（避險）",
     "ws_kw": "洋蔥", "report_kw": "洋蔥", "match_name_kw": "洋蔥", "tap_kw": "洋蔥",
     "weight_kg": 0.60, "def_ws": 28.0, "def_origin": "屏東／彰化（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-ONI"},
    {"name": "🍄 金針菇 (約 200g/包)", "report_name": "金針菇", "category": "根莖／菇類（避險）",
     "ws_kw": "金針菇", "report_kw": "金針菇", "match_name_kw": "金針菇", "tap_kw": "金針菇",
     "weight_kg": 0.20, "def_ws": 58.0, "def_origin": "台中霧峰一帶（主產區參考）", "def_farm": "待 API / 門市實報補齊",
     "def_cert": "一般生鮮", "def_code": "DEMO-MUSH"},
]


def get_region_counties(county):
    c_norm = str(county).replace("臺", "台")
    for group in REGION_GROUPS:
        if any(g[:2] == c_norm[:2] for g in group):
            return group
    return []


def pick_regional_tap_row(tap_df, tap_kw, store_county, store_id, item_key):
    if tap_df is None or tap_df.empty or "產品名稱" not in tap_df.columns:
        return None, ""
    matched = tap_df[tap_df["產品名稱"].astype(str).str.contains(tap_kw, case=False, na=False)]
    if matched.empty:
        return None, ""

    # 優先使用非示範庫的 API 紀錄
    non_sample = matched[~matched["追溯碼"].astype(str).str.strip().isin(SAMPLE_TRACE_CODES)]
    pool = non_sample if not non_sample.empty else matched

    match_scope = "同品類參考"
    if "產地" in pool.columns:
        origin_norm = pool["產地"].astype(str).str.replace("臺", "台", regex=False)
        county_short = str(store_county).replace("臺", "台")[:2]
        if county_short:
            same_county = pool[origin_norm.str.contains(county_short, na=False)]
            if not same_county.empty:
                pool = same_county
                match_scope = "同縣市參考"
            else:
                region_counties = get_region_counties(store_county)
                if region_counties:
                    pattern = "|".join(c[:2] for c in region_counties)
                    same_region = pool[origin_norm.str.contains(pattern, na=False)]
                    if not same_region.empty:
                        pool = same_region
                        match_scope = "同區域參考"

    # 依門市 ID 與品項做穩定雜湊，避免所有門市都顯示同一筆 iloc[0]
    seed = f"{store_id}_{item_key}".encode("utf-8")
    idx = zlib.crc32(seed) % len(pool)
    return pool.iloc[idx], match_scope


def build_store_veggie_items(store_row, wholesale_df, tap_df, reports_df):
    market_kw = str(store_row["對應批發市場"])
    store_name = str(store_row["門市名稱"])
    store_id = str(store_row.get("門市ID", store_name))
    store_county = str(store_row.get("縣市", ""))

    local_ws = wholesale_df[wholesale_df["市場名稱"].str.contains(market_kw, na=False)]
    if local_ws.empty:
        local_ws = wholesale_df

    store_reports = pd.DataFrame()
    if reports_df is not None and not reports_df.empty and "門市名稱" in reports_df.columns:
        store_reports = reports_df[reports_df["門市名稱"].astype(str) == store_name]

    items = []
    for spec in STAPLE_ITEMS:
        matched_ws = local_ws[local_ws["作物名稱"].str.contains(spec["ws_kw"], na=False)]
        if matched_ws.empty:
            matched_ws = wholesale_df[wholesale_df["作物名稱"].str.contains(spec["ws_kw"], na=False)]
        ws_price = round(float(matched_ws["平均價"].mean()), 1) if not matched_ws.empty else spec["def_ws"]

        rep = pd.DataFrame()
        if not store_reports.empty:
            rep_mask = (
                (store_reports["對應批發關鍵字"].astype(str) == spec["report_kw"])
                | store_reports["蔬菜名稱"].astype(str).str.contains(spec["match_name_kw"], case=False, na=False)
            )
            rep = store_reports[rep_mask]

        if not rep.empty:
            r0 = rep.iloc[0]
            is_real = True
            price_num = pd.to_numeric(r0.get("全聯售價(元/包或顆)"), errors="coerce")
            price_val = int(round(price_num)) if pd.notna(price_num) else 0
            price_label = f"NT$ {price_val} ・門市實報"
            cert = str(r0["標示認證"]) if pd.notna(r0.get("標示認證")) else "未標示"

            raw_origin = r0.get("產地縣市", "")
            raw_trace = r0.get("包裝追溯碼", "")
            rep_origin = str(raw_origin).strip() if pd.notna(raw_origin) else ""
            rep_trace = str(raw_trace).strip() if pd.notna(raw_trace) else ""

            origin = rep_origin if rep_origin else "未填寫（依實際包裝為準）"
            farm = "門市包裝實報" if (rep_origin or rep_trace) else "未填寫（本次實報僅記價格）"
            trace_code = rep_trace if rep_trace else "未填寫"
            raw_note = r0.get("回報備註", "")
            note = str(raw_note).strip() if pd.notna(raw_note) and str(raw_note).strip() else "門市實拍回報"
            source_type = "real"
            source_label = "門市實報"
        else:
            is_real = False
            est_price = max(25, int(round(ws_price * spec["weight_kg"] * 2.4)))
            price_label = f"約 NT$ {est_price} ・參考價"
            note = f"依{market_kw}批發均價推估"

            t_row, match_scope = pick_regional_tap_row(
                tap_df, spec["tap_kw"], store_county, store_id, spec["report_kw"]
            )
            if t_row is not None:
                origin = str(t_row["產地"])
                farm = str(t_row["生產者/農場"])
                cert = str(t_row["政府認證標章"])
                trace_code = str(t_row["追溯碼"])
                if trace_code.strip() in SAMPLE_TRACE_CODES or trace_code.startswith("DEMO-"):
                    source_type = "demo"
                    source_label = "示範範例（非即時批次）"
                else:
                    source_type = "api"
                    source_label = f"API {match_scope}（非即時批次）"
            else:
                origin = spec["def_origin"]
                farm = spec["def_farm"]
                cert = spec["def_cert"]
                trace_code = spec["def_code"]
                source_type = "demo"
                source_label = "主產區參考範例（非即時批次）"

        items.append({
            "name": spec["name"],
            "category": spec["category"],
            "is_real": is_real,
            "price_label": price_label,
            "ws_price": ws_price,
            "market_kw": market_kw,
            "origin": origin,
            "farm": farm,
            "cert": cert,
            "trace_code": trace_code,
            "source_type": source_type,
            "source_label": source_label,
            "note": note,
        })

    # 排序：門市實報 > 官方 API 參考 > 示範範例
    priority = {"real": 0, "api": 1, "demo": 2}
    items.sort(key=lambda x: priority.get(x["source_type"], 3))
    return items


# ==========================================
# 3. 讀取／儲存永久回報紀錄（CSV）
# ==========================================
def load_retail_reports():
    if os.path.exists(REPORTS_CSV_FILE):
        try:
            df = pd.read_csv(REPORTS_CSV_FILE)
            for col in ["產地縣市", "包裝追溯碼"]:
                if col not in df.columns:
                    df[col] = ""
            return df
        except Exception:
            pass
    default_df = pd.DataFrame([
        {"門市名稱": "全聯福利中心 淡水學府店", "蔬菜名稱": "甘藍 (高麗菜)", "對應批發關鍵字": "甘藍", "全聯售價(元/包或顆)": 69, "約略重量(公斤)": 1.2, "標示認證": "產銷履歷 (TAP)", "產地縣市": "", "包裝追溯碼": "", "回報備註": "架上常態價", "更新時間": "2026-12-26 10:30"},
        {"門市名稱": "全聯福利中心 中壢內壢店", "蔬菜名稱": "有機青江菜", "對應批發關鍵字": "青江", "全聯售價(元/包或顆)": 39, "約略重量(公斤)": 0.25, "標示認證": "台灣有機農產品", "產地縣市": "", "包裝追溯碼": "", "回報備註": "250g 小包裝", "更新時間": "2026-12-26 11:15"},
        {"門市名稱": "全聯福利中心 台北信義松隆店", "蔬菜名稱": "履歷空心菜", "對應批發關鍵字": "蕹菜", "全聯售價(元/包或顆)": 25, "約略重量(公斤)": 0.25, "標示認證": "產銷履歷 (TAP)", "產地縣市": "", "包裝追溯碼": "", "回報備註": "🏷️ 惜食 6 折貼紙", "更新時間": "2026-12-26 14:20"},
    ])
    default_df.to_csv(REPORTS_CSV_FILE, index=False, encoding="utf-8-sig")
    return default_df


# ==========================================
# 4. 天氣預測層：Open-Meteo 預報 ＋ 近幾年相似風雨比對
# ==========================================
PRODUCTION_AREAS = {
    "雲林西螺（葉菜類主產地：空心菜/小白菜/高麗菜）": {"lat": 23.80, "lon": 120.46},
    "屏東高樹／里港（水果主產地：香蕉/木瓜/蓮霧/芭樂）": {"lat": 22.78, "lon": 120.49},
    "宜蘭三星（青蔥與北部葉菜產地）": {"lat": 24.67, "lon": 121.65},
}

HISTORICAL_EVENTS = [
    {"事件名稱": "2024 凱米颱風（強風豪雨）", "start": "2024-07-24", "end": "2024-07-26", "fallback_rain": 220.0, "fallback_wind": 84.0, "leafy_surge": 45, "cabbage_surge": 34, "fruit_surge": 28, "root_surge": 7},
    {"事件名稱": "2024 山陀兒颱風（強風滯留）", "start": "2024-10-01", "end": "2024-10-03", "fallback_rain": 145.0, "fallback_wind": 88.0, "leafy_surge": 35, "cabbage_surge": 26, "fruit_surge": 36, "root_surge": 6},
    {"事件名稱": "2024 康芮颱風（全台強陣風）", "start": "2024-10-30", "end": "2024-11-01", "fallback_rain": 130.0, "fallback_wind": 92.0, "leafy_surge": 32, "cabbage_surge": 30, "fruit_surge": 34, "root_surge": 5},
    {"事件名稱": "2026 南台灣豪雨（高雨低風）", "start": "2026-08-30", "end": "2026-09-02", "fallback_rain": 190.0, "fallback_wind": 38.0, "leafy_surge": 38, "cabbage_surge": 22, "fruit_surge": 14, "root_surge": 4},
    {"事件名稱": "2026 薔琵颱風（山區大雨農損）", "start": "2026-10-23", "end": "2026-10-25", "fallback_rain": 160.0, "fallback_wind": 70.0, "leafy_surge": 40, "cabbage_surge": 48, "fruit_surge": 22, "root_surge": 8},
    {"事件名稱": "2024 梅雨鋒面連日大雨", "start": "2024-05-27", "end": "2024-05-29", "fallback_rain": 85.0, "fallback_wind": 36.0, "leafy_surge": 18, "cabbage_surge": 12, "fruit_surge": 8, "root_surge": 2},
    {"事件名稱": "2025 春季平穩晴朗期（基準）", "start": "2025-03-10", "end": "2025-03-12", "fallback_rain": 4.0, "fallback_wind": 22.0, "leafy_surge": 2, "cabbage_surge": 1, "fruit_surge": 2, "root_surge": 0},
]


@st.cache_data(ttl=1800)
def fetch_area_forecast(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {"latitude": lat, "longitude": lon, "daily": "precipitation_sum,wind_gusts_10m_max", "timezone": "Asia/Taipei", "forecast_days": 7}
    try:
        res = requests.get(url, params=params, timeout=6)
        res.raise_for_status()
        d = res.json()["daily"]
        return pd.DataFrame({
            "日期": d["time"],
            "日雨量(mm)": [round(float(x or 0), 1) for x in d["precipitation_sum"]],
            "最大陣風(km/h)": [round(float(x or 0), 1) for x in d["wind_gusts_10m_max"]],
        }), "Open-Meteo 即時預報 API"
    except Exception:
        dates = [(datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        return pd.DataFrame({
            "日期": dates,
            "日雨量(mm)": [2.0, 5.5, 12.0, 3.0, 0.0, 1.5, 4.0],
            "最大陣風(km/h)": [24.0, 28.5, 32.0, 26.0, 20.5, 22.0, 25.0],
        }), "備援預報資料"


@st.cache_data(ttl=86400)
def fetch_historical_weather_events(lat, lon):
    url = "https://archive-api.open-meteo.com/v1/archive"
    end_limit = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
    params = {"latitude": lat, "longitude": lon, "start_date": "2024-01-01", "end_date": end_limit, "daily": "precipitation_sum,wind_gusts_10m_max", "timezone": "Asia/Taipei"}
    archive_df = None
    src_label = "內建歷史氣象基準"
    try:
        res = requests.get(url, params=params, timeout=8)
        res.raise_for_status()
        d = res.json()["daily"]
        archive_df = pd.DataFrame({
            "date": d["time"],
            "rain": pd.to_numeric(d["precipitation_sum"], errors="coerce").fillna(0.0),
            "wind": pd.to_numeric(d["wind_gusts_10m_max"], errors="coerce").fillna(0.0),
        })
        src_label = "Open-Meteo 近 3 年歷史氣象 Archive API"
    except Exception:
        pass

    enriched = []
    for ev in HISTORICAL_EVENTS:
        rain_3d, wind_max = ev["fallback_rain"], ev["fallback_wind"]
        if archive_df is not None:
            sub = archive_df[(archive_df["date"] >= ev["start"]) & (archive_df["date"] <= ev["end"])]
            if not sub.empty and float(sub["wind"].max()) > 0:
                rain_3d = round(float(sub["rain"].sum()), 1)
                wind_max = round(float(sub["wind"].max()), 1)
        enriched.append({**ev, "歷史3日雨量(mm)": rain_3d, "歷史最大陣風(km/h)": wind_max})
    return pd.DataFrame(enriched), src_label


def predict_surge_by_similarity(target_rain, target_wind, events_df):
    df = events_df.copy()
    sims = []
    for _, row in df.iterrows():
        dist = math.sqrt(((target_rain - row["歷史3日雨量(mm)"]) / 150.0) ** 2 + ((target_wind - row["歷史最大陣風(km/h)"]) / 60.0) ** 2)
        sims.append(round(100.0 / (1.0 + 1.5 * dist), 1))
    df["風雨相似度(%)"] = sims
    top3 = df.sort_values("風雨相似度(%)", ascending=False).head(3)
    weights = [(s / 100.0) ** 3 for s in top3["風雨相似度(%)"]]
    w_sum = sum(weights) or 1.0
    wavg = lambda c: round(sum(w * v for w, v in zip(weights, top3[c])) / w_sum, 1)
    badge = lambda p: "🔴 高漲價風險" if p >= 25 else ("🟡 中度留意" if p >= 12 else "🟢 價格平穩")
    p_leafy, p_cab, p_fruit, p_root = wavg("leafy_surge"), wavg("cabbage_surge"), wavg("fruit_surge"), wavg("root_surge")
    preds = pd.DataFrame([
        {"作物類別": "短期葉菜類", "代表品項": "空心菜、青江菜、小白菜", "預估批發漲幅(%)": p_leafy, "風險燈號": badge(p_leafy), "遞延時間": "雨後 2～5 天"},
        {"作物類別": "高冷／包葉菜", "代表品項": "高麗菜、大白菜、花椰菜", "預估批發漲幅(%)": p_cab, "風險燈號": badge(p_cab), "遞延時間": "雨後 3～7 天"},
        {"作物類別": "瓜果／水果類", "代表品項": "香蕉、木瓜、芭樂、蓮霧", "預估批發漲幅(%)": p_fruit, "風險燈號": badge(p_fruit), "遞延時間": "強風後 14～30 天"},
        {"作物類別": "根莖／菇類（避險）", "代表品項": "紅蘿蔔、洋蔥、金針菇", "預估批發漲幅(%)": p_root, "風險燈號": badge(p_root), "遞延時間": "幾乎無影響"},
    ])
    return top3, preds


# ==========================================
# 5. 初始化狀態與載入資料
# ==========================================
if "retail_reports" not in st.session_state:
    st.session_state.retail_reports = load_retail_reports()
if "map_center" not in st.session_state:
    st.session_state.map_center = [23.75, 120.95]
if "map_zoom" not in st.session_state:
    st.session_state.map_zoom = 8
if "search_pin" not in st.session_state:
    st.session_state.search_pin = None
if "selected_store_id" not in st.session_state:
    st.session_state.selected_store_id = None
if "last_county" not in st.session_state:
    st.session_state.last_county = None
if "last_map_click" not in st.session_state:
    st.session_state.last_map_click = None

stores_df, stores_src = fetch_all_pxmart_stores()
wholesale_df, wholesale_src = fetch_wholesale_prices()
tap_df, tap_src = fetch_tap_certifications()

# ==========================================
# 6. 側邊欄與 Hero 頂部漸層橫幅
# ==========================================
with st.sidebar:
    st.markdown("### 🥬 生鮮雷達控制台")
    st.markdown(
        f"<div class='sidebar-stat'>"
        f"<b>🏪 全台門市</b><br>{html.escape(stores_src)}<br><br>"
        f"<b>📊 批發行情</b><br>{html.escape(wholesale_src)}<br><br>"
        f"<b>🛡️ 政府認證</b><br>{html.escape(tap_src)}"
        f"</div>",
        unsafe_allow_html=True
    )
    if st.button("🔄 重新抓取全台全聯座標", width="stretch"):
        fetch_all_pxmart_stores.clear()
        if os.path.exists(STORES_CACHE_FILE):
            os.remove(STORES_CACHE_FILE)
        st.rerun()
    st.markdown("---")
    gemini_key = st.text_input("🔑 Gemini API Key（選填）", type="password", placeholder="貼上金鑰啟用 AI 即時分析")
    st.markdown(
        "<div class='sidebar-stat'>"
        "<b>💡 快速導覽</b><br>"
        "1. 先選縣市或搜尋地址定位<br>"
        "2. 點擊地圖上的<b>藍色圓點</b><br>"
        "3. 右側立即顯示菜源、菜價與認證"
        "</div>",
        unsafe_allow_html=True
    )

# Hero Banner
st.markdown(f"""
<div class="hero-banner">
    <div class="hero-title">🥬 全台全聯生鮮地圖・溯源與菜價雷達</div>
    <div class="hero-sub">結合全台灣門市地圖、農業部即時交易行情與產銷履歷 API，以及 Open-Meteo 產地豪雨颱風漲價預測</div>
    <div class="hero-badges">
        <span class="hero-pill">🗺️ 已收錄 {len(stores_df)} 間全台全聯</span>
        <span class="hero-pill">📊 農業部即時批發菜價</span>
        <span class="hero-pill">🛡️ TAP 產銷履歷 / 有機 / CAS</span>
        <span class="hero-pill">⛈️ 近 3 年風雨相似度預測</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 7. 四大核心分頁
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ 全台全聯互動地圖",
    "🛡️ 菜源與政府認證查詢",
    "🤖 AI 買菜與食安顧問",
    "⛈️ 天氣與漲價預測雷達"
])

# ---------- TAB 1: Google Maps 風格全台全聯地圖 ----------
with tab1:
    with st.container(border=True):
        s1, s2, s3, s4 = st.columns([2.3, 1.2, 0.75, 0.75])
        addr_query = s1.text_input(
            "搜尋位置",
            placeholder="🔍 輸入地址、學校或地標（例：淡江大學、中壢火車站、台北信義區）...",
            label_visibility="collapsed"
        )
        county_options = ["🇹🇼 全台灣（全部顯示）"] + sorted(stores_df["縣市"].dropna().unique().tolist())

        # 預設先顯示單一縣市，避免一進站就畫 800 多個點造成卡頓
        if "桃園市" in county_options:
            default_county = "桃園市"
        elif "台北市" in county_options:
            default_county = "台北市"
        elif len(county_options) > 1:
            default_county = county_options[1]
        else:
            default_county = county_options[0]

        if st.session_state.get("pending_county"):
            st.session_state.county_filter = st.session_state.pop("pending_county")
        if "county_filter" not in st.session_state or st.session_state.county_filter not in county_options:
            st.session_state.county_filter = default_county

        selected_county = s2.selectbox("縣市篩選", county_options, key="county_filter", label_visibility="collapsed")
        do_search = s3.button("🔍 定位搜尋", width="stretch", type="primary")
        do_reset = s4.button("🇹🇼 回到全台", width="stretch")

    if do_reset:
        st.session_state.pending_county = "🇹🇼 全台灣（全部顯示）"
        st.session_state.map_center = [23.75, 120.95]
        st.session_state.map_zoom = 8
        st.session_state.search_pin = None
        st.session_state.last_map_click = None
        st.session_state.last_county = "🇹🇼 全台灣（全部顯示）"
        st.rerun()

    if do_search and addr_query.strip():
        q = addr_query.strip()
        direct_hit = stores_df[
            stores_df["門市名稱"].str.contains(q, case=False, na=False) |
            stores_df["地址"].str.contains(q, case=False, na=False)
        ]
        lat, lon, display_name = geocode_taiwan_address(q)
        if lat is not None:
            st.session_state.map_center = [lat, lon]
            st.session_state.map_zoom = 14
            st.session_state.search_pin = {"lat": lat, "lon": lon, "label": display_name}
            st.success(f"📍 已定位至：{display_name}")
        elif not direct_hit.empty:
            first = direct_hit.iloc[0]
            st.session_state.map_center = [first["lat"], first["lon"]]
            st.session_state.map_zoom = 15
            st.session_state.search_pin = None
            st.session_state.selected_store_id = first["門市ID"]
            st.success(f"📍 已定位至：{first['門市名稱']}")
        else:
            st.warning(f"找不到「{q}」的座標，建議加上縣市名稱再試一次。")

    # 依縣市篩選門市
    if selected_county == "🇹🇼 全台灣（全部顯示）":
        map_stores = stores_df
    else:
        map_stores = stores_df[stores_df["縣市"] == selected_county]

    # 只在首次載入或切換縣市時重新置中，避免拖曳／點擊後地圖一直跳回去
    if not do_search and st.session_state.last_county != selected_county:
        st.session_state.last_county = selected_county
        st.session_state.search_pin = None
        st.session_state.last_map_click = None
        if selected_county == "🇹🇼 全台灣（全部顯示）":
            st.session_state.map_center = [23.75, 120.95]
            st.session_state.map_zoom = 8
        elif not map_stores.empty:
            st.session_state.map_center = [map_stores["lat"].mean(), map_stores["lon"].mean()]
            st.session_state.map_zoom = 11
            st.session_state.selected_store_id = map_stores.iloc[0]["門市ID"]
    elif do_search:
        st.session_state.last_county = selected_county

    # 若有搜尋地標，計算距離最近的 8 間門市並自動併入地圖（避免跨縣市看不到）
    nearby_list = None
    if st.session_state.search_pin:
        p_lat, p_lon = st.session_state.search_pin["lat"], st.session_state.search_pin["lon"]
        dists = nearest_distances_km(stores_df, p_lat, p_lon)
        stores_with_dist = stores_df.assign(**{"距離(公里)": [round(d, 2) for d in dists]})
        nearby_list = stores_with_dist.sort_values("距離(公里)").head(8)
        map_stores = pd.concat(
            [map_stores, nearby_list.drop(columns=["距離(公里)"])],
            ignore_index=True
        ).drop_duplicates(subset=["門市ID"])

    # 確保目前選中的門市（例如搜尋直達跨縣市門市）也有畫在地圖上
    if st.session_state.selected_store_id is not None and st.session_state.selected_store_id not in map_stores["門市ID"].values:
        sel_rows = stores_df[stores_df["門市ID"] == st.session_state.selected_store_id]
        if not sel_rows.empty:
            map_stores = pd.concat([map_stores, sel_rows], ignore_index=True)

    col_map, col_detail = st.columns([1.28, 1.12], gap="large")

    with col_map:
        perf_hint = "（提示：切換單一縣市會更滑順）" if len(map_stores) > 300 else ""
        st.caption(f"目前地圖顯示 **{len(map_stores)} 間**全聯門市{perf_hint}（點擊圓點即可在右側查看菜源與菜價）")

        # 效能優化：開啟 Canvas 畫布繪製 + 輕量 CircleMarker + 純文字短 tooltip
        m = folium.Map(
            location=st.session_state.map_center,
            zoom_start=st.session_state.map_zoom,
            tiles="OpenStreetMap",
            prefer_canvas=True,
        )

        if st.session_state.search_pin:
            folium.Marker(
                location=[st.session_state.search_pin["lat"], st.session_state.search_pin["lon"]],
                tooltip=f"搜尋位置：{st.session_state.search_pin['label']}",
                icon=folium.Icon(color="red", icon="search", prefix="fa"),
            ).add_to(m)

        active_id = st.session_state.selected_store_id
        for sid, sname, slat, slon in zip(
            map_stores["門市ID"], map_stores["門市名稱"], map_stores["lat"], map_stores["lon"]
        ):
            is_active = (sid == active_id)
            folium.CircleMarker(
                location=[slat, slon],
                radius=9 if is_active else 6,
                color="#15803D" if is_active else "#005BAC",
                weight=2 if is_active else 1.5,
                fill=True,
                fill_color="#22C55E" if is_active else "#0073E6",
                fill_opacity=0.95 if is_active else 0.85,
                tooltip=str(sname),
            ).add_to(m)

        # 效能優化：只回傳點擊事件，拖曳／縮放不再觸發整頁 rerun
        map_output = st_folium(
            m,
            width="100%",
            height=580,
            key="tw_pxmart_map",
            returned_objects=["last_object_clicked"],
        )

        clicked_pos = map_output.get("last_object_clicked") if map_output else None
        if clicked_pos and clicked_pos.get("lat") is not None and clicked_pos.get("lng") is not None:
            c_lat, c_lng = float(clicked_pos["lat"]), float(clicked_pos["lng"])
            click_key = (round(c_lat, 6), round(c_lng, 6))
            if click_key != st.session_state.last_map_click:
                dists = nearest_distances_km(stores_df, c_lat, c_lng)
                min_i = min(range(len(dists)), key=dists.__getitem__)
                if dists[min_i] < 0.3:
                    st.session_state.last_map_click = click_key
                    st.session_state.selected_store_id = stores_df.iloc[min_i]["門市ID"]

        if nearby_list is not None:
            with st.container(border=True):
                st.markdown("##### 📍 距離搜尋位置最近的全聯門市")
                near_labels = {
                    r["門市ID"]: f"{r['門市名稱']} （約 {r['距離(公里)']} km）"
                    for _, r in nearby_list.iterrows()
                }
                pick_near = st.selectbox(
                    "快速切換最近門市",
                    options=nearby_list["門市ID"].tolist(),
                    format_func=lambda sid: near_labels[sid],
                    label_visibility="collapsed",
                )
                if st.button("查看這間最近門市的菜源與菜價", type="primary"):
                    st.session_state.selected_store_id = pick_near
                    target_r = stores_df[stores_df["門市ID"] == pick_near].iloc[0]
                    st.session_state.map_center = [target_r["lat"], target_r["lon"]]
                    st.session_state.map_zoom = 16
                    st.rerun()

    # 右側資訊區：美編生鮮卡片清單（徹底解決表格太擠被截斷的問題）
    with col_detail:
        if st.session_state.selected_store_id is None and not map_stores.empty:
            st.session_state.selected_store_id = map_stores.iloc[0]["門市ID"]
        matched_store = stores_df[stores_df["門市ID"] == st.session_state.selected_store_id]
        store_row = matched_store.iloc[0] if not matched_store.empty else stores_df.iloc[0]

        items = build_store_veggie_items(store_row, wholesale_df, tap_df, st.session_state.retail_reports)
        n_real = sum(1 for x in items if x["source_type"] == "real")
        n_api = sum(1 for x in items if x["source_type"] == "api")
        n_demo = sum(1 for x in items if x["source_type"] == "demo")

        st.markdown(f"""
        <div class="store-header-card">
            <div class="store-title">🛒 {html.escape(str(store_row['門市名稱']))}</div>
            <div class="store-meta">
                📍 <b>門市位置</b>：{html.escape(str(store_row['地址']))}<br>
                🏛️ <b>行情對照</b>：{html.escape(str(store_row['縣市']))} ⇄ {html.escape(str(store_row['對應批發市場']))}批發市場<br>
                📦 <b>品項來源</b>：共 {len(items)} 項 ｜ 實報 {n_real} ・API 參考 {n_api} ・範例 {n_demo}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 篩選列：依 Tab 4 四大分類篩選 + 只看實報
        fc1, fc2 = st.columns([1.4, 1])
        cat_opts = ["全部分類"] + list(dict.fromkeys(it["category"] for it in STAPLE_ITEMS))
        picked_cat = fc1.selectbox("分類篩選", cat_opts, key="tab1_cat_filter", label_visibility="collapsed")
        only_real = fc2.checkbox("只看門市實報", value=False, key="tab1_only_real")

        view_items = items
        if picked_cat != "全部分類":
            view_items = [x for x in view_items if x["category"] == picked_cat]
        if only_real:
            view_items = [x for x in view_items if x["is_real"]]

        st.caption("ℹ️ 標示「非即時批次」者為依區域與品類配對之政府 API／參考資料；實拍包裝後可用下方表單覆蓋為門市實報。")

        with st.container(height=470):
            if not view_items:
                st.info("目前篩選條件下尚無品項，可切換回「全部分類」或取消勾選「只看門市實報」。")
            for item in view_items:
                price_cls = "price-real" if item["is_real"] else "price-est"
                src_cls = {
                    "real": "src-real",
                    "api": "src-api",
                    "demo": "src-demo",
                }.get(item["source_type"], "src-demo")
                st.markdown(f"""
                <div class="veggie-card">
                    <div class="veggie-top">
                        <div class="veggie-name">
                            {html.escape(item['name'])}
                            <span class="cat-pill">{html.escape(item['category'])}</span>
                        </div>
                        <div class="{price_cls}">{html.escape(item['price_label'])}</div>
                    </div>
                    <div class="veggie-sub">
                        {cert_badge_html(item['cert'])}<span style="color:#64748B;">追溯碼：{html.escape(str(item['trace_code']))}</span><span class="src-tag {src_cls}">{html.escape(item['source_label'])}</span><br>
                        🚜 <b>菜的來源地</b>：{html.escape(str(item['origin']))}（{html.escape(str(item['farm']))}）<br>
                        📊 <b>鄰近批發均價</b>：NT$ {item['ws_price']} / 公斤 ｜ 📝 {html.escape(item['note'])}
                    </div>
                </div>
                """, unsafe_allow_html=True)

        with st.expander(f"➕ 回報「{store_row['門市名稱']}」今日實際架上菜價 / 包裝溯源"):
            with st.form("store_report_form"):
                report_veg_options = [it["report_name"] for it in STAPLE_ITEMS]
                report_kw_map = {it["report_name"]: it["report_kw"] for it in STAPLE_ITEMS}

                rc1, rc2 = st.columns(2)
                r_veg = rc1.selectbox("選擇蔬果", report_veg_options)
                r_price = rc2.number_input("全聯實際售價 (元)", min_value=1, value=35)

                rc3, rc4 = st.columns(2)
                r_weight = rc3.number_input(
                    "約略重量 (公斤)",
                    min_value=0.05,
                    value=0.25,
                    step=0.05,
                    help="參考：葉菜小包約 0.25、花椰菜約 0.45、大白菜約 0.9、高麗菜約 1.2"
                )
                r_cert = rc4.selectbox(
                    "包裝政府認證",
                    ["產銷履歷 (TAP)", "台灣有機農產品", "CAS 台灣優良農產品", "臺灣農產品生產追溯 (QR)", "一般生鮮"]
                )

                rc5, rc6 = st.columns(2)
                r_origin = rc5.text_input("包裝產地（選填）", placeholder="例：雲林縣西螺鎮")
                r_trace = rc6.text_input("包裝追溯碼（選填）", placeholder="例：115098210442")

                r_note = st.text_input("備註", value="門市實拍回報（含惜食貼紙可註明）")
                if st.form_submit_button("💾 送出並永久存檔 (CSV)", type="primary", width="stretch"):
                    new_row = pd.DataFrame([{
                        "門市名稱": store_row["門市名稱"],
                        "蔬菜名稱": r_veg,
                        "對應批發關鍵字": report_kw_map[r_veg],
                        "全聯售價(元/包或顆)": r_price,
                        "約略重量(公斤)": r_weight,
                        "標示認證": r_cert,
                        "產地縣市": r_origin.strip(),
                        "包裝追溯碼": r_trace.strip(),
                        "回報備註": r_note.strip(),
                        "更新時間": datetime.now().strftime("%Y-%m-%d %H:%M")
                    }])
                    st.session_state.retail_reports = pd.concat([new_row, st.session_state.retail_reports], ignore_index=True)
                    st.session_state.retail_reports.to_csv(REPORTS_CSV_FILE, index=False, encoding="utf-8-sig")
                    st.success("已永久儲存並更新上方商品卡片！")
                    st.rerun()

# ---------- TAB 2: 菜源與政府認證總查詢 ----------
with tab2:
    h_col, r_col = st.columns([4.2, 1])
    h_col.markdown("### 🛡️ 台灣農產品菜源與政府認證查核中心")
    if r_col.button("🔄 重整認證資料", key="tab2_reload_btn", width="stretch"):
        fetch_tap_certifications.clear()
        st.rerun()
    st.caption(f"資料來源狀態：{tap_src}")

    with st.expander("ℹ️ 資料來源說明與使用限制（為何採用「本地快取＋官方查核入口」雙軌設計？）"):
        st.markdown(
            "1. **公開 API 邊界**：政府開放資料收錄的是驗證與農戶溯源紀錄，**不會公開全聯單一門市當下架上某包菜的批次對應**，該資訊僅印於實體包裝貼紙上。\n"
            "2. **混合查核設計**：本頁上半部可輸入追溯碼／關鍵字或貼上查驗網址，先比對本地資料與門市實報，再直達官方網站覆核；下半部則呈現官方快取／API 統計與篩選清單。\n"
            "3. **欄位與效期說明**：多數政府網站查驗表單不支援直接把 `?code=` 塞進網址，因此提供「一鍵複製追溯碼＋直達官方系統」最穩定；若 API 未附到期欄位，系統會如實標示「未附效期」。"
        )

    # 複製後補齊必要欄位（避免直接修改 cache_data 回傳物件）
    tap_view_df = tap_df.copy()
    for col, default_val in [
        ("產地縣市", "其他 / 未標示"),
        ("資料來源類型", "示範範例"),
        ("效期等級", "info"),
    ]:
        if col not in tap_view_df.columns:
            tap_view_df[col] = default_val

    reps_tab2 = st.session_state.retail_reports.copy() if "retail_reports" in st.session_state else pd.DataFrame()
    for c in ["產地縣市", "包裝追溯碼"]:
        if not reps_tab2.empty and c not in reps_tab2.columns:
            reps_tab2[c] = ""

    # ===== 上半部：官方查核快速通道（免 QR Code） =====
    with st.container(border=True):
        st.markdown("#### 🔗 官方查核快速通道（輸入追溯碼 / 貼上網址）")
        st.caption("輸入包裝上的追溯碼或關鍵字，或直接貼上 http(s):// 查驗網址；免掃 QR Code 即可先比對本地庫並直達官方覆核。")

        qk1, qk2 = st.columns([2.1, 1.1])
        quick_input = qk1.text_input(
            "快速查核輸入",
            key="tab2_quick_input",
            placeholder="輸入追溯碼、菜名（例：115098210442、高麗菜）或貼上 https://... 網址",
            label_visibility="collapsed",
        )
        portal_key = qk2.selectbox(
            "選擇官方查驗系統",
            list(OFFICIAL_PORTALS.keys()),
            key="tab2_portal_pick",
            label_visibility="collapsed",
        )
        selected_portal = OFFICIAL_PORTALS[portal_key]
        raw_q = quick_input.strip()

        if raw_q:
            if raw_q.lower().startswith(("http://", "https://")):
                safe_url, host, is_gov = validate_external_url(raw_q)
                if safe_url:
                    if is_gov:
                        st.success(f"偵測到政府或驗證單位網域（`{host}`），可放心開啟查驗。")
                    else:
                        st.warning(f"偵測到外部網域（`{host}`），非 `.gov.tw` / `.org.tw` 網域，開啟前請確認包裝來源是否正確。")
                    st.link_button("↗ 在新分頁開啟貼上的查驗網址", safe_url, type="primary")
                else:
                    st.error("網址格式不正確，請確認是否為完整的 http:// 或 https:// 網址。")
            else:
                raw_q_norm = raw_q.replace("臺", "台")
                # 1) 查認證庫（優先精確追溯碼比對，找不到再做關鍵字模糊比對）
                exact_mask = (
                    tap_view_df["追溯碼"].fillna("").astype(str).str.strip().str.lower() == raw_q.lower()
                )
                tap_exact = tap_view_df[exact_mask]
                if not tap_exact.empty:
                    tap_hits = tap_exact
                    match_note = "追溯碼精確命中"
                else:
                    t_cols = [c for c in ["追溯碼", "產品名稱", "生產者/農場", "產地"] if c in tap_view_df.columns]
                    t_blob = (
                        tap_view_df[t_cols]
                        .fillna("")
                        .astype(str)
                        .agg(" ".join, axis=1)
                        .str.replace("臺", "台", regex=False)
                    )
                    tap_hits = tap_view_df[t_blob.str.contains(raw_q_norm, case=False, na=False, regex=False)]
                    match_note = "關鍵字比對命中"

                # 2) 查 Tab 1 門市實報
                rep_hits = pd.DataFrame()
                if not reps_tab2.empty:
                    r_cols = [c for c in ["包裝追溯碼", "蔬菜名稱", "門市名稱", "產地縣市"] if c in reps_tab2.columns]
                    r_blob = (
                        reps_tab2[r_cols]
                        .fillna("")
                        .astype(str)
                        .agg(" ".join, axis=1)
                        .str.replace("臺", "台", regex=False)
                    )
                    rep_hits = reps_tab2[r_blob.str.contains(raw_q_norm, case=False, na=False, regex=False)]

                if not tap_hits.empty or not rep_hits.empty:
                    st.success(f"本地比對完成（{match_note}）：認證庫 **{len(tap_hits)}** 筆 ｜ 門市實報 **{len(rep_hits)}** 筆")

                    for _, hr in tap_hits.head(3).iterrows():
                        h_portal = get_portal_for_cert(hr["政府認證標章"])
                        h_src = str(hr.get("資料來源類型", "示範範例"))
                        h_src_cls = "src-demo" if h_src == "示範範例" else "src-api"
                        st.markdown(
                            f"<div class='quick-result-card'>"
                            f"<b>🥬 {html.escape(str(hr['產品名稱']))}</b> {cert_badge_html(hr['政府認證標章'])}"
                            f"<span class='src-tag {h_src_cls}'>{html.escape(h_src)}</span><br>"
                            f"📍 <b>產地</b>：{html.escape(str(hr['產地']))} ｜ "
                            f"🚜 <b>農場</b>：{html.escape(str(hr['生產者/農場']))}<br>"
                            f"🔢 追溯碼：<code class='tap-code'>{html.escape(str(hr['追溯碼']))}</code> ｜ "
                            f"🏛️ 驗證機構：{html.escape(str(hr['驗證機構']))} ｜ "
                            f"狀態：{html.escape(str(hr['效期狀態']))}"
                            f"<a class='tap-official-link' href='{html.escape(h_portal['url'], quote=True)}' target='_blank' rel='noopener noreferrer'>↗ 前往{html.escape(h_portal['short'])}覆核</a>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    if len(tap_hits) > 3:
                        st.caption(f"其餘 {len(tap_hits) - 3} 筆符合紀錄可在下方儀表板搜尋查看。")

                    for _, rr in rep_hits.head(2).iterrows():
                        r_trace = str(rr.get("包裝追溯碼", "")).strip() or "未填寫"
                        r_origin = str(rr.get("產地縣市", "")).strip() or "未填寫"
                        st.markdown(
                            f"<div class='quick-result-card'>"
                            f"<b>🛒 {html.escape(str(rr['門市名稱']))} — {html.escape(str(rr['蔬菜名稱']))}</b>"
                            f"<span class='src-tag src-real'>門市實報</span><br>"
                            f"📍 產地：{html.escape(r_origin)} ｜ 🔢 追溯碼：<code class='tap-code'>{html.escape(r_trace)}</code> ｜ "
                            f"💰 實報 NT$ {html.escape(str(rr.get('全聯售價(元/包或顆)', '-')))} ｜ "
                            f"{html.escape(str(rr.get('回報備註', '')))}"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

                    first_code = str(tap_hits.iloc[0]["追溯碼"]) if not tap_hits.empty else raw_q
                    target_portal = get_portal_for_cert(tap_hits.iloc[0]["政府認證標章"]) if not tap_hits.empty else selected_portal
                    cc1, cc2 = st.columns([1.4, 1])
                    with cc1:
                        st.caption("點右側複製鈕複製追溯碼，再到官網貼上覆核：")
                        st.code(first_code, language=None)
                    with cc2:
                        st.write("")
                        st.link_button(
                            f"↗ 前往{target_portal['short']}覆核",
                            target_portal["url"],
                            type="primary",
                            width="stretch",
                        )
                else:
                    st.info(
                        f"本地快取／API 與門市實報中查無「**{raw_q}**」（政府驗證資料庫筆數龐大，目前僅收錄抽樣區間，查無屬正常現象）。請複製代碼後前往官方系統查驗："
                    )
                    nc1, nc2 = st.columns([1.4, 1])
                    with nc1:
                        st.caption("點右上角圖示一鍵複製：")
                        st.code(raw_q, language=None)
                    with nc2:
                        st.write("")
                        st.link_button(
                            f"↗ 前往 {selected_portal['short']}",
                            selected_portal["url"],
                            type="primary",
                            width="stretch",
                        )
                    st.caption(f"💡 查詢提示：{selected_portal['tip']} 若是全聯架上實拍包裝，也可切回 Tab 1 回報建檔。")
        else:
            pcols = st.columns(len(OFFICIAL_PORTALS))
            for col, (p_label, p_info) in zip(pcols, OFFICIAL_PORTALS.items()):
                col.link_button(f"↗ {p_info['short']}", p_info["url"], width="stretch")
            st.caption("💡 提示：直接點上方按鈕可開啟各政府官方查驗網站；輸入追溯碼則會先查本地資料，再帶出對應官方入口。")

    # ===== 下半部：本地快取／API 統計與查核儀表板 =====
    if st.session_state.pop("pending_tab2_reset", False):
        st.session_state.tab2_search = ""
        st.session_state.tab2_cert = "全部標章"
        st.session_state.tab2_county = "全部縣市"
        st.session_state.tab2_org = "全部機構"
        st.session_state.tab2_src = "全部來源"
        st.session_state.tab2_page = 1

    official_cnt = int(tap_view_df["資料來源類型"].isin(["官方 API", "官方快取"]).sum())
    demo_cnt = int((tap_view_df["資料來源類型"] == "示範範例").sum())
    county_series_all = tap_view_df["產地縣市"].astype(str)
    valid_county_cnt = int(county_series_all[~county_series_all.isin(["其他 / 未標示", "未提供", ""])].nunique())
    org_series_all = tap_view_df["驗證機構"].astype(str)
    valid_org_cnt = int(org_series_all[~org_series_all.isin(["未標示", "未提供", ""])].nunique())

    if not reps_tab2.empty:
        real_trace_cnt = int(reps_tab2["包裝追溯碼"].fillna("").astype(str).str.strip().ne("").sum())
        real_origin_cnt = int(reps_tab2["產地縣市"].fillna("").astype(str).str.strip().ne("").sum())
    else:
        real_trace_cnt, real_origin_cnt = 0, 0

    tk1, tk2, tk3, tk4 = st.columns(4)
    tk1.metric("總收錄認證筆數", f"{len(tap_view_df):,} 筆", delta=f"官方 {official_cnt} ・範例 {demo_cnt}")
    tk2.metric("涵蓋產地縣市", f"{valid_county_cnt} 縣市", delta="政府認證庫統計")
    tk3.metric("第三方驗證機構", f"{valid_org_cnt} 家", delta="不含未標示項目")
    tk4.metric("門市實報紀錄", f"{len(reps_tab2)} 筆", delta=f"含追溯碼 {real_trace_cnt} ・含產地 {real_origin_cnt}")

    st.markdown("")

    cert_opts = ["全部標章"] + sorted(tap_view_df["政府認證標章"].dropna().astype(str).unique().tolist())
    raw_counties = sorted(tap_view_df["產地縣市"].dropna().astype(str).unique().tolist())
    if "其他 / 未標示" in raw_counties:
        raw_counties = [c for c in raw_counties if c != "其他 / 未標示"] + ["其他 / 未標示"]
    county_opts = ["全部縣市"] + raw_counties
    org_opts = ["全部機構"] + sorted(tap_view_df["驗證機構"].dropna().astype(str).unique().tolist())
    src_opts = ["全部來源"] + sorted(tap_view_df["資料來源類型"].dropna().astype(str).unique().tolist())

    for key, opts in [
        ("tab2_cert", cert_opts),
        ("tab2_county", county_opts),
        ("tab2_org", org_opts),
        ("tab2_src", src_opts),
    ]:
        if key not in st.session_state or st.session_state[key] not in opts:
            st.session_state[key] = opts[0]
    if "tab2_search" not in st.session_state:
        st.session_state.tab2_search = ""

    with st.container(border=True):
        q_col, btn_col = st.columns([4.2, 1])
        search_q = q_col.text_input(
            "篩選認證資料庫",
            key="tab2_search",
            placeholder="🔍 在下方資料庫中篩選蔬菜名稱、產地、農場、驗證機構或追溯碼（例：高麗菜、雲林、有機）",
            label_visibility="collapsed",
        )
        if btn_col.button("🔄 清除篩選", key="tab2_reset_btn", width="stretch"):
            st.session_state.pending_tab2_reset = True
            st.rerun()

        f1, f2, f3, f4 = st.columns(4)
        picked_cert = f1.selectbox("認證標章", cert_opts, key="tab2_cert")
        picked_county = f2.selectbox("產地縣市", county_opts, key="tab2_county")
        picked_org = f3.selectbox("驗證機構", org_opts, key="tab2_org")
        picked_src = f4.selectbox("資料來源", src_opts, key="tab2_src")

    filtered_tap = tap_view_df.copy()
    if picked_cert != "全部標章":
        filtered_tap = filtered_tap[filtered_tap["政府認證標章"].astype(str) == picked_cert]
    if picked_county != "全部縣市":
        filtered_tap = filtered_tap[filtered_tap["產地縣市"].astype(str) == picked_county]
    if picked_org != "全部機構":
        filtered_tap = filtered_tap[filtered_tap["驗證機構"].astype(str) == picked_org]
    if picked_src != "全部來源":
        filtered_tap = filtered_tap[filtered_tap["資料來源類型"].astype(str) == picked_src]

    q_norm = search_q.strip().replace("臺", "台")
    if q_norm:
        search_cols = ["追溯碼", "產品名稱", "生產者/農場", "產地", "產地縣市", "驗證機構", "政府認證標章"]
        existing_cols = [c for c in search_cols if c in filtered_tap.columns]
        combined_text = (
            filtered_tap[existing_cols]
            .fillna("")
            .astype(str)
            .agg(" ".join, axis=1)
            .str.replace("臺", "台", regex=False)
        )
        filtered_tap = filtered_tap[combined_text.str.contains(q_norm, case=False, na=False, regex=False)]

    ch1, ch2 = st.columns(2, gap="large")
    with ch1:
        with st.container(border=True):
            st.markdown("#### 📊 主要產地縣市分布（Top 8）")
            if not filtered_tap.empty:
                c_counts = filtered_tap["產地縣市"].astype(str).value_counts().head(8)
                st.bar_chart(c_counts, color="#15803D")
            else:
                st.info("目前篩選條件無資料可繪圖。")
    with ch2:
        with st.container(border=True):
            ch_head, ch_mode = st.columns([1.3, 1])
            ch_head.markdown("#### 🏛️ 認證與機構分布")
            chart_dim = ch_mode.radio(
                "統計維度",
                ["認證標章", "驗證機構"],
                horizontal=True,
                key="tab2_chart_dim",
                label_visibility="collapsed",
            )
            if not filtered_tap.empty:
                dim_col = "政府認證標章" if chart_dim == "認證標章" else chart_dim
                dim_counts = filtered_tap[dim_col].astype(str).value_counts().head(8)
                st.bar_chart(dim_counts, color="#005BAC")
            else:
                st.info("目前篩選條件無資料可繪圖。")

    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([2.2, 1.4, 0.9, 1])
    total_filtered = len(filtered_tap)
    view_mode = ctrl2.radio(
        "檢視模式",
        ["卡片檢視", "表格檢視"],
        horizontal=True,
        key="tab2_view_mode",
        label_visibility="collapsed",
    )
    page_size = ctrl3.selectbox(
        "每頁筆數",
        [10, 20, 50],
        index=0,
        format_func=lambda n: f"每頁 {n} 筆",
        key="tab2_page_size",
        label_visibility="collapsed",
        disabled=(view_mode == "表格檢視"),
    )
    csv_bytes = filtered_tap.to_csv(index=False).encode("utf-8-sig")
    ctrl4.download_button(
        "⬇️ 匯出 CSV",
        data=csv_bytes,
        file_name="taiwan_cert_records.csv",
        mime="text/csv",
        width="stretch",
        disabled=(total_filtered == 0),
    )

    filter_sig = (q_norm, picked_cert, picked_county, picked_org, picked_src, page_size)
    if st.session_state.get("tab2_filter_sig") != filter_sig:
        st.session_state.tab2_filter_sig = filter_sig
        st.session_state.tab2_page = 1
    total_pages = max(1, math.ceil(total_filtered / page_size))
    current_page = min(max(1, int(st.session_state.get("tab2_page", 1))), total_pages)
    st.session_state.tab2_page = current_page

    start_idx = (current_page - 1) * page_size
    end_idx = min(start_idx + page_size, total_filtered)
    if total_filtered == 0:
        ctrl1.caption("共檢索到 **0 筆** 紀錄")
        st.info("找不到符合條件的認證紀錄，建議放寬篩選條件或點擊「清除篩選」。")
    elif view_mode == "表格檢視":
        ctrl1.caption(f"共檢索到 **{total_filtered:,} 筆** 紀錄（表格顯示全部篩選結果，可點擊欄標題排序）")
        display_cols = [
            c for c in ["資料來源類型", "產品名稱", "政府認證標章", "追溯碼", "產地縣市", "產地", "生產者/農場", "驗證機構", "效期狀態"]
            if c in filtered_tap.columns
        ]
        st.dataframe(filtered_tap[display_cols], width="stretch", hide_index=True)
    else:
        ctrl1.caption(f"共檢索到 **{total_filtered:,} 筆** 紀錄（顯示第 **{start_idx + 1}–{end_idx}** 筆，第 {current_page} / {total_pages} 頁）")
        page_df = filtered_tap.iloc[start_idx:end_idx]

        status_cls_map = {
            "ok": "tap-status",
            "info": "tap-status tap-status-info",
            "warn": "tap-status tap-status-warn",
            "exp": "tap-status tap-status-exp",
            "demo": "tap-status tap-status-demo",
        }
        status_icon_map = {"ok": "✅", "info": "ℹ️", "warn": "⚠️", "exp": "⛔", "demo": "🧪"}

        for _, row in page_df.iterrows():
            src_type = str(row.get("資料來源類型", "示範範例"))
            src_cls = "src-demo" if src_type == "示範範例" else "src-api"
            st_level = str(row.get("效期等級", "info"))
            st_cls = status_cls_map.get(st_level, "tap-status tap-status-info")
            st_icon = status_icon_map.get(st_level, "ℹ️")
            portal = get_portal_for_cert(row["政府認證標章"])
            card_html = (
                f"<div class='tap-card'>"
                f"<div class='tap-card-main'>"
                f"<div class='tap-card-title'>"
                f"🥬 {html.escape(str(row['產品名稱']))} "
                f"{cert_badge_html(row['政府認證標章'])}"
                f"<span class='src-tag {src_cls}'>{html.escape(src_type)}</span>"
                f"</div>"
                f"<div class='tap-card-row'>"
                f"🚜 <b>生產者 / 農場</b>：{html.escape(str(row['生產者/農場']))} ｜ "
                f"📍 <b>產地</b>：{html.escape(str(row['產地']))}"
                f"</div>"
                f"<div class='tap-card-foot'>"
                f"🔢 追溯碼：<code class='tap-code'>{html.escape(str(row['追溯碼']))}</code> ｜ "
                f"🏛️ 驗證機構：{html.escape(str(row['驗證機構']))}"
                f"<a class='tap-official-link' href='{html.escape(portal['url'], quote=True)}' target='_blank' rel='noopener noreferrer'>↗ 前往{html.escape(portal['short'])}</a>"
                f"</div>"
                f"</div>"
                f"<div class='{st_cls}'>{st_icon} {html.escape(str(row['效期狀態']))}</div>"
                f"</div>"
            )
            st.markdown(card_html, unsafe_allow_html=True)

        if total_pages > 1:
            p1, p2, p3 = st.columns([1, 2, 1])
            if p1.button("⬅️ 上一頁", key="tab2_prev", disabled=(current_page <= 1), width="stretch"):
                st.session_state.tab2_page = current_page - 1
                st.rerun()
            p2.markdown(
                f"<div style='text-align:center; padding-top:8px; font-weight:700; color:#475569;'>"
                f"第 {current_page} / {total_pages} 頁</div>",
                unsafe_allow_html=True,
            )
            if p3.button("下一頁 ➡️", key="tab2_next", disabled=(current_page >= total_pages), width="stretch"):
                st.session_state.tab2_page = current_page + 1
                st.rerun()

    st.markdown("")
    with st.expander(f"🛒 門市實報包裝溯源紀錄（共 {len(reps_tab2)} 筆｜含產地 {real_origin_cnt}・含追溯碼 {real_trace_cnt}）", expanded=False):
        if reps_tab2.empty:
            st.info("目前尚無門市實報紀錄，請先到 Tab 1「全台全聯互動地圖」選擇門市並回報。")
        else:
            st.caption("資料來自 Tab 1 的回報表單（永久保存於 retail_reports.csv）。想新增真實包裝追溯碼，直接到 Tab 1 填寫即可。")
            show_rep_cols = [
                c for c in ["門市名稱", "蔬菜名稱", "標示認證", "產地縣市", "包裝追溯碼", "全聯售價(元/包或顆)", "回報備註", "更新時間"]
                if c in reps_tab2.columns
            ]
            st.dataframe(reps_tab2[show_rep_cols], width="stretch", hide_index=True)
# ---------- TAB 3: AI 買菜與食安顧問 ----------
with tab3:
    st.markdown("### 🤖 AI 買菜與食安小顧問")
    reps = st.session_state.retail_reports
    if not reps.empty:
        pick_idx = st.selectbox(
            "選擇一筆門市實報紀錄進行智慧價格與食安分析：",
            options=reps.index.tolist(),
            format_func=lambda i: f"🛒 {reps.loc[i, '門市名稱']} — {reps.loc[i, '蔬菜名稱']}（NT$ {reps.loc[i, '全聯售價(元/包或顆)']}）"
        )
        r = reps.loc[pick_idx]
        px_kg = round(r["全聯售價(元/包或顆)"] / max(float(r["約略重量(公斤)"]), 0.05), 1)
        m_ws = wholesale_df[wholesale_df["作物名稱"].str.contains(str(r["對應批發關鍵字"]), na=False)]
        ws_avg = round(float(m_ws["平均價"].mean()), 1) if not m_ws.empty else 30.0
        ratio = round(px_kg / max(ws_avg, 1), 1)

        k1, k2, k3 = st.columns(3)
        k1.metric("全聯換算單價", f"NT$ {px_kg} / kg", delta=f"架上實價 NT$ {r['全聯售價(元/包或顆)']}")
        k2.metric("今日批發均價", f"NT$ {ws_avg} / kg", delta="農業部交易行情")
        k3.metric("零售／批發價差倍數", f"{ratio} x", delta=str(r["標示認證"]))
        st.markdown("")

        if st.button("✨ 產生 AI 買菜與食安分析報告", type="primary"):
            prompt = (
                f"你是台灣生鮮買菜與食安顧問，用繁體中文 150 字內分點回答：\n"
                f"門市：{r['門市名稱']}，商品：{r['蔬菜名稱']}，售價 {r['全聯售價(元/包或顆)']} 元（換算 {px_kg} 元/公斤），"
                f"今日批發均價 {ws_avg} 元/公斤，認證：{r['標示認證']}（{r['回報備註']}）。"
                f"請給：1. 價格合理性評語 2. 認證解讀 3. 一道 10 分鐘快手料理。"
            )
            if gemini_key:
                try:
                    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
                    res = requests.post(api_url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
                    res.raise_for_status()
                    ai_text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    safe_ai_text = html.escape(ai_text).replace(chr(10), "<br>")
                    st.markdown(f"<div class='ai-box'><b>✨ Gemini AI 即時分析報告</b><br><br>{safe_ai_text}</div>", unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Gemini API 呼叫失敗：{e}")
            else:
                comment = "CP 值極高，接近產地價或有門市優惠，建議優先入手！" if ratio <= 2.5 else "屬於超市冷鏈小包裝的合理零售區間，若想省預算可鎖定傍晚惜食貼紙。"
                st.markdown(f"""
                <div class="ai-box">
                    <b>🤖 系統智慧分析報告</b>（於左側欄填入 Gemini Key 可升級生成式 AI）<br><br>
                    <b>1. 價格合理性評語</b>：{html.escape(str(r['蔬菜名稱']))}在全聯換算約 <b>NT$ {px_kg}/公斤</b>，約為批發均價的 <b>{ratio} 倍</b>。{comment}<br>
                    <b>2. 政府認證解讀</b>：標示 {cert_badge_html(r['標示認證'])}（{html.escape(str(r['回報備註']))}），代表生產端通過第三方驗證查核，農藥殘留風險較低。<br>
                    <b>3. 10 分鐘快手料理</b>：大火爆香蒜片後放入「{html.escape(str(r['蔬菜名稱']))}」快炒 90 秒加少許鹽起鍋，最能鎖住清脆口感。
                </div>
                """, unsafe_allow_html=True)

# ---------- TAB 4: 天氣與漲價預測雷達 ----------
with tab4:
    st.markdown("### ⛈️ 產地天氣預報 × 近幾年相似風雨漲價預測")
    with st.container(border=True):
        tc1, tc2 = st.columns([1.4, 1])
        area_name = tc1.selectbox("📍 選擇要監測的台灣農產主產地：", list(PRODUCTION_AREAS.keys()))
        sim_mode = tc2.toggle("🧪 開啟颱風／豪雨情境模擬模式（簡報 Demo 專用）", value=False)
    area_info = PRODUCTION_AREAS[area_name]

    forecast_df, fc_src = fetch_area_forecast(area_info["lat"], area_info["lon"])
    hist_events_df, hist_src = fetch_historical_weather_events(area_info["lat"], area_info["lon"])
    real_peak_3d = round(float(forecast_df["日雨量(mm)"].rolling(3, min_periods=1).sum().max()), 1)
    real_max_wind = round(float(forecast_df["最大陣風(km/h)"].max()), 1)

    if sim_mode:
        sc1, sc2 = st.columns(2)
        target_rain = sc1.slider("模擬產地 3 日累積雨量 (mm)", 0.0, 300.0, 185.0, 5.0)
        target_wind = sc2.slider("模擬產地最大陣風風速 (km/h)", 10.0, 120.0, 78.0, 2.0)
    else:
        target_rain, target_wind = real_peak_3d, real_max_wind

    st.caption(f"氣象資料來源：{fc_src} ｜ {hist_src}")
    top3_events, pred_df = predict_surge_by_similarity(target_rain, target_wind, hist_events_df)
    max_surge = pred_df["預估批發漲幅(%)"].max()
    status = "🔴 高度漲價風險" if max_surge >= 25 else ("🟡 中度留意" if max_surge >= 12 else "🟢 菜價平穩")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("評估 3 日累積雨量", f"{target_rain} mm", delta="模擬情境" if sim_mode else "即時預報")
    m2.metric("評估最大陣風", f"{target_wind} km/h")
    m3.metric("整體菜價預警", status)
    m4.metric("最相似歷史事件", f"{top3_events.iloc[0]['風雨相似度(%)']}%", delta=top3_events.iloc[0]["事件名稱"])
    st.markdown("")

    c1, c2 = st.columns([1, 1.2], gap="large")
    with c1:
        with st.container(border=True):
            st.markdown("#### 🌧️ 產地未來 7 天氣象預報")
            st.bar_chart(forecast_df.set_index("日期")[["日雨量(mm)", "最大陣風(km/h)"]], color=["#0284C7", "#10B981"])
    with c2:
        with st.container(border=True):
            st.markdown("#### 📈 各類蔬果預估批發漲幅 (%)")
            st.bar_chart(pred_df.set_index("作物類別")[["預估批發漲幅(%)"]], color="#15803D")

    with st.container(border=True):
        st.markdown("#### 🥬 漲價風險與遞延效應預測明細")
        st.dataframe(pred_df, width="stretch", hide_index=True)

    with st.container(border=True):
        st.markdown("#### 🔎 比對依據：近幾年風雨最相似的 Top 3 歷史事件")
        st.dataframe(
            top3_events[["事件名稱", "start", "end", "歷史3日雨量(mm)", "歷史最大陣風(km/h)", "風雨相似度(%)", "leafy_surge", "fruit_surge"]].rename(
                columns={"start": "起始日", "end": "結束日", "leafy_surge": "歷史葉菜漲幅(%)", "fruit_surge": "歷史水果漲幅(%)"}
            ),
            width="stretch",
            hide_index=True
        )
