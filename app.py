import html
import math
import os
import zlib
from urllib.parse import urlparse
from datetime import datetime, timedelta

import folium
import pandas as pd
import altair as alt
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
WHOLESALE_14D_CACHE_FILE = os.path.join(BASE_DIR, "wholesale_14d_cache.csv")
TYPHOON_IMPACT_CACHE_FILE = os.path.join(BASE_DIR, "typhoon_price_impact_cache.csv")

# ==========================================
# 🎨 全站客製化 CSS 美編（生鮮森林綠 × 全聯藍 × 現代玻璃卡片風）
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&display=swap');

/* 字型套用：避開 Streamlit Material Icon，防止箭頭圖示失效 */
.stApp, .stApp p, .stApp label, .stApp button, .stApp input,
.stApp select, .stApp textarea, .stApp h1, .stApp h2, .stApp h3,
.stApp h4, .stApp h5, .stApp h6, .stApp li, .stApp td, .stApp th {
    font-family: 'Noto Sans TC', -apple-system, BlinkMacSystemFont, sans-serif;
}
span[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
}

/* 主背景與頂部毛玻璃 Header（保留側欄展開鈕） */
.stApp {
    background:
        radial-gradient(circle at 8% 4%, rgba(16, 185, 129, 0.11) 0%, transparent 32%),
        radial-gradient(circle at 92% 6%, rgba(0, 91, 172, 0.08) 0%, transparent 28%),
        linear-gradient(180deg, #EDF5F0 0%, #F7FAF8 45%, #F2F6F4 100%);
    color: #1E293B;
}
header[data-testid="stHeader"] {
    background: rgba(237, 245, 240, 0.72) !important;
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border-bottom: 1px solid rgba(220, 232, 223, 0.7);
}
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1420px;
}
footer { visibility: hidden; height: 0; }

/* 精緻捲動條 */
::-webkit-scrollbar { width: 7px; height: 7px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
    background: rgba(100, 116, 139, 0.28);
    border-radius: 999px;
}
::-webkit-scrollbar-thumb:hover { background: rgba(21, 128, 61, 0.45); }

/* 統一所有 st.container(border=True) 為現代白卡 */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255, 255, 255, 0.96);
    border: 1px solid #DCE8DF !important;
    border-radius: 18px !important;
    box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

/* Expander 折疊區塊卡片化 */
div[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #DCE8DF !important;
    border-radius: 16px !important;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.03);
    overflow: hidden;
}
div[data-testid="stExpander"] summary {
    font-weight: 700 !important;
    color: #0F172A !important;
    padding: 12px 16px !important;
}
div[data-testid="stExpander"] summary:hover {
    background: #F0FDF4;
    color: #15803D !important;
}

/* 側邊欄 */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #FFFFFF 0%, #F7FBF8 100%) !important;
    border-right: 1px solid #DCE8DF;
}
.sidebar-brand {
    background: linear-gradient(135deg, #065F46 0%, #15803D 65%, #005BAC 100%);
    color: #FFFFFF;
    border-radius: 16px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 6px 16px rgba(6, 95, 70, 0.16);
}
.sidebar-brand-title {
    font-size: 1.08rem;
    font-weight: 900;
    margin: 0 0 3px 0;
    letter-spacing: 0.3px;
}
.sidebar-brand-sub {
    font-size: 0.78rem;
    color: rgba(255, 255, 255, 0.85);
    margin: 0;
}
.sidebar-source-card {
    background: #FFFFFF;
    border: 1px solid #E2ECE5;
    border-radius: 12px;
    padding: 10px 12px;
    margin-bottom: 8px;
    font-size: 0.82rem;
    color: #334155;
    line-height: 1.5;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.025);
}
.sidebar-source-head {
    display: flex;
    align-items: center;
    gap: 7px;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 2px;
}
.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    display: inline-block;
    flex-shrink: 0;
}
.dot-ok { background: #16A34A; box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.16); }
.dot-warn { background: #D97706; box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.16); }
.sidebar-stat {
    background: #F4F9F6;
    border: 1px solid #DCE8DF;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
    font-size: 0.83rem;
    color: #334155;
    line-height: 1.65;
}
section[data-testid="stSidebar"] .stButton button {
    border-radius: 11px;
    border: 1px solid #CBD5E1;
    background-color: #FFFFFF;
    color: #0F172A;
    font-weight: 700;
    transition: all 0.18s ease;
}
section[data-testid="stSidebar"] .stButton button:hover {
    border-color: #15803D;
    color: #15803D;
    background-color: #F0FDF4;
    transform: translateY(-1px);
}

/* Hero 頂部漸層橫幅（補上光暈裝飾並維持首屏緊湊） */
.hero-banner {
    background: linear-gradient(128deg, #064E3B 0%, #15803D 50%, #005BAC 100%);
    border-radius: 22px;
    padding: 24px 32px;
    color: #FFFFFF;
    box-shadow: 0 14px 32px rgba(6, 95, 70, 0.18);
    margin-bottom: 18px;
    position: relative;
    overflow: hidden;
}
.hero-banner::before {
    content: "";
    position: absolute;
    width: 340px;
    height: 340px;
    right: -80px;
    top: -150px;
    border-radius: 999px;
    background: radial-gradient(circle, rgba(255,255,255,0.18) 0%, transparent 68%);
    pointer-events: none;
}
.hero-banner::after {
    content: "";
    position: absolute;
    width: 240px;
    height: 240px;
    left: 28%;
    bottom: -145px;
    border-radius: 999px;
    background: radial-gradient(circle, rgba(134,239,172,0.18) 0%, transparent 70%);
    pointer-events: none;
}
.hero-inner { position: relative; z-index: 1; }
.hero-title {
    font-size: clamp(1.55rem, 2.2vw, 2.02rem);
    font-weight: 900;
    letter-spacing: 0.4px;
    margin: 0 0 6px 0;
    color: #FFFFFF;
    line-height: 1.25;
}
.hero-sub {
    font-size: 0.94rem;
    color: rgba(255, 255, 255, 0.9);
    margin: 0 0 14px 0;
    line-height: 1.55;
}
.hero-badges { display: flex; flex-wrap: wrap; gap: 8px; }
.hero-pill {
    background: rgba(255, 255, 255, 0.16);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 0.82rem;
    font-weight: 600;
    color: #FFFFFF;
    font-variant-numeric: tabular-nums;
}

/* Tab 2 區塊頂部條 */
.tab-section-banner {
    background: linear-gradient(125deg, #0F172A 0%, #0369A1 58%, #0F766E 100%);
    color: #FFFFFF;
    border-radius: 18px;
    padding: 18px 24px;
    margin-bottom: 14px;
    box-shadow: 0 10px 24px rgba(3, 105, 161, 0.14);
}
.tab-section-banner h3 {
    margin: 0 0 4px 0 !important;
    padding: 0 !important;
    font-size: 1.28rem !important;
    font-weight: 900 !important;
    color: #FFFFFF !important;
}
.tab-section-banner p {
    margin: 0 !important;
    font-size: 0.88rem;
    color: rgba(255, 255, 255, 0.86);
}

/* 膠囊式分頁標籤 (Tabs) */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: #FFFFFF;
    padding: 7px;
    border-radius: 16px;
    border: 1px solid #DCE8DF;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    margin-bottom: 16px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 11px !important;
    padding: 9px 20px !important;
    font-weight: 700 !important;
    font-size: 0.93rem !important;
    color: #475569 !important;
    border: none !important;
    background-color: transparent !important;
    transition: all 0.18s ease;
}
.stTabs [data-baseweb="tab"]:hover {
    background-color: #F0FDF4 !important;
    color: #15803D !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #15803D 0%, #0D9488 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(21, 128, 61, 0.25);
}
.stTabs [data-baseweb="tab-highlight"] { display: none; }

/* 水平 Radio 膠囊化（模式切換、檢視切換、圖表維度切換） */
div[role="radiogroup"][aria-orientation="horizontal"] {
    gap: 6px;
    flex-wrap: wrap;
}
div[role="radiogroup"][aria-orientation="horizontal"] label[data-baseweb="radio"] {
    background: #F1F5F9;
    border: 1px solid #E2E8F0;
    border-radius: 999px;
    padding: 4px 12px;
    margin: 0 !important;
    transition: all 0.15s ease;
}
div[role="radiogroup"][aria-orientation="horizontal"] label[data-baseweb="radio"]:hover {
    border-color: #86EFAC;
    background: #F0FDF4;
}
div[role="radiogroup"][aria-orientation="horizontal"] label[data-baseweb="radio"]:has(input:checked) {
    background: #DCFCE7;
    border-color: #16A34A;
    color: #166534;
}

/* 按鈕與輸入框統一圓角與互動感 */
.stButton button[kind="primary"],
a[data-testid="stLinkButton"] {
    border-radius: 11px !important;
    font-weight: 700 !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease !important;
}
.stButton button[kind="primary"] {
    background: linear-gradient(135deg, #15803D, #16A34A) !important;
    border: none !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(21, 128, 61, 0.22);
}
.stButton button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(21, 128, 61, 0.28);
}
.stButton button[kind="secondary"] {
    border-radius: 11px !important;
    border: 1px solid #CBD5E1 !important;
    background-color: #FFFFFF !important;
    font-weight: 600 !important;
    color: #334155 !important;
    transition: all 0.15s ease;
}
.stButton button[kind="secondary"]:hover {
    border-color: #15803D !important;
    color: #15803D !important;
    background-color: #F0FDF4 !important;
}
div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    border-radius: 11px !important;
}
div[data-baseweb="input"] > div:focus-within {
    border-color: #15803D !important;
    box-shadow: 0 0 0 2px rgba(21, 128, 61, 0.15) !important;
}

/* Folium 地圖圓角卡片外框 */
iframe[title*="streamlit_folium"] {
    border-radius: 16px !important;
    border: 1px solid #D4E4DA !important;
    box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06) !important;
    overflow: hidden;
}

/* KPI 數據卡（響應式字級避免長標籤換行擠爆） */
div[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #DCE8DF;
    border-left: 5px solid #15803D;
    border-radius: 15px;
    padding: 14px 18px;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
    height: 100%;
}
div[data-testid="stMetricLabel"] {
    font-size: 0.84rem !important;
    font-weight: 700 !important;
    color: #64748B !important;
}
div[data-testid="stMetricValue"] {
    font-size: clamp(1.18rem, 1.45vw, 1.52rem) !important;
    font-weight: 900 !important;
    color: #0F172A !important;
    line-height: 1.3 !important;
    font-variant-numeric: tabular-nums;
}

/* DataFrame 柔和邊框與警示框圓角 */
div[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #E2ECE5;
}
div[data-testid="stAlert"] {
    border-radius: 12px !important;
}

/* 門市標題卡片 */
.store-header-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);
    border: 1px solid #BFDBFE;
    border-left: 6px solid #005BAC;
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 12px;
    box-shadow: 0 4px 14px rgba(0, 91, 172, 0.07);
}
.store-title {
    font-size: 1.28rem;
    font-weight: 900;
    color: #004A8F;
    margin: 0 0 6px 0;
}
.store-meta {
    font-size: 0.88rem;
    color: #475569;
    line-height: 1.7;
}

