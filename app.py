"""
Streamlit dashboard for Dynamic Pricing Calculator.
Premium dark-themed UI with glassmorphism, modern charts, and micro-animations.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import requests
import logging

from database import PricingDatabase

logger = logging.getLogger(__name__)

# ============================================================================
# PAGE CONFIG & THEME
# ============================================================================

st.set_page_config(
    page_title="Dynamic Pricing Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================================
# PREMIUM DARK THEME CSS
# ============================================================================

st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>
    /* ===== ROOT VARIABLES ===== */
    :root {
        --bg-primary: #0a0e1a;
        --bg-secondary: #111827;
        --bg-card: rgba(17, 24, 39, 0.7);
        --bg-card-hover: rgba(31, 41, 55, 0.8);
        --border-color: rgba(99, 102, 241, 0.15);
        --border-glow: rgba(99, 102, 241, 0.3);
        --text-primary: #f1f5f9;
        --text-secondary: #94a3b8;
        --text-muted: #64748b;
        --accent-primary: #6366f1;
        --accent-blue: #3b82f6;
        --accent-emerald: #10b981;
        --accent-amber: #f59e0b;
        --accent-rose: #f43f5e;
        --accent-purple: #a855f7;
        --gradient-primary: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%);
        --gradient-success: linear-gradient(135deg, #10b981 0%, #34d399 100%);
        --gradient-warning: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
        --gradient-danger: linear-gradient(135deg, #f43f5e 0%, #fb7185 100%);
        --glass-bg: rgba(17, 24, 39, 0.6);
        --glass-border: rgba(99, 102, 241, 0.12);
    }

    /* ===== GLOBAL OVERRIDES ===== */
    .stApp, [data-testid="stAppViewContainer"], .main .block-container {
        background: var(--bg-primary) !important;
        color: var(--text-primary) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    .main .block-container {
        padding-top: 1.5rem !important;
        max-width: 1400px !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    [data-testid="stSidebar"] {
        background: var(--bg-secondary) !important;
    }

    /* ===== ANIMATIONS ===== */
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }

    @keyframes pulse-glow {
        0%, 100% { box-shadow: 0 0 5px rgba(99, 102, 241, 0.2); }
        50% { box-shadow: 0 0 20px rgba(99, 102, 241, 0.4), 0 0 40px rgba(99, 102, 241, 0.1); }
    }

    @keyframes live-pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50% { opacity: 0.6; transform: scale(1.3); }
    }

    @keyframes gradient-shift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }

    /* ===== HEADER ===== */
    .dashboard-header {
        background: linear-gradient(135deg, rgba(99,102,241,0.08) 0%, rgba(139,92,246,0.08) 50%, rgba(168,85,247,0.05) 100%);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        padding: 28px 36px;
        margin-bottom: 24px;
        backdrop-filter: blur(20px);
        animation: fadeInUp 0.6s ease-out;
        position: relative;
        overflow: hidden;
    }

    .dashboard-header::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: var(--gradient-primary);
        background-size: 200% 100%;
        animation: gradient-shift 3s ease infinite;
    }

    .header-content {
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .header-left {
        display: flex;
        align-items: center;
        gap: 16px;
    }

    .header-icon {
        font-size: 2.4rem;
        filter: drop-shadow(0 0 12px rgba(99, 102, 241, 0.5));
    }

    .header-title {
        font-size: 1.9rem;
        font-weight: 800;
        background: linear-gradient(135deg, #e0e7ff 0%, #c7d2fe 40%, #a5b4fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        letter-spacing: -0.5px;
        margin: 0;
        line-height: 1.2;
    }

    .header-subtitle {
        color: var(--text-secondary);
        font-size: 0.85rem;
        font-weight: 400;
        margin-top: 2px;
    }

    .header-right {
        display: flex;
        align-items: center;
        gap: 8px;
        color: var(--accent-emerald);
        font-size: 0.8rem;
        font-weight: 500;
    }

    .live-dot {
        width: 8px; height: 8px;
        border-radius: 50%;
        background: var(--accent-emerald);
        animation: live-pulse 2s ease-in-out infinite;
    }

    /* ===== TABS ===== */
    .stTabs [data-baseweb="tab-list"] {
        background: var(--bg-secondary) !important;
        border-radius: 12px;
        padding: 4px;
        gap: 4px;
        border: 1px solid var(--border-color);
    }

    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: var(--text-secondary) !important;
        border-radius: 8px !important;
        font-weight: 500;
        font-size: 0.85rem;
        padding: 8px 20px !important;
        transition: all 0.25s ease;
    }

    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(99, 102, 241, 0.08) !important;
        color: var(--text-primary) !important;
    }

    .stTabs [aria-selected="true"] {
        background: rgba(99, 102, 241, 0.15) !important;
        color: var(--accent-primary) !important;
        font-weight: 600;
        box-shadow: 0 0 12px rgba(99, 102, 241, 0.1);
    }

    .stTabs [data-baseweb="tab-highlight"] {
        background-color: var(--accent-primary) !important;
        height: 2px !important;
        border-radius: 1px;
    }

    .stTabs [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* ===== METRIC CARDS ===== */
    [data-testid="stMetric"] {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 12px !important;
        padding: 20px !important;
        backdrop-filter: blur(12px) !important;
        transition: all 0.3s ease;
        animation: fadeInUp 0.5s ease-out;
    }

    [data-testid="stMetric"]:hover {
        border-color: var(--border-glow) !important;
        transform: translateY(-2px);
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.1);
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-weight: 500 !important;
        font-size: 0.82rem !important;
    }

    [data-testid="stMetricLabel"] p {
        color: var(--text-secondary) !important;
    }

    [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-weight: 700 !important;
        font-size: 1.8rem !important;
    }

    [data-testid="stMetricDelta"] {
        font-weight: 500 !important;
    }

    /* ===== GLASS CARD ===== */
    .glass-card {
        background: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        padding: 24px;
        backdrop-filter: blur(16px);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        animation: fadeInUp 0.5s ease-out;
        position: relative;
        overflow: hidden;
    }

    .glass-card:hover {
        border-color: var(--border-glow);
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.08);
        transform: translateY(-1px);
    }

    .glass-card::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        border-radius: 16px 16px 0 0;
    }

    .glass-card.accent-indigo::before { background: var(--gradient-primary); }
    .glass-card.accent-emerald::before { background: var(--gradient-success); }
    .glass-card.accent-amber::before { background: var(--gradient-warning); }
    .glass-card.accent-rose::before { background: var(--gradient-danger); }

    .card-title {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--text-secondary);
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 8px;
    }

    .card-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: var(--text-primary);
        line-height: 1.1;
        margin-bottom: 4px;
    }

    .card-delta {
        font-size: 0.78rem;
        font-weight: 500;
    }

    .card-delta.positive { color: var(--accent-emerald); }
    .card-delta.warning { color: var(--accent-amber); }
    .card-delta.danger { color: var(--accent-rose); }

    /* ===== DECISION CARD ===== */
    .decision-card {
        background: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: 14px;
        padding: 24px;
        margin-bottom: 14px;
        backdrop-filter: blur(12px);
        transition: all 0.3s ease;
        animation: fadeInUp 0.5s ease-out;
    }

    .decision-card:hover {
        border-color: var(--border-glow);
        box-shadow: 0 4px 24px rgba(99, 102, 241, 0.08);
    }

    .product-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 4px;
    }

    .product-id {
        font-size: 0.75rem;
        color: var(--text-muted);
        font-weight: 500;
    }

    .price-flow {
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 16px 0;
        flex-wrap: wrap;
    }

    .price-tag {
        background: rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.15);
        border-radius: 10px;
        padding: 10px 16px;
        text-align: center;
        min-width: 100px;
    }

    .price-tag.cost { border-color: rgba(148, 163, 184, 0.2); background: rgba(148, 163, 184, 0.06); }
    .price-tag.suggested { border-color: rgba(59, 130, 246, 0.25); background: rgba(59, 130, 246, 0.08); }
    .price-tag.final { border-color: rgba(16, 185, 129, 0.25); background: rgba(16, 185, 129, 0.08); }

    .price-label {
        font-size: 0.65rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: var(--text-muted);
        margin-bottom: 2px;
    }

    .price-value {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--text-primary);
    }

    .price-arrow {
        color: var(--text-muted);
        font-size: 1.1rem;
    }

    /* ===== STATUS BADGE ===== */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.3px;
    }

    .status-badge.approved {
        background: rgba(16, 185, 129, 0.12);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }
    .status-badge.escalated {
        background: rgba(245, 158, 11, 0.12);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.2);
    }
    .status-badge.failed, .status-badge.rejected {
        background: rgba(244, 63, 94, 0.12);
        color: #fb7185;
        border: 1px solid rgba(244, 63, 94, 0.2);
    }

    /* ===== RISK INDICATOR ===== */
    .risk-indicator {
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .risk-bar-bg {
        flex-grow: 1;
        height: 6px;
        background: rgba(148, 163, 184, 0.1);
        border-radius: 3px;
        overflow: hidden;
    }

    .risk-bar-fill {
        height: 100%;
        border-radius: 3px;
        transition: width 0.6s ease;
    }

    .risk-bar-fill.low { background: var(--gradient-success); }
    .risk-bar-fill.medium { background: var(--gradient-warning); }
    .risk-bar-fill.high { background: var(--gradient-danger); }

    .decision-meta {
        display: flex;
        align-items: center;
        gap: 16px;
        flex-wrap: wrap;
        margin-top: 12px;
    }

    .meta-item {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 0.78rem;
        color: var(--text-secondary);
    }

    /* ===== SECTION TITLE ===== */
    .section-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .section-title .icon {
        font-size: 1.2rem;
    }

    /* ===== DATAFRAME ===== */
    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        border: 1px solid var(--glass-border);
    }

    .stDataFrame [data-testid="stDataFrameResizable"] {
        background: var(--bg-secondary) !important;
    }

    /* ===== BUTTONS ===== */
    .stButton > button {
        background: var(--gradient-primary) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 10px 24px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 16px rgba(99, 102, 241, 0.25) !important;
    }

    .stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 24px rgba(99, 102, 241, 0.35) !important;
    }

    .stButton > button:active {
        transform: translateY(0) !important;
    }

    /* ===== INPUTS ===== */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div {
        background: var(--bg-secondary) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 10px !important;
        font-family: 'Inter', sans-serif !important;
        transition: border-color 0.25s ease !important;
    }

    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.15) !important;
    }

    .stTextInput label, .stNumberInput label, .stTextArea label, .stSelectbox label, .stSlider label {
        color: var(--text-secondary) !important;
        font-weight: 500 !important;
    }

    /* ===== CONTAINERS / EXPANDERS ===== */
    [data-testid="stExpander"] {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 12px !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] > div:has(> [data-testid="stVerticalBlock"]) > div[style*="border"] {
        background: var(--glass-bg) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: 12px !important;
    }

    /* ===== SLIDER ===== */
    .stSlider [data-baseweb="slider"] [role="slider"] {
        background: var(--accent-primary) !important;
    }

    /* ===== DIVIDER ===== */
    [data-testid="stHorizontalBlock"] + hr, hr {
        border-color: rgba(99, 102, 241, 0.08) !important;
        margin: 24px 0 !important;
    }

    /* ===== ALERTS ===== */
    .stAlert, [data-testid="stAlert"] {
        border-radius: 10px !important;
    }

    /* ===== PRODUCT CARD ===== */
    .product-card {
        background: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: 12px;
        padding: 18px 22px;
        margin-bottom: 10px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
        transition: all 0.3s ease;
        flex-wrap: wrap;
    }

    .product-card:hover {
        border-color: var(--border-glow);
        background: var(--bg-card-hover);
    }

    .product-info {
        flex: 1;
        min-width: 200px;
    }

    .product-info .name {
        font-weight: 700;
        color: var(--text-primary);
        font-size: 0.95rem;
    }

    .product-info .cost {
        color: var(--text-secondary);
        font-size: 0.82rem;
        margin-top: 2px;
    }

    .product-badges {
        display: flex;
        gap: 8px;
        align-items: center;
        flex-wrap: wrap;
    }

    .badge {
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 0.72rem;
        font-weight: 600;
    }

    .badge.enabled {
        background: rgba(16, 185, 129, 0.1);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }

    .badge.disabled {
        background: rgba(244, 63, 94, 0.1);
        color: #fb7185;
        border: 1px solid rgba(244, 63, 94, 0.2);
    }

    .badge.urls {
        background: rgba(59, 130, 246, 0.1);
        color: #60a5fa;
        border: 1px solid rgba(59, 130, 246, 0.2);
    }

    /* ===== FOOTER ===== */
    .dashboard-footer {
        background: var(--glass-bg);
        border: 1px solid var(--glass-border);
        border-radius: 14px;
        padding: 24px 32px;
        margin-top: 32px;
        backdrop-filter: blur(12px);
        text-align: center;
        position: relative;
        overflow: hidden;
    }

    .dashboard-footer::before {
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--accent-primary), transparent);
    }

    .footer-title {
        font-weight: 700;
        color: var(--text-primary);
        font-size: 0.95rem;
        margin-bottom: 8px;
    }

    .footer-features {
        display: flex;
        justify-content: center;
        gap: 24px;
        flex-wrap: wrap;
        margin-top: 10px;
    }

    .footer-feature {
        color: var(--text-secondary);
        font-size: 0.78rem;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* ===== FORM SECTION HEADER ===== */
    .form-section {
        background: rgba(99, 102, 241, 0.05);
        border: 1px solid rgba(99, 102, 241, 0.1);
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 16px;
    }

    .form-section-title {
        font-weight: 700;
        color: var(--text-primary);
        font-size: 0.95rem;
        margin-bottom: 2px;
    }

    .form-section-desc {
        color: var(--text-muted);
        font-size: 0.78rem;
    }

    /* ===== HEALTH DOT ===== */
    .health-active {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(16, 185, 129, 0.1);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }

    .health-dot {
        width: 6px; height: 6px;
        border-radius: 50%;
        background: #34d399;
        animation: live-pulse 2s ease-in-out infinite;
    }

    .health-error {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(244, 63, 94, 0.1);
        color: #fb7185;
        border: 1px solid rgba(244, 63, 94, 0.2);
    }

    /* ===== SUBHEADER OVERRIDE ===== */
    h1, h2, h3 {
        color: var(--text-primary) !important;
    }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: var(--bg-primary); }
    ::-webkit-scrollbar-thumb { background: rgba(99, 102, 241, 0.3); border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(99, 102, 241, 0.5); }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# INITIALIZATION
# ============================================================================

db = PricingDatabase()
API_BASE_URL = "http://localhost:8000"

PLOTLY_LAYOUT_DEFAULTS = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='Inter, sans-serif', color='#94a3b8', size=12),
    margin=dict(l=40, r=20, t=50, b=40),
    xaxis=dict(gridcolor='rgba(99,102,241,0.06)', zerolinecolor='rgba(99,102,241,0.08)'),
    yaxis=dict(gridcolor='rgba(99,102,241,0.06)', zerolinecolor='rgba(99,102,241,0.08)'),
    hoverlabel=dict(bgcolor='#1e293b', font_size=12, font_family='Inter', bordercolor='rgba(99,102,241,0.3)'),
)


def get_risk_level(risk_score):
    """Return risk level class"""
    if risk_score < 0.33:
        return "low"
    elif risk_score < 0.66:
        return "medium"
    else:
        return "high"


def get_risk_emoji(risk_score):
    if risk_score < 0.33:
        return "🟢"
    elif risk_score < 0.66:
        return "🟡"
    else:
        return "🔴"


def format_status_badge(status):
    """Return HTML status badge"""
    if status == "APPROVED" or status == "APPROVE":
        return '<span class="status-badge approved">✓ Approved</span>'
    elif status == "ESCALATED" or status == "ESCALATE":
        return '<span class="status-badge escalated">⚠ Escalated</span>'
    else:
        return '<span class="status-badge failed">✕ Failed</span>'


# ============================================================================
# HEADER
# ============================================================================

now = datetime.now()
st.markdown(f"""
<div class="dashboard-header">
    <div class="header-content">
        <div class="header-left">
            <span class="header-icon">⚡</span>
            <div>
                <h1 class="header-title">Dynamic Pricing Dashboard</h1>
                <div class="header-subtitle">AI-powered pricing intelligence • {now.strftime('%d %b %Y, %I:%M %p')}</div>
            </div>
        </div>
        <div class="header-right">
            <span class="live-dot"></span>
            System Active
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊  Overview",
    "📈  History",
    "⚙️  Decisions",
    "🎛️  Controls",
    "📦  Products"
])

