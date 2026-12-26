import math
import os
from datetime import datetime, timedelta
import streamlit as st
import requests
import pandas as pd
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

# ==========================================
# 頁面基本設定與本地快取檔案路徑
# ==========================================
st.set_page_config(
    page_title="全台全聯生鮮地圖・溯源與菜價雷達",
    page_icon="🥬",
    layout="wide"
)

STORES_CACHE_FILE = "pxmart_stores_cache.csv"
REPORTS_CSV_FILE = "retail_reports.csv"

# 台灣各縣市中心座標與對應批發市場關鍵字（用來幫每間全聯自動歸屬縣市與批發市場）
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
    """計算兩組經緯度間的直線距離（公里）"""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def infer_county_and_market(text, lat, lon):
    """優先從門市名稱/地址判斷縣市，若缺漏則依經緯度推算最近縣市與批發市場"""
    normalized = (text or "").replace("臺", "台")
    for county, market, _, _ in TW_COUNTIES:
        if county[:2] in normalized:
            return county, market
    nearest = min(TW_COUNTIES, key=lambda c: haversine_km(lat, lon, c[2], c[3]))
    return nearest[0], nearest[1]


# ==========================================
# 1. 資料層：全台全聯門市（Overpass API ＋ 本地快取）
# ==========================================
@st.cache_data(ttl=86400)
def fetch_all_pxmart_stores(force_refresh=False):
    """從 OpenStreetMap Overpass API 抓取全台灣全聯門市，並快取成 CSV"""
    if not force_refresh and os.path.exists(STORES_CACHE_FILE):
        try:
            df = pd.read_csv(STORES_CACHE_FILE)
            if len(df) >= 30:
                return df, f"本地快取（共 {len(df)} 間全台全聯門市）"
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
    rows = []
    for ep in endpoints:
        try:
            res = requests.post(ep, data={"data": overpass_query}, timeout=28)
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

                # 簡單去重（避免同一間店的 node 與 way 重複出現）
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
                    address = f"{county}（OpenStreetMap 標記點）"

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
                return df, f"OpenStreetMap Overpass API（即時抓回 {len(df)} 間）"
        except Exception:
            continue

    # 若當下無法連上 Overpass，提供北中南東 12 間代表門市備援
    fallback = pd.DataFrame([
        {"門市ID": "PX-01", "門市名稱": "全聯福利中心 淡水學府店", "縣市": "新北市", "地址": "新北市淡水區學府路136號", "對應批發市場": "台北", "lat": 25.1712, "lon": 121.4481},
        {"門市ID": "PX-02", "門市名稱": "全聯福利中心 淡水中正東店", "縣市": "新北市", "地址": "新北市淡水區中正東路", "對應批發市場": "台北", "lat": 25.1665, "lon": 121.4518},
        {"門市ID": "PX-03", "門市名稱": "全聯福利中心 中壢內壢店", "縣市": "桃園市", "地址": "桃園市中壢區中華路一段", "對應批發市場": "桃園", "lat": 24.9728, "lon": 121.2586},
        {"門市ID": "PX-04", "門市名稱": "全聯福利中心 中壢興仁店", "縣市": "桃園市", "地址": "桃園市中壢區興仁路二段", "對應批發市場": "桃園", "lat": 24.9675, "lon": 121.2612},
        {"門市ID": "PX-05", "門市名稱": "全聯福利中心 台北信義松隆店", "縣市": "台北市", "地址": "台北市信義區松隆路", "對應批發市場": "台北", "lat": 25.0445, "lon": 121.5694},
        {"門市ID": "PX-06", "門市名稱": "全聯福利中心 新竹光復店", "縣市": "新竹市", "地址": "新竹市東區光復路二段", "對應批發市場": "新竹", "lat": 24.7962, "lon": 120.9968},
        {"門市ID": "PX-07", "門市名稱": "全聯福利中心 台中公益店", "縣市": "台中市", "地址": "台中市西區公益路", "對應批發市場": "台中", "lat": 24.1508, "lon": 120.6517},
        {"門市ID": "PX-08", "門市名稱": "全聯福利中心 彰化員林中山店", "縣市": "彰化縣", "地址": "彰化縣員林市中山路", "對應批發市場": "溪湖", "lat": 23.9588, "lon": 120.5736},
        {"門市ID": "PX-09", "門市名稱": "全聯福利中心 雲林斗六民生店", "縣市": "雲林縣", "地址": "雲林縣斗六市民生南路", "對應批發市場": "西螺", "lat": 23.7024, "lon": 120.5382},
        {"門市ID": "PX-10", "門市名稱": "全聯福利中心 台南安平店", "縣市": "台南市", "地址": "台南市安平區永華路二段", "對應批發市場": "台南", "lat": 22.9905, "lon": 120.1753},
        {"門市ID": "PX-11", "門市名稱": "全聯福利中心 高雄左營博愛店", "縣市": "高雄市", "地址": "高雄市左營區博愛二路", "對應批發市場": "高雄", "lat": 22.6685, "lon": 120.3046},
        {"門市ID": "PX-12", "門市名稱": "全聯福利中心 花蓮中正店", "縣市": "花蓮縣", "地址": "花蓮縣花蓮市中正路", "對應批發市場": "花蓮", "lat": 23.9772, "lon": 121.6061},
    ])
    return fallback, "備援示範門市（Overpass 連線逾時，可點擊側邊欄重抓）"