/* 生鮮商品單品卡（加上來源色條，一眼區分實報 / API / 範例） */
.veggie-card {
    background: #FFFFFF;
    border: 1px solid #E2ECE5;
    border-left: 4px solid #CBD5E1;
    border-radius: 14px;
    padding: 13px 15px;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
}
.veggie-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(21, 128, 61, 0.10);
    border-color: #86EFAC;
}
.veggie-card.veggie-real { border-left: 4px solid #16A34A; }
.veggie-card.veggie-api  { border-left: 4px solid #0284C7; }
.veggie-card.veggie-demo { border-left: 4px solid #CBD5E1; }
.veggie-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 10px;
    margin-bottom: 8px;
}
.veggie-name {
    font-size: 1.01rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.4;
}
.price-real, .price-est {
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.83rem;
    white-space: nowrap;
    flex-shrink: 0;
    font-variant-numeric: tabular-nums;
}
.price-real {
    background: #DCFCE7;
    color: #166534;
    border: 1px solid #86EFAC;
    font-weight: 800;
}
.price-est {
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    font-weight: 700;
}
.veggie-sub {
    font-size: 0.84rem;
    color: #475569;
    line-height: 1.65;
}
.veggie-foot {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 7px;
    padding-top: 7px;
    border-top: 1px dashed #E2ECE5;
    font-size: 0.82rem;
    color: #475569;
}

/* 徽章與標籤 */
.cert-badge {
    display: inline-block;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 0.76rem;
    font-weight: 700;
    margin-right: 6px;
}
.cert-tap { background: #DCFCE7; color: #15803D; border: 1px solid #86EFAC; }
.cert-org { background: #FEF3C7; color: #B45309; border: 1px solid #FCD34D; }
.cert-cas { background: #DBEAFE; color: #1D4ED8; border: 1px solid #93C5FD; }
.cert-gen { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }

.src-tag {
    display: inline-block;
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 0.72rem;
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
    font-size: 0.72rem;
    font-weight: 600;
    margin-left: 5px;
    vertical-align: middle;
}

/* 認證查詢大卡片（已合併原本重複宣告的 .tap-card） */
.tap-card {
    background: #FFFFFF;
    border: 1px solid #DCE8DF;
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 10px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
}
.tap-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(21, 128, 61, 0.09);
    border-color: #86EFAC;
}
.tap-card-main { flex: 1 1 320px; min-width: 0; }
.tap-card-title { font-size: 1.04rem; font-weight: 800; color: #0F172A; margin-bottom: 5px; line-height: 1.5; }
.tap-card-row { font-size: 0.89rem; color: #334155; margin-bottom: 4px; line-height: 1.55; }
.tap-card-foot { font-size: 0.82rem; color: #64748B; line-height: 1.55; }
.tap-code {
    background: #F1F5F9;
    color: #0F172A;
    padding: 2px 7px;
    border-radius: 6px;
    font-size: 0.81rem;
    border: 1px solid #E2E8F0;
}
.tap-status {
    background: #ECFDF5;
    color: #047857;
    border: 1px solid #6EE7B7;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 0.83rem;
    font-weight: 700;
    white-space: nowrap;
}
.tap-status-info { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
.tap-status-warn { background: #FEF3C7; color: #B45309; border: 1px solid #FCD34D; }
.tap-status-exp  { background: #FEE2E2; color: #B91C1C; border: 1px solid #FCA5A5; }
.tap-status-demo { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }

/* 官方連結 / 導航 / 快速查核結果卡 */
.tap-official-link {
    display: inline-block;
    color: #0369A1 !important;
    font-weight: 700;
    text-decoration: none;
    border-bottom: 1px dashed #7DD3FC;
    white-space: nowrap;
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
    padding: 12px 15px;
    margin: 8px 0;
    font-size: 0.88rem;
    color: #1E293B;
    line-height: 1.65;
}
.store-nav-link {
    display: inline-block;
    margin-left: 8px;
    padding: 2px 10px;
    border-radius: 999px;
    background: #EFF6FF;
    color: #0369A1 !important;
    border: 1px solid #BFDBFE;
    font-size: 0.77rem;
    font-weight: 700;
    text-decoration: none;
    transition: background 0.15s ease;
}
.store-nav-link:hover { background: #DBEAFE; color: #0C4A6E !important; }
.ai-weather-pill {
    display: inline-block;
    padding: 4px 11px;
    border-radius: 999px;
    background: #F0FDF4;
    border: 1px solid #86EFAC;
    color: #166534;
    font-size: 0.8rem;
    font-weight: 700;
    margin: 6px 0 8px 0;
}
.quick-hint-chip {
    display: inline-block;
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 1px 6px;
    font-size: 0.77rem;
    color: #334155;
    font-family: monospace;
}
.basket-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 7px 11px;
    margin: 5px 0;
    border-radius: 9px;
    background: #FFFFFF;
    border: 1px solid #E2ECE5;
    font-size: 0.87rem;
    font-variant-numeric: tabular-nums;
}
.basket-row:hover { border-color: #86EFAC; background: #F8FDF9; }
.trend-up { color: #B91C1C; font-weight: 700; }
.trend-down { color: #15803D; font-weight: 700; }
.trend-flat { color: #475569; font-weight: 700; }

/* AI 顧問回覆盒 */
.ai-box {
    background: linear-gradient(135deg, #FFFFFF 0%, #F0FDF4 100%);
    border: 1px solid #86EFAC;
    border-left: 6px solid #15803D;
    border-radius: 16px;
    padding: 20px 24px;
    margin-top: 10px;
    box-shadow: 0 6px 20px rgba(21, 128, 61, 0.08);
    line-height: 1.8;
    font-size: 0.94rem;
    color: #1E293B;
}

/* 行動裝置微調 */
@media (max-width: 768px) {
    .hero-banner { padding: 18px 20px; border-radius: 16px; }
    .hero-sub { font-size: 0.86rem; }
    .block-container { padding-left: 0.9rem !important; padding-right: 0.9rem !important; }
    .tap-card { padding: 14px 15px; }
    .ai-box { padding: 15px 17px; }
}
/* Tab 2 風險狀態視覺條 */
.risk-strip {
    border-radius: 14px;
    padding: 14px 18px;
    margin: 12px 0 4px 0;
    border: 1px solid #CBD5E1;
    background: #F8FAFC;
}
.risk-strip-high { background: #FEF2F2; border-color: #FCA5A5; color: #991B1B; }
.risk-strip-mid  { background: #FFFBEB; border-color: #FCD34D; color: #92400E; }
.risk-strip-low  { background: #F0FDF4; border-color: #86EFAC; color: #166534; }
.risk-strip-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 0.92rem;
    font-weight: 800;
    margin-bottom: 8px;
}
.risk-track {
    width: 100%;
    height: 10px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.08);
    overflow: hidden;
}
.risk-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.3s ease;
}
.risk-meta {
    margin-top: 6px;
    font-size: 0.82rem;
    opacity: 0.9;
}

/* 全站頁尾 */
.app-footer {
    margin-top: 2.2rem;
    padding: 16px 20px;
    border-top: 1px solid #D1FAE5;
    color: #64748B;
    font-size: 0.82rem;
    line-height: 1.7;
    text-align: center;
}
.app-footer b { color: #334155; }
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
    ("連江縣", "台北", 26.1505, 119.9499),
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
    ["嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣"],
    ["花蓮縣", "台東縣"],
    ["金門縣", "連江縣", "澎湖縣"],
]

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
def load_typhoon_price_impact():
    """讀取本地離線腳本產出的歷史颱風真實菜價實證 CSV。"""
    if os.path.exists(TYPHOON_IMPACT_CACHE_FILE):
        try:
            df = pd.read_csv(TYPHOON_IMPACT_CACHE_FILE)
            if not df.empty and "事件名稱" in df.columns:
                return df
        except Exception:
            pass
    return pd.DataFrame()


@st.cache_data(ttl=86400)
def fetch_historical_weather_events(lat, lon):
    url = "https://archive-api.open-meteo.com/v1/archive"
    end_limit = (datetime.now() - timedelta(days=5)).strftime("%Y-%m-%d")
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": "2024-01-01",
        "end_date": end_limit,
        "daily": "precipitation_sum,wind_gusts_10m_max",
        "timezone": "Asia/Taipei",
    }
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

    impact_df = load_typhoon_price_impact()
    impact_map = {}
    if not impact_df.empty:
        for _, ir in impact_df.iterrows():
            impact_map[str(ir["事件名稱"]).strip()] = ir

    enriched = []
    real_ev_cnt = 0
    for ev in HISTORICAL_EVENTS:
        rain_3d, wind_max = ev["fallback_rain"], ev["fallback_wind"]
        if archive_df is not None:
            sub = archive_df[
                (archive_df["date"] >= ev["start"]) & (archive_df["date"] <= ev["end"])
            ].sort_values("date")
            if not sub.empty and float(sub["wind"].max()) > 0:
                # 統一取區間內「最高連續 3 日滾動總雨量」，避免跨 4 天事件多算 1 天雨量
                rain_3d = round(float(sub["rain"].rolling(3, min_periods=1).sum().max()), 1)
                wind_max = round(float(sub["wind"].max()), 1)

        rec = dict(ev)
        price_src = "參考基準"
        ir = impact_map.get(ev["事件名稱"])
        emp_fields = 0
        if ir is not None:
            for prefix in ("leafy", "cabbage", "fruit", "root"):
                val = pd.to_numeric(ir.get(f"{prefix}_surge"), errors="coerce")
                if pd.notna(val):
                    rec[f"{prefix}_surge"] = round(float(val), 1)
                    emp_fields += 1
                for suf in ("base", "peak", "peak_date", "avg_surge", "n_days"):
                    rec[f"{prefix}_{suf}"] = ir.get(f"{prefix}_{suf}", "")
            if emp_fields == 4:
                price_src = "農業部 API 實證"
                real_ev_cnt += 1
            elif emp_fields > 0:
                price_src = f"部分實證 ({emp_fields}/4)"
                real_ev_cnt += 1
            rec["市場範圍"] = str(ir.get("市場範圍", "台北一"))
            rec["基準期區間"] = str(ir.get("基準期區間", ""))
        else:
            rec["市場範圍"] = "—"
            rec["基準期區間"] = "—"

        rec["價格資料來源"] = price_src
        rec["歷史3日雨量(mm)"] = rain_3d
        rec["歷史最大陣風(km/h)"] = wind_max
        enriched.append(rec)

    price_label = f"菜價實證 {real_ev_cnt}/{len(HISTORICAL_EVENTS)} 事件" if real_ev_cnt > 0 else "菜價為內建參考基準"
    return pd.DataFrame(enriched), f"{src_label} ｜ {price_label}"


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
def _source_dot_cls(src_text):
    t = str(src_text)
    if any(k in t for k in ("備援", "示範", "範例", "失敗")):
        return "dot-warn"
    return "dot-ok"

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">🥬 生鮮雷達控制台</div>
            <div class="sidebar-brand-sub">全台門市 × 批發菜價 × 溯源氣象</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for icon, label, val in [
        ("🏪", "全台門市", stores_src),
        ("📊", "批發行情", wholesale_src),
        ("🛡️", "政府認證", tap_src),
    ]:
        st.markdown(
            f"<div class='sidebar-source-card'>"
            f"<div class='sidebar-source-head'><span class='status-dot {_source_dot_cls(val)}'></span>{icon} {label}</div>"
            f"<div>{html.escape(str(val))}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    if st.button("🔄 重新抓取全台全聯座標", width="stretch"):
        fetch_all_pxmart_stores.clear()
        if os.path.exists(STORES_CACHE_FILE):
            os.remove(STORES_CACHE_FILE)
        st.rerun()

    st.markdown("---")
    gemini_key = st.text_input(
        "🔑 Gemini API Key（選填）",
        type="password",
        placeholder="貼上金鑰啟用 AI 即時分析",
        help="也可在 Render 的 Environment Variables 設定 GEMINI_API_KEY，訪客免填也能使用。",
    )
    st.markdown(
        "<div class='sidebar-stat'>"
        "<b>💡 快速導覽</b><br>"
        "1. 選縣市或搜尋地標，點擊地圖上的<b>藍色圓點</b><br>"
        "2. 右側看 12 項菜源與菜價，點連結直接官方覆核<br>"
        "3. 下方一站式<b>查追溯碼</b>並產生 <b>AI 買菜與食安建議</b>"
        "</div>",
        unsafe_allow_html=True,
    )

# Hero Banner
st.markdown(f"""
<div class="hero-banner">
  <div class="hero-inner">
    <div class="hero-title">🥬 全台全聯生鮮地圖・溯源與菜價雷達</div>
    <div class="hero-sub">結合全台灣門市地圖、農業部即時交易行情與產銷履歷 API，以及 Open-Meteo 產地豪雨颱風漲價預測</div>
    <div class="hero-badges">
      <span class="hero-pill">🗺️ 已收錄 {len(stores_df)} 間全台全聯</span>
      <span class="hero-pill">📊 農業部即時批發菜價</span>
      <span class="hero-pill">🛡️ TAP 產銷履歷 / 有機 / CAS</span>
      <span class="hero-pill">⛈️ 近 3 年風雨相似度預測</span>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 7. 整合輔助函式（價格換算 / 天氣風險連動 / Gemini 呼叫）
# ==========================================
def parse_price_int(price_label):
    head = str(price_label).split("・")[0]
    digits = "".join(ch for ch in head if ch.isdigit())
    return int(digits) if digits else 0


def find_staple_spec(item_name):
    for spec in STAPLE_ITEMS:
        if spec["name"] == item_name:
            return spec
    return None


def calc_item_price_metrics(item, store_name, reports_df):
    spec = find_staple_spec(item["name"])
    weight_kg = float(spec["weight_kg"]) if spec else 0.25
    price_val = parse_price_int(item["price_label"])

    if item.get("is_real") and reports_df is not None and not reports_df.empty and spec:
        s_rep = reports_df[reports_df["門市名稱"].astype(str) == str(store_name)]
        mask = (
            (s_rep["對應批發關鍵字"].astype(str) == spec["report_kw"])
            | s_rep["蔬菜名稱"].astype(str).str.contains(spec["match_name_kw"], case=False, na=False)
        )
        matched = s_rep[mask]
        if not matched.empty:
            r0 = matched.iloc[0]
            p_num = pd.to_numeric(r0.get("全聯售價(元/包或顆)"), errors="coerce")
            w_num = pd.to_numeric(r0.get("約略重量(公斤)"), errors="coerce")
            if pd.notna(p_num) and p_num > 0:
                price_val = int(round(float(p_num)))
            if pd.notna(w_num) and w_num > 0:
                weight_kg = float(w_num)

    ws_avg = round(float(item.get("ws_price", 30.0) or 30.0), 1)
    px_kg = round(price_val / max(weight_kg, 0.05), 1)
    ratio = round(px_kg / max(ws_avg, 1.0), 1)
    return price_val, round(weight_kg, 2), px_kg, ws_avg, ratio


def get_weather_context_for_category(category):
    """依蔬果分類對應主產地，讀取快取的未來 7 天氣象預報與漲價風險。"""
    try:
        area_keys = list(PRODUCTION_AREAS.keys())
        if category == "瓜果／水果類":
            area_key = next((k for k in area_keys if "屏東" in k), area_keys[0])
        else:
            area_key = next((k for k in area_keys if "雲林" in k), area_keys[0])

        area_info = PRODUCTION_AREAS[area_key]
        fc_df, _ = fetch_area_forecast(area_info["lat"], area_info["lon"])
        hist_df, _ = fetch_historical_weather_events(area_info["lat"], area_info["lon"])
        peak_3d = round(float(fc_df["日雨量(mm)"].rolling(3, min_periods=1).sum().max()), 1)
        max_wind = round(float(fc_df["最大陣風(km/h)"].max()), 1)
        top3, pred_df = predict_surge_by_similarity(peak_3d, max_wind, hist_df)

        row_df = pred_df[pred_df["作物類別"] == category]
        if row_df.empty:
            row_df = pred_df.iloc[[0]]
        rr = row_df.iloc[0]
        return {
            "area_short": area_key.split("（")[0],
            "surge_pct": float(rr["預估批發漲幅(%)"]),
            "risk_badge": str(rr["風險燈號"]),
            "lag": str(rr["遞延時間"]),
            "peak_3d": peak_3d,
            "max_wind": max_wind,
            "top_event": str(top3.iloc[0]["事件名稱"]),
        }
    except Exception:
        return None


def generate_ai_advice_html(
    api_key_input,
    store_name,
    veg_name,
    price_val,
    is_real,
    px_kg,
    ws_avg,
    ratio,
    cert,
    origin,
    farm,
    trace_code,
    note,
    weather_ctx,
):
    """優先使用 Gemini 2.5 Flash 即時生成，無金鑰或呼叫失敗時自動改用規則報告。"""
    effective_key = (api_key_input or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    price_type_txt = "門市實報架上價" if is_real else "依鄰近批發均價推估的參考價"

    weather_prompt_line = "產地氣象風險：暫無即時預報資料。"
    if weather_ctx:
        weather_prompt_line = (
            f"產地氣象風險（{weather_ctx['area_short']}）：未來 7 天 3 日峰值雨量 {weather_ctx['peak_3d']} mm、"
            f"最大陣風 {weather_ctx['max_wind']} km/h，預估批發漲幅 {weather_ctx['surge_pct']}%（{weather_ctx['risk_badge']}，遞延：{weather_ctx['lag']}）。"
        )

    prompt = (
        "你是台灣生鮮買菜與食安顧問，請用繁體中文 180 字內分 4 點簡潔回答：\n"
        f"門市：{store_name}\n"
        f"商品：{veg_name}｜價格：{price_val} 元（{price_type_txt}，換算 {px_kg} 元/公斤）\n"
        f"鄰近批發均價：{ws_avg} 元/公斤（零售/批發約 {ratio} 倍）\n"
        f"產地與農場：{origin}（{farm}）｜認證：{cert}（追溯碼：{trace_code}）｜備註：{note}\n"
        f"{weather_prompt_line}\n"
        "請給：1. 價格合理性評語 2. 產地與認證解讀 3. 本週採買時機建議（結合天氣風險） 4. 一道 10 分鐘快手料理。"
    )

    err_banner = ""
    if effective_key:
        try:
            api_url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={effective_key}"
            )
            res = requests.post(
                api_url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=20,
            )
            res.raise_for_status()
            data = res.json()
            candidates = data.get("candidates") or []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts") or []
                ai_text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                if ai_text:
                    safe_ai = html.escape(ai_text).replace("\n", "<br>")
                    return (
                        f"<div class='ai-box'><b>✨ Gemini AI 即時跨模組分析報告</b>"
                        f"<span class='src-tag src-real'>AI 生成</span><br><br>{safe_ai}</div>"
                    )
            err_banner = "⚠️ Gemini 回傳內容為空，已自動切換為系統智慧分析。"
        except Exception as e:
            safe_err = str(e).replace(effective_key, "***")
            err_banner = f"⚠️ Gemini API 呼叫失敗（{html.escape(safe_err[:80])}），已自動切換為系統智慧分析。"

    # 規則式備援報告（免金鑰也能順暢 Demo）
    if ratio <= 2.3:
        price_comment = "CP 值極高，接近產地批發區間或有門市促銷，建議優先入手。"
    elif ratio <= 3.2:
        price_comment = "屬於超市冷鏈小包裝的合理零售區間，若想再省預算可留意傍晚惜食貼紙。"
    else:
        price_comment = "換算單價相對批發均價偏高，建議搭配當季特價或改選耐放根莖菇類平衡菜籃預算。"

    if weather_ctx:
        if weather_ctx["surge_pct"] >= 25:
            buy_timing = (
                f"{html.escape(weather_ctx['area_short'])}近期風雨偏強，預估漲幅 "
                f"<b>+{weather_ctx['surge_pct']}%</b>（{html.escape(weather_ctx['lag'])}），"
                f"建議趁目前價格平穩先適量採買，或改搭紅蘿蔔／洋蔥／金針菇避險。"
            )
        elif weather_ctx["surge_pct"] >= 12:
            buy_timing = (
                f"{html.escape(weather_ctx['area_short'])}有局部降雨，預估漲幅 "
                f"<b>+{weather_ctx['surge_pct']}%</b>，可留意後續 3～7 天菜價波動。"
            )
        else:
            buy_timing = (
                f"{html.escape(weather_ctx['area_short'])}未來 7 天天氣相對穩定（預估波動 "
                f"<b>+{weather_ctx['surge_pct']}%</b>），按日常需求採買即可。"
            )
    else:
        buy_timing = "可切換至「⛈️ 天氣與漲價預測雷達」分頁查看最新產地豪雨與颱風預警。"

    trace_note = f"追溯碼 <code>{html.escape(str(trace_code))}</code>" if str(trace_code).strip() else "未填追溯碼"
    header_tip = (
        f"<div style='color:#B45309;font-size:0.84rem;margin-bottom:8px;'>{err_banner}</div>"
        if err_banner
        else "<span style='color:#64748B;font-size:0.83rem;'>（左側填入 Gemini Key 或設定 GEMINI_API_KEY 可升級生成式 AI）</span>"
    )
    return (
        f"<div class='ai-box'>"
        f"<b>🤖 系統智慧分析報告</b> {header_tip}<br><br>"
        f"<b>1. 價格合理性評語</b>：{html.escape(str(veg_name))}（{price_type_txt}）換算約 "
        f"<b>NT$ {px_kg} / 公斤</b>，約為批發均價 NT$ {ws_avg} 的 <b>{ratio} 倍</b>。{price_comment}<br>"
        f"<b>2. 產地與認證解讀</b>：{cert_badge_html(cert)}｜{html.escape(str(origin))}（{html.escape(str(farm))}），"
        f"{trace_note}，備註：{html.escape(str(note))}。建議可透過右側「官方查核快速通道」覆核包裝批次。<br>"
        f"<b>3. 採買時機建議</b>：{buy_timing}<br>"
        f"<b>4. 10 分鐘快手料理</b>：大火爆香蒜片後放入「{html.escape(str(veg_name))}」快炒 90 秒加少許鹽起鍋，鎖住鮮甜與口感。"
        f"</div>"
    )

# ==========================================
# 7B. 批發近 14 天趨勢折線圖 & AI 一週買菜籃＋避險菜單
# ==========================================
def to_roc_date(dt):
    return f"{dt.year - 1911}.{dt.month:02d}.{dt.day:02d}"


def parse_roc_date(roc_str):
    parts = str(roc_str or "").strip().split(".")
    if len(parts) != 3:
        return None
    try:
        return datetime(int(parts[0]) + 1911, int(parts[1]), int(parts[2])).strftime("%Y-%m-%d")
    except Exception:
        return None


@st.cache_data(ttl=3600)
def fetch_wholesale_14d_trend(days=14):
    """優先讀取本地 CSV 快取；無快取則嘗試即時抓農業部 API；最後以明確標註的示範趨勢備援。"""
    if os.path.exists(WHOLESALE_14D_CACHE_FILE):
        try:
            df = pd.read_csv(WHOLESALE_14D_CACHE_FILE)
            if not df.empty and {"日期", "品名", "市場名稱", "平均價"}.issubset(df.columns):
                df["平均價"] = pd.to_numeric(df["平均價"], errors="coerce")
                if "交易量" in df.columns:
                    df["交易量"] = pd.to_numeric(df["交易量"], errors="coerce").fillna(0.0)
                else:
                    df["交易量"] = 0.0
                df = df.dropna(subset=["平均價"]).sort_values("日期")
                if not df.empty:
                    d_min, d_max = df["日期"].min(), df["日期"].max()
                    return df, f"本地農業部快取（{d_min} ~ {d_max}）", True
        except Exception:
            pass

    # 若無本地快取，嘗試即時向農業部抓近 days 天（預設僅抓台北一避免逾時）
    end_dt = datetime.now()
    start_dt = end_dt - timedelta(days=days - 1)
    url = "https://data.moa.gov.tw/Service/OpenData/FromM/FarmTransData.aspx"
    rows = []
    try:
        for offset in range(0, days, 4):
            c_start = start_dt + timedelta(days=offset)
            c_end = min(c_start + timedelta(days=3), end_dt)
            res = requests.get(
                url,
                params={
                    "StartDate": to_roc_date(c_start),
                    "EndDate": to_roc_date(c_end),
                    "MarketName": "台北一",
                    "$top": 1000,
                },
                timeout=8,
            )
            res.raise_for_status()
            data = res.json()
            if not isinstance(data, list):
                continue
            for r in data:
                crop = str(r.get("作物名稱") or "").strip()
                if not crop or crop == "休市":
                    continue
                iso = parse_roc_date(r.get("交易日期"))
                if not iso or iso < c_start.strftime("%Y-%m-%d") or iso > c_end.strftime("%Y-%m-%d"):
                    continue
                px = pd.to_numeric(r.get("平均價"), errors="coerce")
                vol = pd.to_numeric(r.get("交易量"), errors="coerce")
                if pd.isna(px) or pd.isna(vol) or px <= 0 or vol <= 0:
                    continue
                for spec in STAPLE_ITEMS:
                    kws = [k for k in spec["ws_kw"].split("|") if k]
                    if any(k in crop for k in kws):
                        rows.append({
                            "日期": iso,
                            "交易日期": str(r.get("交易日期")),
                            "品名": spec["report_name"],
                            "作物類別": spec["category"],
                            "市場名稱": str(r.get("市場名稱") or "台北一"),
                            "px_vol": float(px) * float(vol),
                            "交易量": float(vol),
                        })
                        break
        if rows:
            raw_df = pd.DataFrame(rows)
            grp = (
                raw_df.groupby(["日期", "交易日期", "品名", "作物類別", "市場名稱"], as_index=False)
                .agg(px_vol=("px_vol", "sum"), 交易量=("交易量", "sum"))
            )
            grp["平均價"] = (grp["px_vol"] / grp["交易量"]).round(1)
            out_df = grp.drop(columns=["px_vol"]).sort_values("日期")
            return out_df, "農業部即時 API（台北一）", True
    except Exception:
        pass

    # 最後備援：明確標示為「示範趨勢」，絕不偽裝成即時行情
    demo_offsets = [1.00, 0.98, 1.03, 1.06, 1.04, 1.08, 1.05, 1.02, 0.99, 1.01, 1.04, 1.07, 1.05, 1.03]
    demo_rows = []
    for i in range(days):
        d = (end_dt - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
        roc = to_roc_date(end_dt - timedelta(days=days - 1 - i))
        f_idx = i % len(demo_offsets)
        for j, spec in enumerate(STAPLE_ITEMS):
            wave = demo_offsets[(f_idx + j) % len(demo_offsets)]
            demo_rows.append({
                "日期": d,
                "交易日期": roc,
                "品名": spec["report_name"],
                "作物類別": spec["category"],
                "市場名稱": "示範基準",
                "平均價": round(spec["def_ws"] * wave, 1),
                "交易量": 10000.0,
            })
    return pd.DataFrame(demo_rows), "系統示範趨勢（請先執行 get_moa_caches.py 取得真實歷史）", False


def select_trend_market(trend_df, market_kw):
    """優先匹配門市對應批發市場；找不到就明確退回台北一或全部均價。"""
    if trend_df is None or trend_df.empty:
        return pd.DataFrame(), "無資料"
    sub = trend_df[trend_df["市場名稱"].astype(str).str.contains(str(market_kw), na=False)]
    if not sub.empty:
        mk_names = "、".join(sorted(sub["市場名稱"].astype(str).unique())[:2])
        return sub, mk_names
    tp = trend_df[trend_df["市場名稱"].astype(str).str.contains("台北一|台北", na=False)]
    if not tp.empty:
        return tp, f"台北市場（{market_kw} 無近 14 日資料）"
    return trend_df, "全市場平均"


def calc_trend_summary(sub_df, report_name):
    """回傳某品項近 14 日統計字典。"""
    if sub_df is None or sub_df.empty:
        return None
    s = sub_df[sub_df["品名"] == report_name].copy()
    if s.empty:
        return None
    daily = s.groupby("日期", as_index=False)["平均價"].mean().sort_values("日期")
    if daily.empty:
        return None
    first_p = float(daily["平均價"].iloc[0])
    last_p = float(daily["平均價"].iloc[-1])
    pct = round((last_p - first_p) / max(first_p, 0.1) * 100.0, 1)
    return {
        "first_p": round(first_p, 1),
        "last_p": round(last_p, 1),
        "min_p": round(float(daily["平均價"].min()), 1),
        "max_p": round(float(daily["平均價"].max()), 1),
        "pct": pct,
        "days_n": len(daily),
        "last_date": str(daily["日期"].iloc[-1]),
    }


def render_wholesale_trend_panel(store_row):
    """近 14 天批發價格趨勢折線圖面板（Tab 1 下方）。"""
    trend_df, trend_src, is_real_trend = fetch_wholesale_14d_trend(14)
    market_kw = str(store_row.get("對應批發市場", "台北"))
    mk_df, mk_label = select_trend_market(trend_df, market_kw)

    with st.container(border=True):
        st.markdown("#### 📈 近 14 天批發菜價趨勢折線圖")
        src_badge = (
            f"<span class='src-tag src-api'>{html.escape(trend_src)}</span>"
            if is_real_trend
            else f"<span class='src-tag src-demo'>{html.escape(trend_src)}</span>"
        )
        st.markdown(
            f"對照市場：<b>{html.escape(mk_label)}</b> {src_badge}",
            unsafe_allow_html=True,
        )

        all_names = [s["report_name"] for s in STAPLE_ITEMS]
        default_pick = [n for n in ["甘藍 (高麗菜)", "青江菜", "空心菜 (蕹菜)"] if n in all_names]
        picked = st.multiselect(
            "選擇要比較的蔬菜（建議 2～4 樣最清晰）：",
            options=all_names,
            default=default_pick,
            key="ws14_pick_items",
        )
        if not picked:
            st.info("請至少選擇 1 樣蔬菜以繪製趨勢折線圖。")
            return

        plot_df = mk_df[mk_df["品名"].isin(picked)].copy()
        if plot_df.empty:
            st.warning("所選蔬菜在此市場近 14 天查無成交紀錄。")
            return

        daily_plot = (
            plot_df.groupby(["日期", "品名"], as_index=False)["平均價"]
            .mean()
            .sort_values("日期")
        )
        daily_plot["短日期"] = daily_plot["日期"].astype(str).str.slice(5, 10).str.replace("-", "/")
        trend_chart = (
            alt.Chart(daily_plot)
            .mark_line(point=alt.OverlayMarkDef(size=55), strokeWidth=2.6)
            .encode(
                x=alt.X("短日期:N", sort=None, axis=alt.Axis(labelAngle=0, title=None, grid=False)),
                y=alt.Y(
                    "平均價:Q",
                    title="平均批發價 (NT$/kg)",
                    scale=alt.Scale(zero=False),
                    axis=alt.Axis(gridDash=[4, 4], gridColor="#E2ECE5"),
                ),
                color=alt.Color(
                    "品名:N",
                    scale=alt.Scale(range=["#15803D", "#0284C7", "#D97706", "#7C3AED", "#DC2626", "#0D9488"]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=[
                    "日期:N",
                    "品名:N",
                    alt.Tooltip("平均價:Q", format=".1f", title="均價 (元/kg)"),
                ],
            )
            .properties(height=300)
            .configure_view(strokeWidth=0)
            .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569", titleColor="#475569")
            .configure_legend(labelFont="Noto Sans TC")
        )
        st.altair_chart(trend_chart, width="stretch")

        # 品項摘要指標卡（最多 4 張並排）
        show_list = picked[:4]
        cols = st.columns(len(show_list))
        for col, name in zip(cols, show_list):
            stat = calc_trend_summary(mk_df, name)
            if stat:
                col.metric(
                    name,
                    f"NT$ {stat['last_p']} /kg",
                    delta=f"{stat['pct']:+.1f}%（近 {stat['days_n']} 日）",
                    delta_color="inverse",
                )
                col.caption(f"區間 {stat['min_p']}～{stat['max_p']} 元")
            else:
                col.metric(name, "無資料")

        with st.expander("📋 檢視近 14 天明細表", expanded=False):
            show_cols = [c for c in ["日期", "品名", "作物類別", "市場名稱", "平均價", "交易量"] if c in plot_df.columns]
            st.dataframe(plot_df[show_cols].sort_values(["日期", "品名"], ascending=[False, True]), width="stretch", hide_index=True)


def build_weekly_basket_data(items, store_name, reports_df, budget, people, market_kw):
    """彙整當前門市 12 項品項、4 類產地天氣風險與近 14 天批發趨勢。"""
    categories = ["短期葉菜類", "高冷／包葉菜", "瓜果／水果類", "根莖／菇類（避險）"]
    weather_by_cat = {cat: get_weather_context_for_category(cat) for cat in categories}

    trend_df, _, is_real_trend = fetch_wholesale_14d_trend(14)
    mk_df, _ = select_trend_market(trend_df, market_kw)

    enriched = []
    for it in items:
        price_val, weight_kg, px_kg, ws_avg, ratio = calc_item_price_metrics(it, store_name, reports_df)
        if price_val <= 0:
            price_val = max(25, int(round(ws_avg * weight_kg * 2.4)))
        spec = find_staple_spec(it["name"])
        r_name = spec["report_name"] if spec else it["name"]
        t_stat = calc_trend_summary(mk_df, r_name)
        w_ctx = weather_by_cat.get(it["category"])
        surge = w_ctx["surge_pct"] if w_ctx else 0.0
        enriched.append({
            "name": it["name"],
            "report_name": r_name,
            "category": it["category"],
            "price": price_val,
            "weight_kg": weight_kg,
            "px_kg": px_kg,
            "ws_avg": ws_avg,
            "ratio": ratio,
            "is_real": it.get("is_real", False),
            "cert": it.get("cert", "一般生鮮"),
            "origin": it.get("origin", ""),
            "surge": surge,
            "risk_badge": w_ctx["risk_badge"] if w_ctx else "⚪ 無預報",
            "lag": w_ctx["lag"] if w_ctx else "",
            "trend_pct": t_stat["pct"] if (t_stat and is_real_trend) else None,
        })

    # 規則式智慧選籃（依風雨風險動態決定葉菜與避險配比，嚴守預算）
    high_risk_leafy = (weather_by_cat["短期葉菜類"] or {}).get("surge_pct", 0) >= 20
    roots = sorted([x for x in enriched if x["category"] == "根莖／菇類（避險）"], key=lambda x: (not x["is_real"], x["ratio"]))
    cabbages = sorted([x for x in enriched if x["category"] == "高冷／包葉菜"], key=lambda x: (not x["is_real"], x["ratio"]))
    leafies = sorted([x for x in enriched if x["category"] == "短期葉菜類"], key=lambda x: (not x["is_real"], x["ratio"]))
    fruits = sorted([x for x in enriched if x["category"] == "瓜果／水果類"], key=lambda x: (not x["is_real"], x["ratio"]))

    if high_risk_leafy:
        candidate_order = leafies[:1] + roots + cabbages + fruits + leafies[1:]
    else:
        candidate_order = leafies[:2] + cabbages[:2] + roots[:2] + fruits[:2] + leafies[2:] + cabbages[2:] + roots[2:] + fruits[2:]

    basket = []
    spent = 0
    for c in candidate_order:
        qty = 2 if (people >= 3 and c["category"] == "根莖／菇類（避險）" and spent + c["price"] * 2 <= budget) else 1
        cost = c["price"] * qty
        if spent + cost <= budget:
            basket.append({**c, "qty": qty, "subtotal": cost})
            spent += cost
        if len(basket) >= min(9, 5 + people):
            break

    return enriched, weather_by_cat, basket, spent


def generate_weekly_basket_html(api_key_input, store_name, market_kw, items, reports_df, budget, people, pref_text):
    """生成「一週買菜籃＋避險菜單」（Gemini 2.5 Flash 優先，無金鑰走規則備援）。"""
    enriched, weather_by_cat, basket, spent = build_weekly_basket_data(
        items, store_name, reports_df, budget, people, market_kw
    )
    effective_key = (api_key_input or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()

    weather_lines = []
    for cat, w in weather_by_cat.items():
        if w:
            weather_lines.append(
                f"- {cat}（產地：{w['area_short']}）：3日峰值雨量 {w['peak_3d']}mm / 陣風 {w['max_wind']}km/h，"
                f"預估漲幅 {w['surge_pct']:+.1f}%（{w['risk_badge']}，遞延：{w['lag']}）"
            )
    item_lines = []
    for x in enriched:
        tag = "門市實報" if x["is_real"] else "推估參考"
        t_txt = f"｜近14日{x['trend_pct']:+.1f}%" if x["trend_pct"] is not None else ""
        item_lines.append(
            f"- {x['name']}｜{x['category']}｜{x['price']}元({tag})｜批發{x['ws_avg']}元/kg({x['ratio']}倍){t_txt}｜{x['cert']}"
        )

    pref_line = pref_text.strip() if pref_text.strip() else "無特殊限制（一般家庭家常煮法）"
    prompt = (
        "你是台灣超市精打細算買菜與食安顧問，請用繁體中文條列回答（控制在 420 字內，語氣實用清晰）：\n"
        f"門市：{store_name}｜每週買菜預算：NT$ {budget}｜人數：{people} 人｜飲食/烹飪偏好：{pref_line}\n\n"
        "【4 大品類產地未來 7 天風雨漲價風險】\n" + "\n".join(weather_lines) + "\n\n"
        "【門市可買蔬果與價格（括號內為實報或推估）】\n" + "\n".join(item_lines) + "\n\n"
        "請輸出 4 個段落：\n"
        "1. 本週風險避險策略（指出哪些品類先漲要提早煮、哪些根莖菇類最穩適合囤）\n"
        "2. 建議買菜籃清單（只能從上述品項挑選，列出「品項 × 數量 = 小計」並確認總金額 <= NT$ " + str(budget) + "）\n"
        "3. 一週避險家常菜單（Day 1～Day 5 或 Day 1～Day 7，依耐放度排順序：葉菜先煮 → 包葉/瓜果 → 根莖菇類壓軸）\n"
        "4. 保存與食安提醒（結合政府認證與省錢技巧）"
    )

    err_banner = ""
    if effective_key:
        try:
            api_url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.5-flash:generateContent?key={effective_key}"
            )
            res = requests.post(
                api_url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=25,
            )
            res.raise_for_status()
            data = res.json()
            candidates = data.get("candidates") or []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts") or []
                ai_text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                if ai_text:
                    safe_ai = html.escape(ai_text).replace("\n", "<br>")
                    return (
                        f"<div class='ai-box'><b>🧺 Gemini AI 一週買菜籃＋避險菜單</b>"
                        f"<span class='src-tag src-real'>AI 生成</span>"
                        f"<span class='cat-pill'>預算 NT$ {budget}・{people} 人</span><br><br>"
                        f"{safe_ai}</div>"
                    )
            err_banner = "⚠️ Gemini 回傳內容為空，已切換為系統智慧避險菜單。"
        except Exception as e:
            safe_err = str(e).replace(effective_key, "***")
            err_banner = f"⚠️ Gemini API 呼叫失敗（{html.escape(safe_err[:80])}），已切換為系統智慧避險菜單。"

    # 規則式備援買菜籃＋避險菜單
    high_risk_cats = [c for c, w in weather_by_cat.items() if w and w["surge_pct"] >= 20]
    if high_risk_cats:
        strat_txt = (
            f"未來 7 天 <b>{'、'.join(html.escape(c) for c in high_risk_cats)}</b> 受風雨影響漲價風險偏高，"
            "建議葉菜類少量先買先吃，主力改壓在耐放的<b>根莖／菇類</b>與包葉菜。"
        )
    else:
        strat_txt = "近期各主要產地天氣相對平穩，可按均衡比例採買葉菜、包葉菜、瓜果與根莖菇類，並優先挑實報高 CP 值品項。"

    rows_html = "".join(
        f"<div class='basket-row'>"
        f"<span>{html.escape(b['name'])} × {b['qty']} "
        f"<span class='src-tag {'src-real' if b['is_real'] else 'src-demo'}'>{'實報' if b['is_real'] else '參考'}</span></span>"
        f"<b>NT$ {b['subtotal']}</b>"
        f"</div>"
        for b in basket
    )
    remain = max(0, budget - spent)
    names_leaf = [b["report_name"] for b in basket if b["category"] == "短期葉菜類"]
    names_cab = [b["report_name"] for b in basket if b["category"] == "高冷／包葉菜"]
    names_fru = [b["report_name"] for b in basket if b["category"] == "瓜果／水果類"]
    names_root = [b["report_name"] for b in basket if b["category"] == "根莖／菇類（避險）"]

    menu_lines = [
        f"<b>Day 1～2（搶鮮先煮）</b>：蒜炒{' / '.join(names_leaf) if names_leaf else '當季時蔬'}＋清爽湯品",
        f"<b>Day 3～4（耐放主力）</b>：清甜炒{' / '.join(names_cab) if names_cab else '高麗菜或花椰菜'}＋涼拌/拌炒{' / '.join(names_fru[:2]) if names_fru else '家常配菜'}",
        f"<b>Day 5～7（避險壓軸）</b>：{'、'.join(names_root) if names_root else '紅蘿蔔洋蔥'}燉煮鍋或家常咖哩（耐放最省錢）",
    ]
    tip_html = (
        f"<div style='color:#B45309;font-size:0.84rem;margin-bottom:8px;'>{err_banner}</div>"
        if err_banner
        else "<span style='color:#64748B;font-size:0.82rem;'>（左側填 Gemini Key 或設 GEMINI_API_KEY 可升級個人化生成式菜單）</span>"
    )
    return (
        f"<div class='ai-box'>"
        f"<b>🧺 系統智慧一週買菜籃＋避險菜單</b> {tip_html}<br><br>"
        f"<b>1. 本週風險避險策略</b>：{strat_txt}<br>"
        f"<b>2. 建議買菜籃清單</b>（預估合計 <b>NT$ {spent}</b> / 預算 NT$ {budget}，保留彈性 NT$ {remain}）"
        f"{rows_html}<br>"
        f"<b>3. 依耐放度排序的避險菜單</b>：<br>• " + "<br>• ".join(menu_lines) + "<br><br>"
        f"<b>4. 保存與食安提醒</b>：偏好註記「{html.escape(pref_line)}」；葉菜買回擦乾包廚房紙巾冷藏可多放 2～3 天，傍晚可留意全聯惜食貼紙再壓低菜籃成本。"
        f"</div>"
    )


def render_ai_advisor_panel(store_row, items, gemini_key):
    """整合單品快評與一週買菜籃＋避險菜單的統一 AI 顧問面板。"""
    st.markdown("#### 🤖 AI 買菜・食安與避險顧問")
    mode = st.radio(
        "選擇分析模式",
        ["🥬 單一品項快評", "🧺 一週買菜籃＋避險菜單"],
        horizontal=True,
        key="ai_mode_radio",
        label_visibility="collapsed",
    )

    if mode == "🥬 單一品項快評":
        pick_i = st.selectbox(
            "選擇要分析的門市品項：",
            options=range(len(items)),
            format_func=lambda i: f"{items[i]['name']}｜{items[i]['price_label']}",
            key="tab1_ai_pick",
        )
        sel = items[pick_i]
        price_val, weight_kg, px_kg, ws_avg, ratio = calc_item_price_metrics(
            sel, store_row["門市名稱"], st.session_state.retail_reports
        )
        w_ctx = get_weather_context_for_category(sel["category"])

        m1, m2, m3 = st.columns(3)
        m1.metric("換算每公斤售價", f"NT$ {px_kg}")
        m2.metric("鄰近批發均價", f"NT$ {ws_avg}")
        m3.metric("零售／批發倍數", f"{ratio} 倍")
        if w_ctx:
            st.markdown(
                f"<div class='ai-weather-pill'>🌦️ 產地天氣連動（{html.escape(w_ctx['area_short'])}）："
                f"{html.escape(w_ctx['risk_badge'])}（預估 {w_ctx['surge_pct']:+.1f}%）</div>",
                unsafe_allow_html=True,
            )

        if st.button("✨ 產生單品 AI 買菜與食安分析報告", type="primary", key="tab1_ai_btn", width="stretch"):
            with st.spinner("正在結合菜價、認證與產地天氣生成分析..."):
                st.session_state.last_single_ai_html = generate_ai_advice_html(
                    gemini_key,
                    store_row["門市名稱"],
                    sel["name"],
                    price_val,
                    sel["is_real"],
                    px_kg,
                    ws_avg,
                    ratio,
                    sel["cert"],
                    sel["origin"],
                    sel["farm"],
                    sel["trace_code"],
                    sel["note"],
                    w_ctx,
                )
        if st.session_state.get("last_single_ai_html"):
            st.markdown(st.session_state.last_single_ai_html, unsafe_allow_html=True)
    else:
        bc1, bc2 = st.columns(2)
        budget = bc1.number_input("本週買菜預算 (NT$)", min_value=200, max_value=5000, value=500, step=50, key="basket_budget")
        people = bc2.selectbox("用餐人數", [1, 2, 3, 4], index=1, format_func=lambda n: f"{n} 人份", key="basket_people")
        pref = st.text_input(
            "飲食／烹飪偏好（選填）",
            placeholder="例：不吃菇類、租屋只有電鍋、想多吃葉菜",
            key="basket_pref",
        )
        st.caption("自動結合：此門市 12 項品項價格 ＋ 近 14 天批發趨勢 ＋ 4 大品類產地風雨預警")
        if st.button("🧺 產生本週買菜籃＋避險菜單", type="primary", key="basket_gen_btn", width="stretch"):
            with st.spinner("正在比對 4 大產地風險與 14 日菜價並規劃菜單..."):
                st.session_state.last_basket_html = generate_weekly_basket_html(
                    gemini_key,
                    store_row["門市名稱"],
                    store_row.get("對應批發市場", "台北"),
                    items,
                    st.session_state.retail_reports,
                    int(budget),
                    int(people),
                    pref,
                )
        if st.session_state.get("last_basket_html"):
            st.markdown(st.session_state.last_basket_html, unsafe_allow_html=True)


# ==========================================
# 8. 雙核心分頁（A 方案：一站式整合＋天氣預測）
# ==========================================
tab1, tab2 = st.tabs([
    "🗺️ 生鮮選店・溯源與 AI 顧問",
    "⛈️ 天氣與漲價預測雷達",
])

# ---------- TAB 1: Google Maps 風格全台全聯地圖 ----------
with tab1:
    with st.container(border=True):
        s1, s2, s3, s4 = st.columns([2.3, 1.2, 0.75, 0.75], vertical_alignment="center")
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

        lat_val = pd.to_numeric(store_row.get("lat"), errors="coerce")
        lon_val = pd.to_numeric(store_row.get("lon"), errors="coerce")
        nav_html = ""
        if pd.notna(lat_val) and pd.notna(lon_val):
            gmaps_url = f"https://www.google.com/maps/search/?api=1&query={float(lat_val):.6f},{float(lon_val):.6f}"
            nav_html = (
                f"<a class='store-nav-link' href='{html.escape(gmaps_url, quote=True)}' "
                f"target='_blank' rel='noopener noreferrer'>🧭 Google 地圖導航</a>"
            )

        st.markdown(f"""
        <div class="store-header-card">
            <div class="store-title">🛒 {html.escape(str(store_row['門市名稱']))}</div>
            <div class="store-meta">
                📍 <b>門市位置</b>：{html.escape(str(store_row['地址']))}{nav_html}<br>
                🏛️ <b>行情對照</b>：{html.escape(str(store_row['縣市']))} ⇄ {html.escape(str(store_row['對應批發市場']))}批發市場<br>
                📦 <b>品項來源</b>：共 {len(items)} 項 ｜ 實報 {n_real} ・API 參考 {n_api} ・範例 {n_demo}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 分類篩選＋只看實報
        fc1, fc2 = st.columns([1.4, 1], vertical_alignment="center")
        cat_opts = ["全部分類"] + list(dict.fromkeys(it["category"] for it in STAPLE_ITEMS))
        picked_cat = fc1.selectbox("分類篩選", cat_opts, key="tab1_cat_filter", label_visibility="collapsed")
        only_real = fc2.checkbox("只看門市實報", value=False, key="tab1_only_real")

        view_items = items
        if picked_cat != "全部分類":
            view_items = [x for x in view_items if x["category"] == picked_cat]
        if only_real:
            view_items = [x for x in view_items if x["is_real"]]

        st.caption("ℹ️ 卡片已內嵌官方認證查核入口；標示「非即時批次」者為依區域配對之參考資料，實拍包裝後可用下方表單覆蓋。")

        with st.container(height=420):
            if not view_items:
                st.info("目前篩選條件下尚無品項，可切換回「全部分類」或取消勾選「只看門市實報」。")
            for item in view_items:
                price_cls = "price-real" if item["is_real"] else "price-est"
                src_cls = {"real": "src-real", "api": "src-api", "demo": "src-demo"}.get(item["source_type"], "src-demo")
                card_accent = {"real": "veggie-real", "api": "veggie-api", "demo": "veggie-demo"}.get(item["source_type"], "veggie-demo")
                portal = get_portal_for_cert(item["cert"])
                st.markdown(f"""
<div class="veggie-card {card_accent}">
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
    📊 <b>鄰近批發均價</b>：NT$ {item['ws_price']} / 公斤
  </div>
  <div class="veggie-foot">
    <span>📝 {html.escape(item['note'])}</span>
    <a class="tap-official-link" href="{html.escape(portal['url'], quote=True)}" target="_blank" rel="noopener noreferrer">↗ 前往{html.escape(portal['short'])}覆核</a>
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
                    help="參考：葉菜小包約 0.25、花椰菜約 0.45、大白菜約 0.9、高麗菜約 1.2",
                )
                r_cert = rc4.selectbox(
                    "包裝政府認證",
                    ["產銷履歷 (TAP)", "台灣有機農產品", "CAS 台灣優良農產品", "臺灣農產品生產追溯 (QR)", "一般生鮮"],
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
                        "更新時間": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }])
                    st.session_state.retail_reports = pd.concat([new_row, st.session_state.retail_reports], ignore_index=True)
                    st.session_state.retail_reports.to_csv(REPORTS_CSV_FILE, index=False, encoding="utf-8-sig")
                    st.success("已永久儲存並更新上方商品卡片！")
                    st.rerun()

    # ==========================================
    # 共用認證與實報 DataFrame（供下方快速查核＋AI 顧問＋統計儀表板共用）
    # ==========================================
    tap_view_df = tap_df.copy()
    for col, default_val in [
        ("產地縣市", "其他 / 未標示"),
        ("資料來源類型", "示範範例"),
        ("效期等級", "info"),
    ]:
        if col not in tap_view_df.columns:
            tap_view_df[col] = default_val

    reps_shared = st.session_state.retail_reports.copy() if "retail_reports" in st.session_state else pd.DataFrame()
    for c in ["產地縣市", "包裝追溯碼"]:
        if not reps_shared.empty and c not in reps_shared.columns:
            reps_shared[c] = ""

    st.markdown("")

    # ==========================================
    # 整合雙欄操作區：左 = AI 買菜與食安顧問（原 Tab 3）｜右 = 官方查核快速通道（精簡版 Tab 2）
    # ==========================================
    col_ai, col_quick = st.columns([1.25, 1.0], gap="large")
    with col_ai:
        with st.container(border=True):
            render_ai_advisor_panel(store_row, items, gemini_key)

    with col_quick:
        with st.container(border=True):
            st.markdown("#### 🔗 官方查核快速通道（免 QR Code）")
            sample_hint = next(
                (str(it["trace_code"]) for it in items if not str(it["trace_code"]).startswith("DEMO-") and str(it["trace_code"]) != "未填寫"),
                "115098210442",
            )
            st.caption("輸入追溯碼、關鍵字或貼上 http(s):// 查驗網址；先比對本地庫與實報，再直達官方覆核。")
            st.markdown(
                f"本門市可試輸：<span class='quick-hint-chip'>{html.escape(sample_hint)}</span>",
                unsafe_allow_html=True,
            )

            quick_input = st.text_input(
                "快速查核輸入",
                key="tab1_quick_input",
                placeholder="輸入追溯碼、菜名（例：115098210442、高麗菜）或貼上 https://... 網址",
                label_visibility="collapsed",
            )
            portal_key = st.selectbox(
                "選擇官方查驗系統",
                list(OFFICIAL_PORTALS.keys()),
                key="tab1_portal_pick",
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
                            st.warning(f"偵測到外部網域（`{host}`），非 `.gov.tw` / `.org.tw`，開啟前請確認包裝來源。")
                        st.link_button("↗ 在新分頁開啟貼上的查驗網址", safe_url, type="primary", width="stretch")
                    else:
                        st.error("網址格式不正確，請確認是否為完整的 http:// 或 https:// 網址。")
                else:
                    raw_q_norm = raw_q.replace("臺", "台")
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

                    rep_hits = pd.DataFrame()
                    if not reps_shared.empty:
                        r_cols = [c for c in ["包裝追溯碼", "蔬菜名稱", "門市名稱", "產地縣市"] if c in reps_shared.columns]
                        r_blob = (
                            reps_shared[r_cols]
                            .fillna("")
                            .astype(str)
                            .agg(" ".join, axis=1)
                            .str.replace("臺", "台", regex=False)
                        )
                        rep_hits = reps_shared[r_blob.str.contains(raw_q_norm, case=False, na=False, regex=False)]

                    if not tap_hits.empty or not rep_hits.empty:
                        st.success(f"本地比對完成（{match_note}）：認證庫 **{len(tap_hits)}** 筆 ｜ 實報 **{len(rep_hits)}** 筆")
                        for _, hr in tap_hits.head(2).iterrows():
                            h_portal = get_portal_for_cert(hr["政府認證標章"])
                            h_src = str(hr.get("資料來源類型", "示範範例"))
                            h_src_cls = "src-demo" if h_src == "示範範例" else "src-api"
                            st.markdown(
                                f"<div class='quick-result-card'>"
                                f"<b>🥬 {html.escape(str(hr['產品名稱']))}</b> {cert_badge_html(hr['政府認證標章'])}"
                                f"<span class='src-tag {h_src_cls}'>{html.escape(h_src)}</span><br>"
                                f"📍 {html.escape(str(hr['產地']))} ｜ 🚜 {html.escape(str(hr['生產者/農場']))}<br>"
                                f"🔢 <code class='tap-code'>{html.escape(str(hr['追溯碼']))}</code> ｜ "
                                f"狀態：{html.escape(str(hr['效期狀態']))}"
                                f"<a class='tap-official-link' href='{html.escape(h_portal['url'], quote=True)}' target='_blank' rel='noopener noreferrer'>↗ {html.escape(h_portal['short'])}</a>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                        for _, rr in rep_hits.head(1).iterrows():
                            r_trace = str(rr.get("包裝追溯碼", "")).strip() or "未填寫"
                            r_origin = str(rr.get("產地縣市", "")).strip() or "未填寫"
                            st.markdown(
                                f"<div class='quick-result-card'>"
                                f"<b>🛒 {html.escape(str(rr['門市名稱']))} — {html.escape(str(rr['蔬菜名稱']))}</b>"
                                f"<span class='src-tag src-real'>門市實報</span><br>"
                                f"📍 {html.escape(r_origin)} ｜ 🔢 <code class='tap-code'>{html.escape(r_trace)}</code> ｜ "
                                f"NT$ {html.escape(str(rr.get('全聯售價(元/包或顆)', '-')))}"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                        first_code = str(tap_hits.iloc[0]["追溯碼"]) if not tap_hits.empty else raw_q
                        target_portal = get_portal_for_cert(tap_hits.iloc[0]["政府認證標章"]) if not tap_hits.empty else selected_portal
                        st.caption("點右側圖示一鍵複製追溯碼，再到官網貼上覆核：")
                        st.code(first_code, language=None)
                        st.link_button(
                            f"↗ 前往{target_portal['short']}覆核",
                            target_portal["url"],
                            type="primary",
                            width="stretch",
                        )
                    else:
                        st.info(f"本地資料查無「**{raw_q}**」，請複製代碼前往官方系統查驗：")
                        st.code(raw_q, language=None)
                        st.link_button(
                            f"↗ 前往 {selected_portal['short']}",
                            selected_portal["url"],
                            type="primary",
                            width="stretch",
                        )
                        st.caption(f"💡 {selected_portal['tip']}")
            else:
                st.caption("直接開啟各政府官方查驗網站：")
                p_items = list(OFFICIAL_PORTALS.values())
                row1 = st.columns(3)
                for c_box, p_info in zip(row1, p_items[:3]):
                    c_box.link_button(f"↗ {p_info['short']}", p_info["url"], width="stretch")
                if len(p_items) > 3:
                    row2 = st.columns(len(p_items[3:]))
                    for c_box, p_info in zip(row2, p_items[3:]):
                        c_box.link_button(f"↗ {p_info['short']}", p_info["url"], width="stretch")
                st.caption("💡 多數政府網站不支援網址直帶追溯碼，建議輸入後用「一鍵複製＋直達按鈕」查詢最穩。")

    st.markdown("")
    render_wholesale_trend_panel(store_row)

    # ==========================================
    # 底部摺疊區：完整政府認證資料庫與統計儀表板（原 Tab 2 下半部）
    # ==========================================
    with st.expander("📊 展開完整政府認證資料庫與統計儀表板（KPI / 篩選 / 圖表 / 匯出 CSV）", expanded=False):
        h_col, r_col = st.columns([4.2, 1], vertical_alignment="center")
        h_col.caption(f"資料來源狀態：{tap_src}")
        if r_col.button("🔄 重整認證資料", key="tab2_reload_btn", width="stretch"):
            fetch_tap_certifications.clear()
            st.rerun()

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

        if not reps_shared.empty:
            real_trace_cnt = int(reps_shared["包裝追溯碼"].fillna("").astype(str).str.strip().ne("").sum())
            real_origin_cnt = int(reps_shared["產地縣市"].fillna("").astype(str).str.strip().ne("").sum())
        else:
            real_trace_cnt, real_origin_cnt = 0, 0

        tk1, tk2, tk3, tk4 = st.columns(4)
        tk1.metric("總收錄認證筆數", f"{len(tap_view_df):,} 筆", delta=f"官方 {official_cnt} ・範例 {demo_cnt}")
        tk2.metric("涵蓋產地縣市", f"{valid_county_cnt} 縣市", delta="政府認證庫統計")
        tk3.metric("第三方驗證機構", f"{valid_org_cnt} 家", delta="不含未標示項目")
        tk4.metric("門市實報紀錄", f"{len(reps_shared)} 筆", delta=f"含追溯碼 {real_trace_cnt} ・含產地 {real_origin_cnt}")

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

        q_col, btn_col = st.columns([4.2, 1], vertical_alignment="center")
        search_q = q_col.text_input(
            "篩選認證資料庫",
            key="tab2_search",
            placeholder="🔍 篩選蔬菜名稱、產地、農場、驗證機構或追溯碼（例：高麗菜、雲林、有機）",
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
            st.markdown("##### 📊 主要產地縣市分布（Top 8）")
            if not filtered_tap.empty:
                county_cnt = (
                filtered_tap["產地縣市"].astype(str).value_counts().head(8)
                .rename_axis("項目").reset_index(name="筆數")
                )
                c_chart = (
                alt.Chart(county_cnt)
                .mark_bar(color="#15803D", cornerRadiusEnd=5)
                .encode(
                    y=alt.Y("項目:N", sort="-x", axis=alt.Axis(title=None, labelLimit=140)),
                    x=alt.X("筆數:Q", title="筆數", axis=alt.Axis(gridDash=[4, 4], gridColor="#E2ECE5")),
                    tooltip=["項目:N", "筆數:Q"],
                )
                .properties(height=270)
                .configure_view(strokeWidth=0)
                .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569")
                )
                st.altair_chart(c_chart, width="stretch")
            else:
                st.info("目前篩選條件無資料可繪圖。")
        with ch2:
            ch_head, ch_mode = st.columns([1.3, 1], vertical_alignment="center")
            ch_head.markdown("##### 🏛️ 認證與機構分布")
            chart_dim = ch_mode.radio(
                "統計維度",
                ["認證標章", "驗證機構"],
                horizontal=True,
                key="tab2_chart_dim",
                label_visibility="collapsed",
            )
            if not filtered_tap.empty:
                dim_col = "政府認證標章" if chart_dim == "認證標章" else chart_dim
                dim_cnt = (
                    filtered_tap[dim_col].astype(str).value_counts().head(8)
                    .rename_axis("項目").reset_index(name="筆數")
                )
                d_chart = (
                    alt.Chart(dim_cnt)
                    .mark_bar(color="#005BAC", cornerRadiusEnd=5)
                    .encode(
                        y=alt.Y("項目:N", sort="-x", axis=alt.Axis(title=None, labelLimit=180)),
                        x=alt.X("筆數:Q", title="筆數", axis=alt.Axis(gridDash=[4, 4], gridColor="#E2ECE5")),
                        tooltip=["項目:N", "筆數:Q"],
                    )
                    .properties(height=270)
                    .configure_view(strokeWidth=0)
                    .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569")
                )
                st.altair_chart(d_chart, width="stretch")
            else:
                st.info("目前篩選條件無資料可繪圖。")

        ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([2.2, 1.4, 0.9, 1], vertical_alignment="center")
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

        st.markdown("##### 🛒 門市實報包裝溯源紀錄")
        if reps_shared.empty:
            st.info("目前尚無門市實報紀錄，請先在上方選店並透過回報表單建檔。")
        else:
            show_rep_cols = [
                c for c in ["門市名稱", "蔬菜名稱", "標示認證", "產地縣市", "包裝追溯碼", "全聯售價(元/包或顆)", "回報備註", "更新時間"]
                if c in reps_shared.columns
            ]
            st.dataframe(reps_shared[show_rep_cols], width="stretch", hide_index=True)

# ---------- TAB 2: 天氣與漲價預測雷達（原 Tab 4） ----------
with tab2:
    st.markdown(
        """
        <div class="tab-section-banner">
            <h3>⛈️ 產地天氣預報 × 近幾年相似風雨漲價預測</h3>
            <p>整合 Open-Meteo 7 日預報與歷史颱風／豪雨事件權重比對，掌握菜價遞延波動與避險採買節奏</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        tc1, tc2 = st.columns([1.4, 1], vertical_alignment="center")
        area_name = tc1.selectbox("📍 選擇要監測的台灣農產主產地：", list(PRODUCTION_AREAS.keys()))
        sim_mode = tc2.toggle("🧪 開啟颱風／豪雨情境模擬模式（簡報 Demo 專用）", value=False)
    area_info = PRODUCTION_AREAS[area_name]

    forecast_df, fc_src = fetch_area_forecast(area_info["lat"], area_info["lon"])
    hist_events_df, hist_src = fetch_historical_weather_events(area_info["lat"], area_info["lon"])
    real_peak_3d = round(float(forecast_df["日雨量(mm)"].rolling(3, min_periods=1).sum().max()), 1)
    real_max_wind = round(float(forecast_df["最大陣風(km/h)"].max()), 1)

    max_hist_rain = float(hist_events_df["歷史3日雨量(mm)"].max())
    max_hist_wind = float(hist_events_df["歷史最大陣風(km/h)"].max())
    if sim_mode:
        sc1, sc2 = st.columns(2)
        target_rain = sc1.slider("模擬產地 3 日累積雨量 (mm)", 0.0, 800.0, 185.0, 10.0)
        target_wind = sc2.slider("模擬產地最大陣風風速 (km/h)", 10.0, 180.0, 78.0, 2.0)
        over_limits = []
        if target_rain > max_hist_rain:
            over_limits.append(f"雨量 > {max_hist_rain:.1f} mm")
        if target_wind > max_hist_wind:
            over_limits.append(f"陣風 > {max_hist_wind:.1f} km/h")
        if over_limits:
            st.warning(
                f"⚠️ 模擬條件已超過歷史事件最高紀錄（{'、'.join(over_limits)}）："
                "相似度會隨距離拉開而下降，加權平均漲幅僅反映歷史事件範圍，實際極端災損可能更高。"
            )
    else:
            target_rain, target_wind = real_peak_3d, real_max_wind

    st.caption(f"氣象資料來源：{fc_src} ｜ {hist_src}")
    top3_events, pred_df = predict_surge_by_similarity(target_rain, target_wind, hist_events_df)
    max_surge = pred_df["預估批發漲幅(%)"].max()
    status = "🔴 高度漲價風險" if max_surge >= 25 else ("🟡 中度留意" if max_surge >= 12 else "🟢 價格平穩")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("評估 3 日累積雨量", f"{target_rain} mm", delta="模擬情境" if sim_mode else "即時預報")
    m2.metric("評估最大陣風", f"{target_wind} km/h")
    m3.metric("整體菜價預警", status)
    m4.metric("最相似歷史事件", f"{top3_events.iloc[0]['風雨相似度(%)']}%", delta=top3_events.iloc[0]["事件名稱"])
    if max_surge >= 25:
        strip_cls, fill_color = "risk-strip-high", "#DC2626"
        strip_tip = "高漲價風險：建議葉菜少量先買先吃，改以根莖／菇類作為避險主力。"
    elif max_surge >= 12:
        strip_cls, fill_color = "risk-strip-mid", "#D97706"
        strip_tip = "中度波動留意：雨後 2～7 天可能小幅上漲，可趁目前價格平穩分批採買。"
    else:
        strip_cls, fill_color = "risk-strip-low", "#16A34A"
        strip_tip = "短期菜價平穩：按家庭日常需求採買即可，並優先留意門市實報與惜食優惠。"

    bar_pct = max(4, min(100, int(round(max(0.0, float(max_surge)) * 2))))
    top_ev_name = html.escape(str(top3_events.iloc[0]["事件名稱"]))
    top_ev_sim = top3_events.iloc[0]["風雨相似度(%)"]
    area_short = html.escape(str(area_name).split("（")[0])
    mode_label = "模擬情境" if sim_mode else "未來 7 天預報"

    st.markdown(
        f"<div class='risk-strip {strip_cls}'>"
        f"<div class='risk-strip-head'>"
        f"<span>{status}｜{area_short}（{mode_label}）</span>"
        f"<span>最高預估漲幅 {max_surge:+.1f}%</span>"
        f"</div>"
        f"<div class='risk-track'><div class='risk-fill' style='width:{bar_pct}%; background:{fill_color};'></div></div>"
        f"<div class='risk-meta'>{strip_tip}（最相似：{top_ev_name}，相似度 {top_ev_sim}%）</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.markdown("")


    c1, c2 = st.columns([1, 1.2], gap="large")
    with c1:
        with st.container(border=True):
            st.markdown("#### 🌧️ 產地未來 7 天氣象預報")
            fc_plot = forecast_df.copy()
            # 轉成 MM/DD 並維持 sort=None，跨年時日期順序也不會亂掉
            fc_plot["短日期"] = fc_plot["日期"].astype(str).str.slice(5, 10).str.replace("-", "/")
            fc_long = fc_plot.melt(
                id_vars=["日期", "短日期"],
                value_vars=["日雨量(mm)", "最大陣風(km/h)"],
                var_name="指標",
                value_name="數值",
            )
            fc_chart = (
                alt.Chart(fc_long)
                .mark_bar(cornerRadiusEnd=3)
                .encode(
                    x=alt.X("短日期:N", sort=None, axis=alt.Axis(labelAngle=0, title=None)),
                    xOffset=alt.XOffset("指標:N"),
                    y=alt.Y("數值:Q", title=None),
                    color=alt.Color(
                        "指標:N",
                        scale=alt.Scale(
                            domain=["日雨量(mm)", "最大陣風(km/h)"],
                            range=["#0284C7", "#10B981"],
                        ),
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=["日期:N", "指標:N", alt.Tooltip("數值:Q", format=".1f")],
                )
                .properties(height=280)
                .configure_view(strokeWidth=0)
                .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569", gridDash=[4, 4], gridColor="#E2ECE5")
                .configure_legend(labelFont="Noto Sans TC")
            )
            st.altair_chart(fc_chart, width="stretch")

    with c2:
        with st.container(border=True):
            st.markdown("#### 📈 各類蔬果預估批發漲幅 (%)")
            pred_plot = pred_df.copy()
        pred_plot["漲幅標籤"] = pred_plot["預估批發漲幅(%)"].apply(lambda v: f"{float(v):+.1f}%")

        pred_bars = (
            alt.Chart(pred_plot)
            .mark_bar(cornerRadiusEnd=4)
            .encode(
                y=alt.Y("作物類別:N", sort=None, axis=alt.Axis(title=None, labelLimit=180)),
                x=alt.X(
                    "預估批發漲幅(%):Q",
                    title="預估批發漲幅 (%)",
                    axis=alt.Axis(gridDash=[4, 4], gridColor="#E2ECE5"),
                ),
                color=alt.Color(
                    "風險燈號:N",
                    scale=alt.Scale(
                        domain=["🔴 高漲價風險", "🟡 中度留意", "🟢 價格平穩"],
                        range=["#DC2626", "#D97706", "#15803D"],
                ),
                    legend=alt.Legend(orient="top", title=None),
             ),
                tooltip=[
                    "作物類別:N",
                    "代表品項:N",
                    alt.Tooltip("預估批發漲幅(%):Q", format=".1f"),
                    "風險燈號:N",
                    "遞延時間:N",
                ],
            )
        )
        pred_labels = (
            alt.Chart(pred_plot)
            .mark_text(align="left", baseline="middle", dx=6, fontSize=12, fontWeight="bold", color="#1E293B")
            .encode(
                y=alt.Y("作物類別:N", sort=None),
                x=alt.X("預估批發漲幅(%):Q"),
                text="漲幅標籤:N",
            )
        )
        pred_chart = (
            (pred_bars + pred_labels)
            .properties(height=280)
            .configure_view(strokeWidth=0)
            .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569")
            .configure_legend(labelFont="Noto Sans TC")
            )
        st.altair_chart(pred_chart, width="stretch")

    # 兩張明細表拉到雙欄下方改全寬，欄位文字保持橫排不擠壓
    st.markdown("")
    with st.container(border=True):
        st.markdown("#### 🥬 漲價風險與遞延效應預測明細")
        st.dataframe(pred_df, width="stretch", hide_index=True)

    with st.container(border=True):
        st.markdown("#### 🔎 比對依據：近幾年風雨最相似的 Top 3 歷史事件")
        show_top3_cols = [
            "事件名稱", "start", "end", "歷史3日雨量(mm)", "歷史最大陣風(km/h)",
            "風雨相似度(%)", "leafy_surge", "cabbage_surge", "fruit_surge", "root_surge", "價格資料來源",
        ]
        valid_top3_cols = [c for c in show_top3_cols if c in top3_events.columns]
        st.dataframe(
            top3_events[valid_top3_cols].rename(
                columns={
                    "start": "起始日",
                    "end": "結束日",
                    "leafy_surge": "葉菜漲幅(%)",
                    "cabbage_surge": "包葉漲幅(%)",
                    "fruit_surge": "水果漲幅(%)",
                    "root_surge": "根莖菇(%)",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.caption("註：若事件起訖區間超過 3 天（如 2026 南台灣豪雨），「歷史3日雨量(mm)」統一取該區間內最高連續 3 日滾動總雨量，與預報口徑一致。")

    # 歷史颱風真實菜價實證專區
    st.markdown("")
    with st.container(border=True):
        emp_cnt = int(hist_events_df["價格資料來源"].astype(str).str.contains("實證", na=False).sum()) if "價格資料來源" in hist_events_df.columns else 0
        st.markdown("#### 🧪 歷史颱風／豪雨真實菜價實證（跨 API 驗證）")
        if emp_cnt > 0:
            st.success(f"目前已有 **{emp_cnt} / {len(hist_events_df)} 個歷史事件** 載入農業部真實批發價實證（基準期：災前 10 天加權均價；災後窗口：蔬菜 +1～+10 天、水果 +14～+30 天高點）。")
        else:
            st.info("目前尚未載入 `typhoon_price_impact_cache.csv`，暫時使用內建參考基準漲幅。執行 `get_moa_caches.py` 並上傳 CSV 即可切換為真實菜價實證。")

        hist_long = (
            hist_events_df[["事件名稱", "leafy_surge", "cabbage_surge", "fruit_surge", "root_surge"]]
            .rename(
                columns={
                    "leafy_surge": "短期葉菜類(%)",
                    "cabbage_surge": "高冷／包葉菜(%)",
                    "fruit_surge": "瓜果／水果類(%)",
                    "root_surge": "根莖／菇類(%)",
                }
            )
            .melt(id_vars="事件名稱", var_name="作物類別", value_name="漲幅(%)")
        )
        hist_chart = (
            alt.Chart(hist_long)
            .mark_bar(cornerRadiusEnd=2)
            .encode(
                y=alt.Y("事件名稱:N", sort=None, axis=alt.Axis(title=None, labelLimit=240)),
                yOffset=alt.YOffset("作物類別:N"),
                x=alt.X("漲幅(%):Q", title="批發漲幅 (%)"),
                color=alt.Color(
                    "作物類別:N",
                    scale=alt.Scale(range=["#16A34A", "#0284C7", "#F59E0B", "#64748B"]),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=["事件名稱:N", "作物類別:N", alt.Tooltip("漲幅(%):Q", format=".1f")],
            )
            .properties(height=max(380, len(hist_events_df) * 65))
            .configure_view(strokeWidth=0)
            .configure_axis(labelFont="Noto Sans TC", titleFont="Noto Sans TC", labelColor="#475569", gridDash=[4, 4], gridColor="#E2ECE5")
            .configure_legend(labelFont="Noto Sans TC")
        )
        st.altair_chart(hist_chart, width="stretch")

        with st.expander("📋 檢視各事件「災前基準均價 → 災後高點價」明細", expanded=False):
            raw_emp = load_typhoon_price_impact()
            if not raw_emp.empty:
                st.dataframe(raw_emp, width="stretch", hide_index=True)
            else:
                st.caption("尚未偵測到 `typhoon_price_impact_cache.csv`，跑完離線腳本後此處會顯示基準價、高點價、峰值日期與有效天數。")
# ==========================================
# 全站頁尾
# ==========================================
st.markdown(
    "<div class='app-footer'>"
    "<b>🥬 全台全聯生鮮地圖・溯源與菜價雷達</b><br>"
    "資料來源：農業部開放資料（即時批發行情 / 產銷履歷 API）、Open-Meteo 氣象預報與歷史 Archive API、全聯門市公開快取與社群門市實報 CSV<br>"
    "※ 系統顯示之參考售價、區域配對產地與風雨漲幅預估僅供採買參考，實際售價與產品批次請以全聯門市架上標示及各政府官方平台公告為準。"
    "</div>",
    unsafe_allow_html=True,
)