# ============================================================================
# TAB 1: OVERVIEW
# ============================================================================

with tab1:
    stats = db.get_stats()
    all_decisions = db.get_all_decisions(limit=100)

    # ---- Metric Cards ----
    col1, col2, col3, col4 = st.columns(4)

    total = stats['total_decisions']
    approved = stats['decisions_by_type'].get('APPROVE', 0)
    escalated = stats['decisions_by_type'].get('ESCALATE', 0)
    avg_risk = stats['avg_risk_score']

    with col1:
        approval_rate = f"{(approved / max(total, 1) * 100):.0f}%" if total > 0 else "—"
        st.markdown(f"""
        <div class="glass-card accent-indigo">
            <div class="card-title">Total Decisions</div>
            <div class="card-value">{total}</div>
            <div class="card-delta positive">↗ {approval_rate} approval rate</div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="glass-card accent-emerald">
            <div class="card-title">Approved</div>
            <div class="card-value">{approved}</div>
            <div class="card-delta positive">✓ Auto-approved by agent</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="glass-card accent-amber">
            <div class="card-title">Escalated</div>
            <div class="card-value">{escalated}</div>
            <div class="card-delta warning">⚠ Requires review</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        risk_class = "positive" if avg_risk < 0.33 else "warning" if avg_risk < 0.66 else "danger"
        st.markdown(f"""
        <div class="glass-card accent-rose">
            <div class="card-title">Avg Risk Score</div>
            <div class="card-value">{avg_risk:.2f}</div>
            <div class="card-delta {risk_class}">{'↓ Low risk' if avg_risk < 0.33 else '→ Moderate' if avg_risk < 0.66 else '↑ High risk'}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 24px'></div>", unsafe_allow_html=True)

    # ---- Charts Row ----
    col1, col2 = st.columns(2)

    with col1:
        decisions_data = stats['decisions_by_type']
        if decisions_data:
            colors_map = {
                'APPROVE': '#10b981', 'ESCALATE': '#f59e0b', 'REJECT': '#f43f5e',
                'APPROVED': '#10b981', 'ESCALATED': '#f59e0b', 'REJECTED': '#f43f5e',
            }
            labels = list(decisions_data.keys())
            values = list(decisions_data.values())
            colors = [colors_map.get(l, '#6366f1') for l in labels]

            fig = go.Figure(data=[go.Pie(
                labels=labels,
                values=values,
                hole=0.55,
                marker=dict(colors=colors, line=dict(color='#0a0e1a', width=2)),
                textinfo='label+percent',
                textfont=dict(size=12, color='#e2e8f0'),
                hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>'
            )])
            fig.update_layout(
                **PLOTLY_LAYOUT_DEFAULTS,
                title=dict(text='Decision Distribution', font=dict(size=16, color='#f1f5f9')),
                height=380,
                showlegend=True,
                legend=dict(font=dict(color='#94a3b8', size=11)),
                annotations=[dict(
                    text=f"<b>{total}</b><br><span style='font-size:11px;color:#94a3b8'>Total</span>",
                    x=0.5, y=0.5, font_size=20, font_color='#f1f5f9',
                    showarrow=False
                )]
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No decisions recorded yet.")

    with col2:
        if all_decisions:
            risk_scores = [d['risk_score'] for d in all_decisions]
            fig = go.Figure(data=[go.Histogram(
                x=risk_scores,
                nbinsx=20,
                marker=dict(
                    color=risk_scores,
                    colorscale=[[0, '#10b981'], [0.5, '#f59e0b'], [1, '#f43f5e']],
                    line=dict(color='#0a0e1a', width=1),
                    opacity=0.85
                ),
                hovertemplate='Risk: %{x:.2f}<br>Count: %{y}<extra></extra>'
            )])
            fig.update_layout(
                **PLOTLY_LAYOUT_DEFAULTS,
                title=dict(text='Risk Score Distribution', font=dict(size=16, color='#f1f5f9')),
                xaxis_title="Risk Score",
                yaxis_title="Frequency",
                height=380,
                bargap=0.08,
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No risk data available yet.")

    st.markdown("<div style='height: 8px'></div>", unsafe_allow_html=True)

    # ---- Confidence Chart ----
    if all_decisions:
        col1, col2 = st.columns(2)

        with col1:
            confidence_scores = [d['price_confidence'] for d in all_decisions]
            fig = go.Figure(data=[go.Histogram(
                x=confidence_scores,
                nbinsx=20,
                marker=dict(
                    color='rgba(99, 102, 241, 0.7)',
                    line=dict(color='rgba(99, 102, 241, 0.9)', width=1),
                ),
                hovertemplate='Confidence: %{x:.1%}<br>Count: %{y}<extra></extra>'
            )])
            fig.update_layout(
                **PLOTLY_LAYOUT_DEFAULTS,
                title=dict(text='Confidence Distribution', font=dict(size=16, color='#f1f5f9')),
                xaxis_title="Confidence Score",
                yaxis_title="Frequency",
                height=340,
                bargap=0.08,
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Price Comparison: Cost vs Final
            recent = all_decisions[:15]
            names = [d['product_name'][:20] for d in recent]
            costs = [d['cost_price'] for d in recent]
            finals = [d['final_price'] for d in recent]

            fig = go.Figure()
            fig.add_trace(go.Bar(
                name='Cost Price', x=names, y=costs,
                marker=dict(color='rgba(148, 163, 184, 0.5)', line=dict(width=0)),
                hovertemplate='<b>%{x}</b><br>Cost: ₹%{y:,.0f}<extra></extra>'
            ))
            fig.add_trace(go.Bar(
                name='Final Price', x=names, y=finals,
                marker=dict(color='rgba(99, 102, 241, 0.7)', line=dict(width=0)),
                hovertemplate='<b>%{x}</b><br>Final: ₹%{y:,.0f}<extra></extra>'
            ))
            fig.update_layout(
                **PLOTLY_LAYOUT_DEFAULTS,
                title=dict(text='Cost vs Final Price', font=dict(size=16, color='#f1f5f9')),
                barmode='group',
                height=340,
                legend=dict(font=dict(color='#94a3b8', size=11), orientation='h', yanchor='bottom', y=1.02),
                xaxis=dict(gridcolor='rgba(99,102,241,0.06)', tickangle=-30),
                yaxis=dict(gridcolor='rgba(99,102,241,0.06)', title='Price (₹)'),
            )
            st.plotly_chart(fig, use_container_width=True)


# ============================================================================
# TAB 2: HISTORY
# ============================================================================

with tab2:
    st.markdown('<div class="section-title"><span class="icon">📈</span> Pricing Decision History</div>', unsafe_allow_html=True)

    limit = st.slider("Number of recent decisions", min_value=10, max_value=100, value=50, key="history_limit")
    decisions = db.get_all_decisions(limit=limit)

    if decisions:
        df = pd.DataFrame(decisions)
        df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
        df['risk_score'] = df['risk_score'].apply(lambda x: f"{x:.2f}")
        df['price_confidence'] = df['price_confidence'].apply(lambda x: f"{x:.1%}")
        df['final_price'] = df['final_price'].apply(lambda x: f"₹{x:,.2f}")
        df['suggested_price'] = df['suggested_price'].apply(lambda x: f"₹{x:,.2f}")
        df['cost_price'] = df['cost_price'].apply(lambda x: f"₹{x:,.2f}")

        display_cols = {
            'product_name': 'Product',
            'cost_price': 'Cost',
            'suggested_price': 'Suggested',
            'final_price': 'Final',
            'status': 'Status',
            'auditor_decision': 'Decision',
            'risk_score': 'Risk',
            'price_confidence': 'Confidence',
            'created_at': 'Date'
        }
        df = df[list(display_cols.keys())].rename(columns=display_cols)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            height=500,
            column_config={
                "Risk": st.column_config.TextColumn(width="small"),
                "Confidence": st.column_config.TextColumn(width="small"),
                "Status": st.column_config.TextColumn(width="small"),
                "Decision": st.column_config.TextColumn(width="small"),
            }
        )

        st.markdown(f"""
        <div style="text-align: center; margin-top: 8px;">
            <span style="color: var(--text-muted); font-size: 0.78rem;">
                Showing <b style="color: var(--accent-primary);">{len(df)}</b> recent pricing decisions
            </span>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("📭 No pricing decisions found in history. Run a pricing check to get started.")


# ============================================================================
# TAB 3: LATEST DECISIONS
# ============================================================================

with tab3:
    st.markdown('<div class="section-title"><span class="icon">⚙️</span> Latest Pricing Decisions</div>', unsafe_allow_html=True)

    latest_decisions = db.get_all_decisions(limit=10)

    if latest_decisions:
        for i, decision in enumerate(latest_decisions):
            risk_level = get_risk_level(decision['risk_score'])
            risk_emoji = get_risk_emoji(decision['risk_score'])
            risk_pct = int(decision['risk_score'] * 100)
            conf_pct = f"{decision['price_confidence']:.0%}"
            status_badge = format_status_badge(decision['auditor_decision'])

            created_str = ""
            try:
                dt = datetime.fromisoformat(str(decision['created_at']))
                created_str = dt.strftime('%d %b %Y, %I:%M %p')
            except:
                created_str = str(decision['created_at'])

            st.markdown(f"""
            <div class="decision-card" style="animation-delay: {i * 0.05}s">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px;">
                    <div>
                        <div class="product-title">{decision['product_name']}</div>
                        <div class="product-id">ID: {decision['product_id']} • {created_str}</div>
                    </div>
                    <div>{status_badge}</div>
                </div>

                <div class="price-flow">
                    <div class="price-tag cost">
                        <div class="price-label">Cost</div>
                        <div class="price-value">₹{decision['cost_price']:,.0f}</div>
                    </div>
                    <span class="price-arrow">→</span>
                    <div class="price-tag suggested">
                        <div class="price-label">Suggested</div>
                        <div class="price-value">₹{decision['suggested_price']:,.0f}</div>
                    </div>
                    <span class="price-arrow">→</span>
                    <div class="price-tag final">
                        <div class="price-label">Final</div>
                        <div class="price-value">₹{decision['final_price']:,.0f}</div>
                    </div>
                </div>

                <div class="decision-meta">
                    <div class="meta-item">
                        {risk_emoji} Risk: <b>{decision['risk_score']:.2f}</b>
                        <div class="risk-bar-bg" style="width:80px;">
                            <div class="risk-bar-fill {risk_level}" style="width:{risk_pct}%;"></div>
                        </div>
                    </div>
                    <div class="meta-item">
                        📊 Confidence: <b>{conf_pct}</b>
                    </div>
                    <div class="meta-item">
                        🏷️ Status: <b>{decision['status']}</b>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("📭 No decisions available yet. Run a pricing check to see results.")


# ============================================================================
# TAB 4: CONTROLS
# ============================================================================

with tab4:
    st.markdown('<div class="section-title"><span class="icon">🎛️</span> System Controls</div>', unsafe_allow_html=True)

    # ---- Scheduler Status ----
    st.markdown("""
    <div class="form-section">
        <div class="form-section-title">📅 Background Scheduler</div>
        <div class="form-section-desc">Automated pricing checks run on schedule</div>
    </div>
    """, unsafe_allow_html=True)

    try:
        response = requests.get(f"{API_BASE_URL}/scheduler/status", timeout=3)
        if response.status_code == 200:
            status_data = response.json()
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Status", status_data['status'].upper())
            with col2:
                if status_data.get('next_run'):
                    next_run = datetime.fromisoformat(status_data['next_run'])
                    time_until = (next_run - datetime.now()).total_seconds() / 3600
                    st.metric("Next Run", f"{time_until:.1f}h")
            with col3:
                st.metric("Frequency", "Every 2 days")
        else:
            st.warning("Could not fetch scheduler status")
    except Exception:
        st.markdown('<span class="health-error">● Scheduler Offline</span>', unsafe_allow_html=True)

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ---- Manual Pricing Check ----
    st.markdown("""
    <div class="form-section">
        <div class="form-section-title">🔄 Manual Pricing Check</div>
        <div class="form-section-desc">Run on-demand pricing analysis for any product</div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([3, 1])
    with col1:
        product_name = st.text_input("Product Name", value="Premium Wireless Headphones", key="ctrl_name")
    with col2:
        cost_price = st.number_input("Cost Price (₹)", value=5000.0, min_value=0.0, key="ctrl_cost")

    competitor_urls = st.text_area(
        "Competitor URLs (one per line)",
        value="https://amazon.in/product/headphones-1\nhttps://flipkart.com/product/headphones-2\nhttps://myntra.com/product/headphones-3",
        height=100,
        key="ctrl_urls"
    )

    if st.button("🚀 Run Pricing Check", use_container_width=True, key="run_check"):
        urls = [url.strip() for url in competitor_urls.split('\n') if url.strip()]
        try:
            with st.spinner("🔄 Running pricing workflow..."):
                response = requests.post(
                    f"{API_BASE_URL}/pricing/calculate",
                    json={
                        "product_id": 1,
                        "product_name": product_name,
                        "cost_price": cost_price,
                        "competitor_urls": urls
                    },
                    timeout=60
                )

            if response.status_code == 200:
                result = response.json()
                st.success("✅ Pricing calculation completed!")

                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Suggested Price", f"₹{result['suggested_price']:,.2f}")
                    st.metric("Status", result['status'])
                with col2:
                    st.metric("Final Price", f"₹{result['final_price']:,.2f}")
                    st.metric("Decision", result['auditor_decision'])

                st.markdown(f"""
                <div class="decision-meta" style="margin-top:16px;">
                    <div class="meta-item">{get_risk_emoji(result['risk_score'])} Risk: <b>{result['risk_score']:.2f}</b></div>
                    <div class="meta-item">📊 Confidence: <b>{result['price_confidence']:.1%}</b></div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.error(f"API Error: {response.text}")
        except Exception as e:
            st.error(f"Connection Error: {e}")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ---- API Health ----
    st.markdown("""
    <div class="form-section">
        <div class="form-section-title">🏥 API Health</div>
        <div class="form-section-desc">Backend service connectivity status</div>
    </div>
    """, unsafe_allow_html=True)

    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=3)
        if response.status_code == 200:
            health = response.json()
            st.markdown(f'<span class="health-active"><span class="health-dot"></span> API is {health["status"]}</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="health-error">● API is not responding</span>', unsafe_allow_html=True)
    except Exception:
        st.markdown('<span class="health-error">● Could not connect to API</span>', unsafe_allow_html=True)


# ============================================================================
# TAB 5: PRODUCT MANAGEMENT
# ============================================================================

with tab5:
    st.markdown('<div class="section-title"><span class="icon">📦</span> Monitored Products</div>', unsafe_allow_html=True)

    # ---- Current Products ----
    try:
        response = requests.get(f"{API_BASE_URL}/products/all", timeout=3)
        if response.status_code == 200:
            all_products_data = response.json()
            all_products = all_products_data.get('products', [])

            if all_products:
                for product in all_products:
                    enabled = product.get('enabled', True)
                    urls_count = len(product.get('competitor_urls', []))
                    status_class = "enabled" if enabled else "disabled"
                    status_text = "Active" if enabled else "Inactive"

                    st.markdown(f"""
                    <div class="product-card">
                        <div class="product-info">
                            <div class="name">{product['product_name']}</div>
                            <div class="cost">₹{product['cost_price']:,.2f} • ID: {product.get('product_id')}</div>
                        </div>
                        <div class="product-badges">
                            <span class="badge {status_class}">{status_text}</span>
                            <span class="badge urls">📍 {urls_count} URLs</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                # Delete buttons (need Streamlit interactivity)
                with st.expander("🗑️ Delete a product"):
                    for product in all_products:
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.write(f"**{product['product_name']}** (ID: {product['product_id']})")
                        with col2:
                            if st.button("Delete", key=f"delete_{product['product_id']}"):
                                del_response = requests.delete(f"{API_BASE_URL}/products/{product['product_id']}")
                                if del_response.status_code == 200:
                                    st.success(f"Deleted {product['product_name']}")
                                    st.rerun()
                                else:
                                    st.error("Failed to delete product")
            else:
                st.info("📭 No products configured yet. Add one below.")
        else:
            st.warning("Could not fetch products from API")
    except Exception:
        st.markdown('<span class="health-error">● Could not connect to product API</span>', unsafe_allow_html=True)

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ---- Add New Product ----
    st.markdown("""
    <div class="form-section">
        <div class="form-section-title">➕ Add New Product</div>
        <div class="form-section-desc">Configure a new product for automated pricing monitoring</div>
    </div>
    """, unsafe_allow_html=True)

    try:
        response = requests.get(f"{API_BASE_URL}/products/all", timeout=3)
        existing_products = response.json().get('products', []) if response.status_code == 200 else []
        max_id = max([p.get('product_id', 0) for p in existing_products], default=0)
        next_id = max_id + 1
    except:
        next_id = 1

    col1, col2 = st.columns(2)
    with col1:
        new_product_id = st.number_input("Product ID", min_value=1, value=next_id, key="new_pid")
        new_product_name = st.text_input("Product Name", value="New Product", key="new_pname")
        new_cost_price = st.number_input("Cost Price (₹)", min_value=0.0, value=1000.0, key="new_pcost")
    with col2:
        st.markdown("**Competitor URLs**")
        url1 = st.text_input("URL 1", value="https://amazon.in/...", key="add_url1")
        url2 = st.text_input("URL 2", value="https://flipkart.com/...", key="add_url2")
        url3 = st.text_input("URL 3", value="", key="add_url3")

    urls = [url.strip() for url in [url1, url2, url3] if url.strip()]

    if st.button("✅ Add Product", use_container_width=True, key="add_product"):
        if not urls:
            st.error("Please add at least one competitor URL")
        else:
            try:
                response = requests.post(
                    f"{API_BASE_URL}/products/add",
                    json={
                        "product_id": new_product_id,
                        "product_name": new_product_name,
                        "cost_price": new_cost_price,
                        "competitor_urls": urls
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    st.success(f"✅ Product '{new_product_name}' added successfully!")
                    st.rerun()
                else:
                    st.error(f"Error: {response.json().get('detail', 'Failed to add product')}")
            except Exception as e:
                st.error(f"Connection Error: {e}")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ---- Update Product ----
    st.markdown("""
    <div class="form-section">
        <div class="form-section-title">✏️ Update Product</div>
        <div class="form-section-desc">Modify an existing product's configuration</div>
    </div>
    """, unsafe_allow_html=True)

    try:
        response = requests.get(f"{API_BASE_URL}/products/all", timeout=3)
        if response.status_code == 200:
            all_products = response.json().get('products', [])

            if all_products:
                selected_product = st.selectbox(
                    "Select product to update",
                    options=all_products,
                    format_func=lambda x: f"{x['product_name']} (ID: {x['product_id']})",
                    key="update_select"
                )

                col1, col2 = st.columns(2)
                with col1:
                    update_name = st.text_input("Product Name", value=selected_product['product_name'], key="upd_name")
                    update_cost = st.number_input("Cost Price (₹)", value=selected_product['cost_price'], min_value=0.0, key="upd_cost")
                with col2:
                    st.markdown("**Competitor URLs**")
                    existing_urls = selected_product.get('competitor_urls', [])
                    update_url1 = st.text_input("URL 1", value=existing_urls[0] if len(existing_urls) > 0 else "", key="update_url1")
                    update_url2 = st.text_input("URL 2", value=existing_urls[1] if len(existing_urls) > 1 else "", key="update_url2")
                    update_url3 = st.text_input("URL 3", value=existing_urls[2] if len(existing_urls) > 2 else "", key="update_url3")

                update_urls = [url.strip() for url in [update_url1, update_url2, update_url3] if url.strip()]

                if st.button("💾 Update Product", use_container_width=True, key="update_product"):
                    if not update_urls:
                        st.error("Add at least one competitor URL")
                    else:
                        try:
                            response = requests.put(
                                f"{API_BASE_URL}/products/{selected_product['product_id']}",
                                json={
                                    "product_id": selected_product['product_id'],
                                    "product_name": update_name,
                                    "cost_price": update_cost,
                                    "competitor_urls": update_urls
                                },
                                timeout=10
                            )
                            if response.status_code == 200:
                                st.success("✅ Product updated successfully!")
                                st.rerun()
                            else:
                                st.error(f"Error: {response.json().get('detail', 'Failed to update')}")
                        except Exception as e:
                            st.error(f"Connection Error: {e}")
            else:
                st.info("No products to update")
    except Exception:
        st.markdown('<span class="health-error">● Could not fetch products</span>', unsafe_allow_html=True)


# ============================================================================
# FOOTER
# ============================================================================

st.markdown("""
<div class="dashboard-footer">
    <div class="footer-title">Dynamic Pricing Calculator — AI-Powered Pricing Agent</div>
    <div class="footer-features">
        <span class="footer-feature">📊 Real-time Pricing</span>
        <span class="footer-feature">🤖 LLM Audit & Approval</span>
        <span class="footer-feature">⚡ Concurrent Scraping</span>
        <span class="footer-feature">📈 Full Decision History</span>
        <span class="footer-feature">🔒 Risk Analysis</span>
    </div>
</div>
""", unsafe_allow_html=True)