def geocode_taiwan_address(query):
    """呼叫 OpenStreetMap Nominatim API，將台灣地址/地標/區域名稱轉成經緯度"""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": f"{query}, 台灣",
        "format": "json",
        "limit": 1,
        "accept-language": "zh-TW"
    }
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
    """呼叫農業部「農產品交易行情」Open API"""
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
        {"交易日期": "115.12.25", "作物名稱": "甘藍-初秋", "市場名稱": "台北一", "平均價": 26.5, "交易量": 124500},
        {"交易日期": "115.12.25", "作物名稱": "甘藍-改良種", "市場名稱": "桃園市", "平均價": 24.8, "交易量": 45200},
        {"交易日期": "115.12.25", "作物名稱": "蕹菜-小葉", "市場名稱": "台北一", "平均價": 38.0, "交易量": 18600},
        {"交易日期": "115.12.25", "作物名稱": "蕹菜-小葉", "市場名稱": "台中市", "平均價": 35.2, "交易量": 15200},
        {"交易日期": "115.12.25", "作物名稱": "小白菜-土白菜", "市場名稱": "桃園市", "平均價": 31.0, "交易量": 21300},
        {"交易日期": "115.12.25", "作物名稱": "青江白菜-小梗", "市場名稱": "高雄市", "平均價": 29.4, "交易量": 19800},
        {"交易日期": "115.12.25", "作物名稱": "花椰菜-青梗", "市場名稱": "台北一", "平均價": 48.5, "交易量": 22100},
    ])
    return fallback, "系統備援示範資料（API 連線逾時或市場休市）"


@st.cache_data(ttl=3600)
def fetch_tap_certifications():
    """呼叫農業部「產銷履歷 (TAP)」Open API"""
    url = "https://data.moa.gov.tw/Service/OpenData/Resume/ResumeData_Plus.aspx"
    records = []
    try:
        res = requests.get(url, params={"$top": 60}, timeout=8)
        res.raise_for_status()
        data = res.json()
        if isinstance(data, list) and len(data) > 0:
            for item in data:
                records.append({
                    "追溯碼": item.get("Tracecode") or item.get("追溯號碼") or "TAP-API",
                    "產品名稱": item.get("ProductName") or item.get("產品名稱") or "未標示",
                    "生產者/農場": item.get("Producer") or item.get("經營業者") or "產銷履歷合作農場",
                    "產地": item.get("Place") or item.get("產地") or "台灣",
                    "驗證機構": item.get("CertificationName") or item.get("驗證機構") or "農業部認可驗證機構",
                    "政府認證標章": "產銷履歷 (TAP)",
                    "效期狀態": "✅ 有效驗證中"
                })
    except Exception:
        pass

    sample_certs = [
        {"追溯碼": "115098210442", "產品名稱": "履歷高麗菜 (甘藍)", "生產者/農場": "雲林西螺漢光果菜生產合作社", "產地": "雲林縣西螺鎮", "驗證機構": "財團法人農糧認證中心", "政府認證標章": "產銷履歷 (TAP)", "效期狀態": "✅ 有效驗證中"},
        {"追溯碼": "115077319820", "產品名稱": "有機青江菜 (250g/包)", "生產者/農場": "桃園八德有機蔬菜產銷班", "產地": "桃園市八德區", "驗證機構": "慈心有機驗證股份有限公司", "政府認證標章": "台灣有機農產品", "效期狀態": "✅ 有效驗證中"},
        {"追溯碼": "115066102938", "產品名稱": "履歷空心菜 (蕹菜)", "生產者/農場": "嘉義新港精緻農業合作社", "產地": "嘉義縣新港鄉", "驗證機構": "環球國際驗證股份有限公司", "政府認證標章": "產銷履歷 (TAP)", "效期狀態": "✅ 有效驗證中"},
        {"追溯碼": "115055829104", "產品名稱": "履歷小白菜 (250g/包)", "生產者/農場": "雲林二崙青農蔬菜產銷班", "產地": "雲林縣二崙鄉", "驗證機構": "采園生態驗證有限公司", "政府認證標章": "產銷履歷 (TAP)", "效期狀態": "✅ 有效驗證中"},
        {"追溯碼": "CAS-041209", "產品名稱": "嚴選截切花椰菜", "生產者/農場": "彰化溪湖農產加工中心", "產地": "彰化縣溪湖鎮", "驗證機構": "台灣優良農產品發展協會", "政府認證標章": "CAS 台灣優良農產品", "效期狀態": "✅ 有效驗證中"},
    ]
    df = pd.DataFrame(sample_certs + records)
    source_label = "農業部產銷履歷 API + 示範認證庫" if records else "示範認證資料庫"
    return df, source_label


def build_store_veggie_board(store_row, wholesale_df, tap_df, reports_df):
    """
    點擊任一間全聯門市後，動態組裝該門市的：
    1. 蔬菜品項與當下菜價（優先顯示實地回報價；無回報時依當地批發價換算參考價）
    2. 菜的來源地（產地與農場）
    3. 政府認證標章與追溯碼
    """
    market_kw = store_row["對應批發市場"]
    store_name = store_row["門市名稱"]
    local_ws = wholesale_df[wholesale_df["市場名稱"].str.contains(market_kw, na=False)]
    if local_ws.empty:
        local_ws = wholesale_df

    # 常用全聯生鮮蔬菜標準對照（品項、批發關鍵字、常見包裝公斤數、預設產地與認證）
    staples = [
        ("履歷高麗菜 (顆)", "甘藍", 1.20, "雲林縣西螺鎮", "漢光果菜生產合作社", "產銷履歷 (TAP)", "115098210442"),
        ("有機青江菜 (250g)", "青江", 0.25, "桃園市八德區", "八德有機蔬菜產銷班", "台灣有機農產品", "115077319820"),
        ("履歷空心菜 (250g)", "蕹菜", 0.25, "嘉義縣新港鄉", "新港精緻農業合作社", "產銷履歷 (TAP)", "115066102938"),
        ("履歷小白菜 (250g)", "小白菜", 0.25, "雲林縣二崙鄉", "二崙青農產銷班", "產銷履歷 (TAP)", "115055829104"),
        ("嚴選花椰菜 (顆)", "花椰菜", 0.45, "彰化縣溪湖鎮", "溪湖農產加工中心", "CAS 台灣優良農產品", "CAS-041209"),
    ]

    store_reports = reports_df[reports_df["門市名稱"] == store_name]
    rows = []

    for veg_name, kw, weight_kg, def_origin, def_farm, def_cert, def_code in staples:
        matched_ws = local_ws[local_ws["作物名稱"].str.contains(kw, na=False)]
        if matched_ws.empty:
            matched_ws = wholesale_df[wholesale_df["作物名稱"].str.contains(kw, na=False)]
        ws_price = round(float(matched_ws["平均價"].mean()), 1) if not matched_ws.empty else 32.0

        # 若產銷履歷 API 有對應品項，帶入真實 API 產地與生產者
        matched_tap = tap_df[tap_df["產品名稱"].str.contains(kw, na=False)]
        if not matched_tap.empty:
            t_row = matched_tap.iloc[0]
            origin = t_row["產地"]
            farm = t_row["生產者/農場"]
            cert = t_row["政府認證標章"]
            trace_code = t_row["追溯碼"]
        else:
            origin, farm, cert, trace_code = def_origin, def_farm, def_cert, def_code

        # 檢查這間門市有沒有真實民眾回報價
        rep = store_reports[store_reports["對應批發關鍵字"].str.contains(kw, na=False)]
        if not rep.empty:
            r0 = rep.iloc[0]
            retail_price = int(r0["全聯售價(元/包或顆)"])
            price_tag = f"${retail_price} 元（✅ 門市實報｜{r0['回報備註']}）"
            cert = r0["標示認證"]
        else:
            # 依當地批發價加上冷鏈包裝係數估算超市參考價（明確標示為推估）
            est_price = max(25, int(round(ws_price * weight_kg * 2.4)))
            price_tag = f"約 ${est_price} 元（依{market_kw}批發 ${ws_price}/kg 推估）"

        rows.append({
            "架上生鮮品項": veg_name,
            "全聯菜價": price_tag,
            "鄰近批發均價(元/kg)": ws_price,
            "菜的來源地": f"{origin}（{farm}）",
            "政府認證": f"{cert}｜{trace_code}",
        })

    return pd.DataFrame(rows)


# ==========================================
# 3. 讀取／儲存永久回報紀錄（CSV）
# ==========================================
def load_retail_reports():
    if os.path.exists(REPORTS_CSV_FILE):
        try:
            return pd.read_csv(REPORTS_CSV_FILE)
        except Exception:
            pass
    default_df = pd.DataFrame([
        {"門市名稱": "全聯福利中心 淡水學府店", "蔬菜名稱": "甘藍 (高麗菜)", "對應批發關鍵字": "甘藍", "全聯售價(元/包或顆)": 69, "約略重量(公斤)": 1.2, "標示認證": "產銷履歷 (TAP)", "回報備註": "架上常態價", "更新時間": "2026-12-25 10:30"},
        {"門市名稱": "全聯福利中心 中壢內壢店", "蔬菜名稱": "有機青江菜", "對應批發關鍵字": "青江", "全聯售價(元/包或顆)": 39, "約略重量(公斤)": 0.25, "標示認證": "台灣有機農產品", "回報備註": "250g 小包裝", "更新時間": "2026-12-25 11:15"},
        {"門市名稱": "全聯福利中心 台北信義松隆店", "蔬菜名稱": "履歷空心菜", "對應批發關鍵字": "蕹菜", "全聯售價(元/包或顆)": 25, "約略重量(公斤)": 0.25, "標示認證": "產銷履歷 (TAP)", "回報備註": "🏷️ 惜食 6 折貼紙", "更新時間": "2026-12-25 14:20"},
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
        res = requests.get(url, params=params, timeout=8)
        res.raise_for_status()
        d = res.json()["daily"]
        return pd.DataFrame({
            "日期": d["time"],
            "日雨量(mm)": [round(float(x or 0), 1) for x in d["precipitation_sum"]],
            "最大陣風(km/h)": [round(float(x or 0), 1) for x in d["wind_gusts_10m_max"]],
        }), "Open-Meteo 即時預報 API"
    except Exception:
        dates = [(datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        return pd.DataFrame({"日期": dates, "日雨量(mm)": [2.0, 5.5, 12.0, 3.0, 0.0, 1.5, 4.0], "最大陣風(km/h)": [24.0, 28.5, 32.0, 26.0, 20.5, 22.0, 25.0]}), "備援預報資料"


@st.cache_data(ttl=86400)
def fetch_historical_weather_events(lat, lon):
    url = "https://archive-api.open-meteo.com/v1/archive"
    end_limit = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
    params = {"latitude": lat, "longitude": lon, "start_date": "2024-01-01", "end_date": end_limit, "daily": "precipitation_sum,wind_gusts_10m_max", "timezone": "Asia/Taipei"}
    archive_df = None
    src_label = "內建歷史氣象基準"
    try:
        res = requests.get(url, params=params, timeout=12)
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
    st.session_state.map_center = [23.75, 120.95]  # 台灣中心
if "map_zoom" not in st.session_state:
    st.session_state.map_zoom = 8
if "search_pin" not in st.session_state:
    st.session_state.search_pin = None
if "selected_store_id" not in st.session_state:
    st.session_state.selected_store_id = None

stores_df, stores_src = fetch_all_pxmart_stores()
wholesale_df, wholesale_src = fetch_wholesale_prices()
tap_df, tap_src = fetch_tap_certifications()

# ==========================================
# 6. 側邊欄與主標題
# ==========================================
st.title("🗺️ 全台全聯生鮮地圖・溯源與菜價雷達")
st.caption("OpenStreetMap 全台全聯定位 × 農業部批發行情與產銷履歷 API × Open-Meteo 天氣漲價預測")

with st.sidebar:
    st.header("⚙️ 系統狀態")
    st.info(
        f"**全台門市**：{stores_src}\n\n"
        f"**批發行情**：{wholesale_src}\n\n"
        f"**認證資料**：{tap_src}"
    )
    if st.button("🔄 重新抓取全台全聯最新座標"):
        fetch_all_pxmart_stores.clear()
        if os.path.exists(STORES_CACHE_FILE):
            os.remove(STORES_CACHE_FILE)
        st.rerun()

    gemini_key = st.text_input("Gemini API Key（選填）", type="password")
    st.markdown("---")
    st.markdown("**操作提示**：在「全台地圖」搜尋任意地址或縣市，**點擊地圖上的藍色圖釘**，右側就會立刻顯示該門市的菜源、菜價與政府認證！")

# ==========================================
# 7. 四大核心分頁
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ 1. 全台全聯互動地圖（查菜源/菜價/認證）",
    "🛡️ 2. 菜源與政府認證總查詢",
    "🤖 3. AI 買菜與食安顧問",
    "⛈️ 4. 天氣與漲價預測雷達"
])

# ---------- TAB 1: Google Maps 風格全台全聯地圖 ----------
with tab1:
    # 頂部搜尋列（像 Google Maps 一樣可搜地址、地標或縣市）
    s1, s2, s3, s4 = st.columns([2.2, 1.2, 0.7, 0.8])
    addr_query = s1.text_input(
        "🔍 搜尋地址、地標、區域或門市名稱（例：淡江大學、中壢火車站、台中公益路）",
        placeholder="輸入地址或區域後按「定位搜尋」...",
        label_visibility="collapsed"
    )
    county_options = ["全台灣（全部顯示）"] + sorted(stores_df["縣市"].unique().tolist())
    selected_county = s2.selectbox("縣市篩選", county_options, label_visibility="collapsed")
    do_search = s3.button("🔍 定位搜尋", use_container_width=True, type="primary")
    do_reset = s4.button("🇹🇼 回到全台", use_container_width=True)

    # 處理「回到全台」按鈕
    if do_reset:
        st.session_state.map_center = [23.75, 120.95]
        st.session_state.map_zoom = 8
        st.session_state.search_pin = None
        st.rerun()

    # 處理「定位搜尋」
    if do_search and addr_query.strip():
        q = addr_query.strip()
        # 先試著找有沒有完全對應的門市名稱或地址
        direct_hit = stores_df[
            stores_df["門市名稱"].str.contains(q, case=False, na=False) |
            stores_df["地址"].str.contains(q, case=False, na=False)
        ]
        lat, lon, display_name = geocode_taiwan_address(q)
        if lat is not None:
            st.session_state.map_center = [lat, lon]
            st.session_state.map_zoom = 14
            st.session_state.search_pin = {"lat": lat, "lon": lon, "label": display_name}
            st.success(f"📍 已定位至：{display_name}（以下已列出周邊最近的全聯門市）")
        elif not direct_hit.empty:
            first = direct_hit.iloc[0]
            st.session_state.map_center = [first["lat"], first["lon"]]
            st.session_state.map_zoom = 15
            st.session_state.search_pin = None
            st.session_state.selected_store_id = first["門市ID"]
            st.success(f"📍 已為您定位至：{first['門市名稱']}")
        else:
            st.warning(f"找不到「{q}」的座標，建議加上縣市名稱再試（例如：新北市淡水區學府路）。")

    # 篩選要畫在地圖上的門市清單
    map_stores = stores_df.copy()
    if selected_county != "全台灣（全部顯示）":
        map_stores = map_stores[map_stores["縣市"] == selected_county]
        if not do_search and st.session_state.search_pin is None and not map_stores.empty:
            st.session_state.map_center = [map_stores["lat"].mean(), map_stores["lon"].mean()]
            st.session_state.map_zoom = 11

    # 若有搜尋座標，計算每間全聯的距離並排序
    nearby_list = None
    if st.session_state.search_pin:
        p_lat = st.session_state.search_pin["lat"]
        p_lon = st.session_state.search_pin["lon"]
        stores_with_dist = stores_df.copy()
        stores_with_dist["距離(公里)"] = stores_with_dist.apply(
            lambda r: round(haversine_km(p_lat, p_lon, r["lat"], r["lon"]), 2), axis=1
        )
        nearby_list = stores_with_dist.sort_values("距離(公里)").head(8)

    # 主畫面：左邊互動地圖，右邊「點擊門市詳細資訊（菜源／菜價／認證）」
    col_map, col_detail = st.columns([1.35, 1.15])

    with col_map:
        st.caption(f"目前地圖顯示 **{len(map_stores)} 間**全聯門市（點擊數字圓圈可放大，點擊藍色圖釘可查看菜源、菜價與認證）")

        m = folium.Map(
            location=st.session_state.map_center,
            zoom_start=st.session_state.map_zoom,
            tiles="OpenStreetMap"
        )

        # 畫出使用者的紅色搜尋定位針
        if st.session_state.search_pin:
            folium.Marker(
                location=[st.session_state.search_pin["lat"], st.session_state.search_pin["lon"]],
                tooltip=f"搜尋位置：{st.session_state.search_pin['label']}",
                icon=folium.Icon(color="red", icon="search", prefix="fa")
            ).add_to(m)

        # 用 MarkerCluster 承載全台上千間全聯，滑順不卡頓
        cluster = MarkerCluster(name="全台全聯門市").add_to(m)
        for _, row in map_stores.iterrows():
            popup_html = (
                f"<div style='font-family:sans-serif; width:230px;'>"
                f"<b>🛒 {row['門市名稱']}</b><br>"
                f"<small>{row['地址']}</small><hr style='margin:6px 0;'>"
                f"📍 對應批發市場：<b>{row['對應批發市場']}</b><br>"
                f"🥬 支援認證：TAP 產銷履歷 / 有機 / CAS<br>"
                f"<span style='color:#0b6e4f;'><b>👉 請看右側面板查看完整菜價與菜源！</b></span>"
                f"</div>"
            )
            folium.Marker(
                location=[row["lat"], row["lon"]],
                tooltip=f"{row['門市名稱']} ({row['門市ID']})",
                popup=folium.Popup(popup_html, max_width=260),
                icon=folium.Icon(color="blue", icon="shopping-cart", prefix="fa")
            ).add_to(cluster)

        map_output = st_folium(
            m,
            width="100%",
            height=540,
            key="tw_pxmart_map",
            returned_objects=["last_object_clicked", "last_object_clicked_tooltip"]
        )

        # 捕捉使用者在地圖上點擊了哪一間全聯
        clicked_tip = map_output.get("last_object_clicked_tooltip") if map_output else None
        clicked_pos = map_output.get("last_object_clicked") if map_output else None

        if clicked_tip and "(PX-" in clicked_tip:
            extracted_id = clicked_tip.split("(")[-1].replace(")", "").strip()
            if extracted_id in stores_df["門市ID"].values:
                st.session_state.selected_store_id = extracted_id
        elif clicked_pos and clicked_pos.get("lat"):
            c_lat, c_lng = clicked_pos["lat"], clicked_pos["lng"]
            dists = stores_df.apply(lambda r: haversine_km(c_lat, c_lng, r["lat"], r["lon"]), axis=1)
            if dists.min() < 0.3:
                st.session_state.selected_store_id = stores_df.loc[dists.idxmin(), "門市ID"]

        # 若有搜尋地址，於地圖下方顯示最近門市快速清單
        if nearby_list is not None:
            st.markdown("##### 📍 距離搜尋位置最近的全聯門市（點選下方即可直接查看）")
            pick_near = st.selectbox(
                "快速切換最近門市",
                options=nearby_list["門市ID"].tolist(),
                format_func=lambda sid: (
                    f"{nearby_list[nearby_list['門市ID']==sid].iloc[0]['門市名稱']} "
                    f"（約 {nearby_list[nearby_list['門市ID']==sid].iloc[0]['距離(公里)']} km｜"
                    f"{nearby_list[nearby_list['門市ID']==sid].iloc[0]['地址']}）"
                )
            )
            if st.button("查看這間最近門市的菜源與菜價"):
                st.session_state.selected_store_id = pick_near
                target_r = stores_df[stores_df["門市ID"] == pick_near].iloc[0]
                st.session_state.map_center = [target_r["lat"], target_r["lon"]]
                st.session_state.map_zoom = 16
                st.rerun()

    # 右側資訊卡：顯示所點擊全聯門市的「菜的來源地、菜價、政府認證」
    with col_detail:
        if st.session_state.selected_store_id is None:
            # 預設選中第一間門市，讓畫面一進來就很豐富
            st.session_state.selected_store_id = map_stores.iloc[0]["門市ID"]

        matched_store = stores_df[stores_df["門市ID"] == st.session_state.selected_store_id]
        store_row = matched_store.iloc[0] if not matched_store.empty else stores_df.iloc[0]

        with st.container(border=True):
            st.markdown(f"### 🛒 {store_row['門市名稱']}")
            st.markdown(
                f"📍 **地址**：{store_row['地址']} \n"
                f"🏛️ **縣市／對應批發市場**：`{store_row['縣市']}` ⇄ `{store_row['對應批發市場']}批發市場`"
            )

            board_df = build_store_veggie_board(store_row, wholesale_df, tap_df, st.session_state.retail_reports)
            st.markdown("#### 🥬 生鮮菜價・來源地與政府認證清單")
            st.dataframe(board_df, use_container_width=True, hide_index=True)

            # 展開表單：讓使用者幫這間門市回報真實架上價並寫入 CSV
            with st.expander(f"➕ 回報「{store_row['門市名稱']}」今日實際菜價或 6 折貼紙"):
                with st.form("store_report_form"):
                    rc1, rc2 = st.columns(2)
                    r_veg = rc1.selectbox("選擇蔬菜", ["甘藍 (高麗菜)", "青江菜", "空心菜 (蕹菜)", "小白菜", "花椰菜"])
                    kw_map = {"甘藍 (高麗菜)": "甘藍", "青江菜": "青江", "空心菜 (蕹菜)": "蕹菜", "小白菜": "小白菜", "花椰菜": "花椰菜"}
                    r_price = rc2.number_input("全聯實際售價 (元)", min_value=1, value=35)

                    rc3, rc4 = st.columns(2)
                    r_weight = rc3.number_input("約略重量 (公斤)", min_value=0.05, value=0.25, step=0.05)
                    r_cert = rc4.selectbox("包裝政府認證", ["產銷履歷 (TAP)", "台灣有機農產品", "CAS 台灣優良農產品", "一般生鮮"])
                    r_note = st.text_input("備註", value="門市實拍回報（含惜食貼紙可註明）")

                    if st.form_submit_button("💾 送出並永久存檔 (CSV)"):
                        new_row = pd.DataFrame([{
                            "門市名稱": store_row["門市名稱"],
                            "蔬菜名稱": r_veg,
                            "對應批發關鍵字": kw_map[r_veg],
                            "全聯售價(元/包或顆)": r_price,
                            "約略重量(公斤)": r_weight,
                            "標示認證": r_cert,
                            "回報備註": r_note,
                            "更新時間": datetime.now().strftime("%Y-%m-%d %H:%M")
                        }])
                        st.session_state.retail_reports = pd.concat([new_row, st.session_state.retail_reports], ignore_index=True)
                        st.session_state.retail_reports.to_csv(REPORTS_CSV_FILE, index=False, encoding="utf-8-sig")
                        st.success("已儲存至 retail_reports.csv 並更新上方門市菜價！")
                        st.rerun()

# ---------- TAB 2: 菜源與政府認證總查詢 ----------
with tab2:
    st.subheader("🛡️ 台灣農產品菜源與政府認證總查詢")
    search_q = st.text_input("輸入蔬菜名稱、產地、農場或包裝上的「產銷履歷追溯碼」：", placeholder="例如：高麗菜、雲林、有機、115098210442")
    filtered_tap = tap_df
    if search_q:
        mask = tap_df.apply(lambda row: row.astype(str).str.contains(search_q, case=False).any(), axis=1)
        filtered_tap = tap_df[mask]

    st.caption(f"共找到 {len(filtered_tap)} 筆政府認證與溯源紀錄")
    for _, row in filtered_tap.head(8).iterrows():
        with st.container(border=True):
            c_left, c_right = st.columns([3, 1])
            with c_left:
                st.markdown(f"### 🥬 {row['產品名稱']} `{row['政府認證標章']}`")
                st.markdown(f"**生產者 / 農場**：{row['生產者/農場']} ｜ **產地**：{row['產地']}")
                st.caption(f"追溯碼：{row['追溯碼']} ｜ 驗證機構：{row['驗證機構']}")
            with c_right:
                st.markdown(f"\n\n**{row['效期狀態']}**")

# ---------- TAB 3: AI 買菜與食安顧問 ----------
with tab3:
    st.subheader("🤖 AI 買菜與食安小顧問")
    reps = st.session_state.retail_reports
    if not reps.empty:
        pick_idx = st.selectbox(
            "選擇一筆門市實報紀錄進行 AI 分析：",
            options=reps.index.tolist(),
            format_func=lambda i: f"{reps.loc[i, '門市名稱']} — {reps.loc[i, '蔬菜名稱']} (${reps.loc[i, '全聯售價(元/包或顆)']}元)"
        )
        r = reps.loc[pick_idx]
        px_kg = round(r["全聯售價(元/包或顆)"] / max(float(r["約略重量(公斤)"]), 0.05), 1)
        m_ws = wholesale_df[wholesale_df["作物名稱"].str.contains(str(r["對應批發關鍵字"]), na=False)]
        ws_avg = round(float(m_ws["平均價"].mean()), 1) if not m_ws.empty else 30.0
        ratio = round(px_kg / max(ws_avg, 1), 1)

        if st.button("✨ 產生 AI 買菜與食安分析"):
            prompt = (
                f"你是台灣生鮮買菜與食安顧問，用繁體中文 150 字內回答：\n"
                f"門市：{r['門市名稱']}，商品：{r['蔬菜名稱']}，售價 {r['全聯售價(元/包或顆)']} 元（換算 {px_kg} 元/公斤），"
                f"今日批發均價 {ws_avg} 元/公斤，認證：{r['標示認證']}（{r['回報備註']}）。"
                f"請給：1. 價格合理性評語 2. 認證解讀 3. 一道 10 分鐘快手料理。"
            )
            if gemini_key:
                try:
                    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
                    res = requests.post(api_url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
                    res.raise_for_status()
                    st.success("Gemini API 即時分析：")
                    st.markdown(res.json()["candidates"][0]["content"]["parts"][0]["text"])
                except Exception as e:
                    st.error(f"Gemini API 呼叫失敗：{e}")
            else:
                comment = "CP 值極高，接近產地或有折扣，推薦入手！" if ratio <= 2.5 else "屬超市冷鏈小包裝正常區間，想更省可留意傍晚惜食貼紙。"
                st.info("未輸入 Gemini API Key，以下為系統內建分析：")
                st.markdown(
                    f"1. **價格評語**：換算約 `{px_kg} 元/公斤`（批發價的 `{ratio}x`）。{comment}\n"
                    f"2. **認證解讀**：具 `{r['標示認證']}`（{r['回報備註']}），來源經第三方機構查核。\n"
                    f"3. **快手料理**：大火爆香蒜片清炒 `{r['蔬菜名稱']}` 90 秒起鍋，最能鎖住脆甜。"
                )

# ---------- TAB 4: 天氣與漲價預測雷達 ----------
with tab4:
    st.subheader("⛈️ 產地天氣預報 × 近幾年相似風雨漲價預測")
    area_name = st.selectbox("選擇要監測的台灣農產主產地：", list(PRODUCTION_AREAS.keys()))
    area_info = PRODUCTION_AREAS[area_name]

    forecast_df, fc_src = fetch_area_forecast(area_info["lat"], area_info["lon"])
    hist_events_df, hist_src = fetch_historical_weather_events(area_info["lat"], area_info["lon"])
    st.caption(f"氣象資料來源：{fc_src} ｜ {hist_src}")

    real_peak_3d = round(float(forecast_df["日雨量(mm)"].rolling(3, min_periods=1).sum().max()), 1)
    real_max_wind = round(float(forecast_df["最大陣風(km/h)"].max()), 1)

    sim_mode = st.checkbox("🧪 開啟「颱風／豪雨情境模擬模式」（期末報告 Demo 用）", value=False)
    if sim_mode:
        sc1, sc2 = st.columns(2)
        target_rain = sc1.slider("模擬產地 3 日累積雨量 (mm)", 0.0, 300.0, 185.0, 5.0)
        target_wind = sc2.slider("模擬產地最大陣風風速 (km/h)", 10.0, 120.0, 78.0, 2.0)
    else:
        target_rain, target_wind = real_peak_3d, real_max_wind

    top3_events, pred_df = predict_surge_by_similarity(target_rain, target_wind, hist_events_df)
    max_surge = pred_df["預估批發漲幅(%)"].max()
    status = "🔴 高度漲價風險" if max_surge >= 25 else ("🟡 中度留意" if max_surge >= 12 else "🟢 菜價平穩")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("評估 3 日累積雨量", f"{target_rain} mm", delta="模擬模式" if sim_mode else "即時預報")
    m2.metric("評估最大陣風", f"{target_wind} km/h")
    m3.metric("整體菜價預警", status)
    m4.metric("最相似歷史事件", f"{top3_events.iloc[0]['風雨相似度(%)']}%", delta=top3_events.iloc[0]["事件名稱"])

    c1, c2 = st.columns([1, 1.3])
    with c1:
        st.markdown("#### 🌧️ 產地未來 7 天預報")
        st.bar_chart(forecast_df.set_index("日期")[["日雨量(mm)", "最大陣風(km/h)"]])
    with c2:
        st.markdown("#### 📈 各類蔬果預估批發漲幅 (%)")
        st.bar_chart(pred_df.set_index("作物類別")[["預估批發漲幅(%)"]])

    st.dataframe(pred_df, use_container_width=True, hide_index=True)
    st.markdown("#### 🔎 近幾年風雨最相似的 Top 3 歷史事件")
    st.dataframe(
        top3_events[["事件名稱", "start", "end", "歷史3日雨量(mm)", "歷史最大陣風(km/h)", "風雨相似度(%)", "leafy_surge", "fruit_surge"]].rename(
            columns={"start": "起始日", "end": "結束日", "leafy_surge": "歷史葉菜漲幅(%)", "fruit_surge": "歷史水果漲幅(%)"}
        ),
        use_container_width=True,
        hide_index=True
    )