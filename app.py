import os
import streamlit as st
from datetime import date, datetime
import requests
import plotly.express as px
import plotly.graph_objects as go

# Page congig
st.set_page_config(page_title="MacroTracker Pro", page_icon="⚡", layout="wide")

# Config — Environment-Aware Network Anchors
try:
    API_BASE_URL = st.secrets["API_BASE_URL"]
except Exception:
    API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api")

TARGET_PROTEIN  = 180.0
TARGET_CARBS    = 200.0
TARGET_FATS     = 70.0
TARGET_CALORIES = 2150.0

OVERFLOW_COLOR = "#66ffb2"

# CSS 
st.markdown("""<style>
    .stApp { background-color: #0e1117; }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(25, 28, 36, 0.65) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37) !important;
    }

    .progress-bg {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 4px;
        height: 6px;
        width: 100%;
        margin-top: 4px;
        overflow: hidden;
    }
    .progress-fill {
        height: 100%;
        border-radius: 4px;
        transition: width 0.5s ease-in-out;
    }

    div.stButton > button {
        background-color: #242731;
        color: #ffffff;
        border-radius: 8px;
        border: 1px solid #3a3f4d;
        transition: all 0.3s ease;
    }
    div.stButton > button:hover {
        border-color: #00cc66;
        color: #00cc66;
        background-color: #1a1c23;
    }
    div.stButton > button[kind="secondary"]:hover {
        border-color: #ff4b4b;
        color: #ff4b4b;
    }
</style>""", unsafe_allow_html=True)

# Core centralized API client engine
def _api_request(method: str, endpoint: str, **kwargs):
    """Central HTTP client abstraction handler governing timeouts and network traps."""
    url = f"{API_BASE_URL}/{endpoint.lstrip('/')}"
    kwargs.setdefault("timeout", 5)
    try:
        response = requests.request(method, url, **kwargs)
        return response
    except requests.exceptions.Timeout:
        st.error("⏳ Request aborted: The remote backend socket timed out.")
    except requests.exceptions.ConnectionError:
        st.error("🔴 Offline: Could not establish a link to the backend routing mechanics.")
    except Exception as e:
        st.error(f"💥 Internal Transport Exception: {str(e)}")
    return None

def api_get(endpoint: str, **kwargs): return _api_request("GET", endpoint, **kwargs)
def api_post(endpoint: str, **kwargs): return _api_request("POST", endpoint, **kwargs)
def api_delete(endpoint: str, **kwargs): return _api_request("DELETE", endpoint, **kwargs)

# Helper functions
def get_today_str():
    return str(date.today())

def get_adherence_color(current, target):
    if target <= 0:
        return "#ff4b4b"
    ratio = current / target
    if ratio < 0.7:
        return "#ff4b4b"
    elif ratio < 0.9:
        return "#ffa500"
    elif ratio <= 1.1:
        return "#00cc66"
    else:
        return "#ff4b4b"

def macro_bar_html(label, current, target, unit):
    ratio      = (current / target) if target > 0 else 0
    fill_color = get_adherence_color(current, target)
    diff       = current - target
    delta_str  = f"{int(diff)}{unit} over" if diff > 0 else f"{int(abs(diff))}{unit} left"
    is_over    = ratio > 1.0
    
    label_color = fill_color
    badge_injection = ""
    
    if is_over:
        label_color = OVERFLOW_COLOR
        overflow_percentage = int((ratio - 1.0) * 100)
        badge_injection = f' <span style="background:rgba(102,255,178,0.1); color:{OVERFLOW_COLOR}; padding:2px 6px; border-radius:4px; font-size:11px;">+{overflow_percentage}%</span>'

    fill_pct = min(ratio * 100, 100.0)
    bar = (
        '<div class="progress-bg">'
        '<div class="progress-fill" style="width:' + f"{fill_pct:.1f}" + '%;'
        ' background-color:' + label_color + ';"></div>'
        '</div>'
    )

    return (
        '<div style="margin-bottom:16px;">'
        '<div style="display:flex; justify-content:space-between; margin-bottom:4px; align-items:center;">'
        '<span style="font-weight:500;">' + label + '</span>'
        '<span style="color:' + label_color + '; font-weight:600;">'
        + str(int(current)) + ' / ' + str(int(target)) + unit + ' (' + delta_str + ')' + badge_injection +
        '</span>'
        '</div>'
        + bar +
        '</div>'
    )

# Cached data pipelines
@st.cache_data(ttl=30)
def fetch_logs(log_date: str):
    res = api_get(f"logs/{log_date}")
    if res and res.status_code == 200:
        return res.json()
    return []

@st.cache_data(ttl=30)
def fetch_weekly_history():
    """Single high-velocity round-trip data fetch execution."""
    res = api_get("history/7days")
    if res and res.status_code == 200:
        return res.json()
    return {}

def invalidate_cache():
    fetch_logs.clear()
    fetch_weekly_history.clear()


# Initialization routines
today_str = get_today_str()
entries = fetch_logs(today_str)
weekly_history = fetch_weekly_history()

total_p   = sum(item["protein"]  for item in entries)
total_c   = sum(item["carbs"]    for item in entries)
total_f   = sum(item["fats"]     for item in entries)
total_cal = sum(item["calories"] for item in entries)

# Sidebar - weekly avg
with st.sidebar:
    st.markdown("## 📊 Weekly Performance")
    st.markdown("---")

    avg_cals = avg_p = avg_c = avg_f = 0
    days_tracked = sum(1 for v in weekly_history.values() if len(v) > 0)

    if days_tracked > 0:
        avg_cals = int(sum(sum(i["calories"] for i in d) for d in weekly_history.values()) / days_tracked)
        avg_p    = int(sum(sum(i["protein"]  for i in d) for d in weekly_history.values()) / days_tracked)
        avg_c    = int(sum(sum(i["carbs"]    for i in d) for d in weekly_history.values()) / days_tracked)
        avg_f    = int(sum(sum(i["fats"]     for i in d) for d in weekly_history.values()) / days_tracked)

    st.metric("Avg Calories", f"{avg_cals} kcal")
    st.metric("Avg Protein",  f"{avg_p}g")
    st.metric("Avg Carbs",    f"{avg_c}g")
    st.metric("Avg Fats",     f"{avg_f}g")
    st.caption(f"Across {days_tracked} active logging days.")

# Layout headers
st.title("⚡ MacroTracker Pro")
st.write("")

# Progress ring and metrics
top_col1, top_col2 = st.columns([0.35, 0.65])

with top_col1:
    with st.container(border=True):
        st.markdown("<p style='margin:0; text-align:center; font-size:0.8rem; font-weight:600; color:#6b7280; letter-spacing:0.5px;'>DIETARY BALANCE</p>", unsafe_allow_html=True)

        cal_ratio      = (total_cal / TARGET_CALORIES) if TARGET_CALORIES > 0 else 0
        cal_percentage = int(cal_ratio * 100)
        cal_diff       = int(total_cal - TARGET_CALORIES)

        if cal_ratio < 0.7:
            ring_color  = "#ff4b4b"
            status_text = f"🚨 {int(TARGET_CALORIES - total_cal)} kcal remaining"
        elif cal_ratio < 0.9:
            ring_color  = "#ffa500"
            status_text = f"⏳ {int(TARGET_CALORIES - total_cal)} kcal to go"
        elif cal_ratio <= 1.1:
            ring_color  = "#00cc66"
            status_text = f"🎯 On track ({cal_diff:+} kcal)" if cal_diff != 0 else "🎯 Perfect target"
        else:
            ring_color  = "#ff4b4b"
            status_text = f"🚨 Overshot: {cal_diff:+} over target"

        fig_ring = go.Figure()

        # Wireframe background ring track
        fig_ring.add_trace(go.Pie(
            values=[100], hole=0.84, direction='clockwise', sort=False,
            marker=dict(colors=['rgba(255,255,255,0.04)'], line=dict(width=0)),
            textinfo='none', hoverinfo='skip'
        ))

        if cal_ratio <= 1.0:
            filled    = cal_percentage
            remaining = 100 - filled
            fig_ring.add_trace(go.Pie(
                values=[filled, remaining], hole=0.84, direction='clockwise', sort=False,
                marker=dict(colors=[ring_color, 'rgba(0,0,0,0)'], line=dict(width=0)),
                textinfo='none', hoverinfo='skip'
            ))
        else:
            # Complete baseline circle
            fig_ring.add_trace(go.Pie(
                values=[100], hole=0.84, direction='clockwise', sort=False,
                marker=dict(colors=[ring_color], line=dict(width=0)),
                textinfo='none', hoverinfo='skip'
            ))
            # Nested outer concentric overlay for the overflow metric
            overflow_pct = min((cal_ratio - 1.0) * 100, 100)
            fig_ring.add_trace(go.Pie(
                values=[overflow_pct, 100 - overflow_pct], hole=0.84, direction='clockwise', sort=False,
                marker=dict(colors=[OVERFLOW_COLOR, 'rgba(0,0,0,0)'], line=dict(width=0)),
                textinfo='none', hoverinfo='skip'
            ))

        pct_color = OVERFLOW_COLOR if cal_ratio > 1.1 else ring_color

        fig_ring.update_layout(
            showlegend=False, margin=dict(t=5, b=5, l=5, r=5), height=210, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            annotations=[
                dict(text=f"<span style='font-size:24px; font-weight:700; color:#ffffff;'>{int(total_cal)}</span><span style='font-size:12px; color:#8a8f98;'> kcal</span>", x=0.5, y=0.58, showarrow=False, align="center"),
                dict(text=f"<span style='font-size:16px; font-weight:600; color:{pct_color};'>{cal_percentage}%</span>", x=0.5, y=0.42, showarrow=False, align="center"),
                dict(text=f"<span style='font-size:10px; font-weight:500; color:#8a8f98;'>{status_text}</span>", x=0.5, y=0.26, showarrow=False, align="center"),
            ]
        )
        st.plotly_chart(fig_ring, use_container_width=True, config={'displayModeBar': False})

with top_col2:
    with st.container(border=True):
        st.markdown("<p style='margin:0 0 15px 0; font-weight:600; color:#8a8f98;'>MACRONUTRIENT ADHERENCE</p>", unsafe_allow_html=True)
        macro_data = [
            {"label": "🥩 Protein", "current": total_p, "target": TARGET_PROTEIN, "unit": "g"},
            {"label": "🍞 Carbs",   "current": total_c, "target": TARGET_CARBS,   "unit": "g"},
            {"label": "🥑 Fats",    "current": total_f, "target": TARGET_FATS,    "unit": "g"},
        ]
        for macro in macro_data:
            st.markdown(macro_bar_html(macro["label"], macro["current"], macro["target"], macro["unit"]), unsafe_allow_html=True)

# Inout grid
st.markdown("### 📝 Input Center")
input_col1, input_col2 = st.columns([0.4, 0.6])

with input_col1:
    with st.container(border=True):
        st.markdown("##### 🔍 Search Library")
        search_query = st.text_input("Type food name to look up database...", placeholder="e.g. Chicken Breast")

        if st.button("✨ Pull Macros", use_container_width=True):
            if search_query:
                res = api_get(f"foods/search/{search_query}")
                if res and res.status_code == 200:
                    fdata = res.json()
                    st.session_state.f_name = fdata.get("name") or fdata.get("food_name", "Unknown Food")
                    st.session_state.f_p    = float(fdata.get("protein")  or fdata.get("protein_100g",   0.0))
                    st.session_state.f_c    = float(fdata.get("carbs")    or fdata.get("carbs_100g",     0.0))
                    st.session_state.f_f    = float(fdata.get("fats")     or fdata.get("fats_100g",      0.0))
                    st.session_state.f_cal  = float(fdata.get("calories") or fdata.get("calories_100g",  0.0))
                    st.toast(f"Loaded {st.session_state.f_name}!")
                    st.rerun()
                elif res:
                    st.toast("Not found in library — enter macros manually.")

with input_col2:
    with st.container(border=True):
        st.markdown("##### ⚖️ Adjust Portions & Log")
        with st.form("quick_log_form", clear_on_submit=True):
            f_name = st.text_input("Food name", value=st.session_state.get("f_name", ""))
            c1, c2, c3, c4 = st.columns(4)
            with c1: ip_p   = st.number_input("Protein/100g", value=st.session_state.get("f_p",   0.0), step=1.0)
            with c2: ip_c   = st.number_input("Carbs/100g",   value=st.session_state.get("f_c",   0.0), step=1.0)
            with c3: ip_f   = st.number_input("Fat/100g",     value=st.session_state.get("f_f",   0.0), step=1.0)
            with c4: ip_cal = st.number_input("Kcal/100g",    value=st.session_state.get("f_cal", 0.0), step=10.0)

            weight     = st.number_input("Grams eaten", min_value=1.0, value=100.0, step=10.0)
            submit_log = st.form_submit_button("🔥 Log Item", use_container_width=True)

            if submit_log and f_name:
                payload = {
                    "food_name": f_name, "weight_g": weight, "protein_100g": ip_p,
                    "carbs_100g": ip_c, "fats_100g": ip_f, "calories_100g": ip_cal,
                }
                res = api_post(f"logs/{today_str}", json=payload)
                if res and res.status_code == 200:
                    st.toast(f"✅ Logged {f_name}!")
                    for key in ["f_name", "f_p", "f_c", "f_f", "f_cal"]:
                        st.session_state.pop(key, None)
                    invalidate_cache()
                    st.rerun()
                elif res:
                    st.error(f"❌ Backend rejected entry (status {res.status_code})")

# 7-day timeline analysis
st.markdown("### 📈 7-Day Calorie Trend")

if weekly_history:
    sorted_dates = sorted(weekly_history.keys())
    daily_totals = [sum(i.get("calories", 0) for i in weekly_history[d]) for d in sorted_dates]
    display_dates = []
    for d_str in sorted_dates:
        try:
            display_dates.append(datetime.strptime(d_str, "%Y-%m-%d").strftime("%b %d"))
        except ValueError:
            display_dates.append(d_str)

    fig_trend = px.line(x=display_dates, y=daily_totals, labels={'x': 'Date', 'y': 'Calories (kcal)'}, markers=True)
    fig_trend.update_traces(
        line=dict(color='#00cc66', width=3.5),
        marker=dict(size=8, color='#ffffff', line=dict(color='#00cc66', width=2)),
        hovertemplate="<b>%{x}</b><br>%{y} kcal<extra></extra>"
    )
    fig_trend.add_shape(
        type="line", x0=display_dates[0], x1=display_dates[-1], y0=TARGET_CALORIES, y1=TARGET_CALORIES,
        line=dict(color="rgba(255,75,75,0.7)", width=2, dash="dash")
    )
    fig_trend.add_annotation(
        x=display_dates[-1], y=TARGET_CALORIES, text=f"Target: {int(TARGET_CALORIES)} kcal",
        showarrow=False, yshift=12, xshift=-50, font=dict(color="rgba(255,75,75,0.9)", size=10, family="monospace")
    )
    fig_trend.update_layout(
        template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(t=20, b=10, l=10, r=10), height=260,
        xaxis=dict(showgrid=False, tickfont=dict(color="#8a8f98")),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickfont=dict(color="#8a8f98"))
    )
    st.plotly_chart(fig_trend, use_container_width=True, config={'displayModeBar': False})
else:
    st.info("No history yet — log some meals to see your trend.")

# Item entry listing
st.markdown("### 📋 Today's Log")

if not entries:
    st.caption("Nothing logged today.")
else:
    for item in entries:
        with st.container(border=True):
            r_text, r_btn = st.columns([0.9, 0.1])
            with r_text:
                st.markdown(f"##### {item['food_name']} `({int(item['weight_g'])}g)`")
                st.markdown(f"🥩 **{item['protein']}g** | 🍞 **{item['carbs']}g** | 🥑 **{item['fats']}g** | ⚡ **{int(item['calories'])} kcal**")
            with r_btn:
                st.write("")
                if st.button("🗑️", key=item["id"], use_container_width=True):
                    res = api_delete(f"logs/{item['id']}")
                    if res and res.status_code == 200:
                        invalidate_cache()
                        st.rerun()
                    elif res:
                        st.toast(f"Delete failed (status {res.status_code}).", icon="❌")

# Reset Mechanism
st.markdown("---")
st.markdown("<p style='color:#ff4b4b; font-weight:700; font-size:0.85rem; letter-spacing:0.5px; margin-top:15px;'>⚠️ RESET OPTIONS</p>", unsafe_allow_html=True)

reset_col1, reset_col2 = st.columns(2)

with reset_col1:
    with st.expander("🗓️ Clear today's logs"):
        st.caption(f"Deletes all entries logged on {today_str}. Other days are untouched.")
        if st.button("Clear today", use_container_width=True):
            # FIXED: Corrected path parameter segment ordering to prevent 404 router errors
            res = api_delete(f"logs/today/{today_str}")
            if res and res.status_code == 200:
                invalidate_cache()
                st.toast("Today's log cleared.")
                st.rerun()
            elif res:
                st.error(f"Backend rejected the request (status {res.status_code}).")

with reset_col2:
    with st.expander("💣 Wipe all logs (admin)"):
        st.caption("Deletes every entry across all dates from database storage.")
        confirm_word = st.text_input("Type 'reset' to confirm:", placeholder="reset", key="system_reset_input")
        if st.button("🚨 Wipe all logs", use_container_width=True):
            if confirm_word.strip().lower() == "reset":
                res = api_delete("system/clear-all")
                if res and res.status_code == 200:
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    invalidate_cache()
                    st.toast("All logs wiped.")
                    st.rerun()
                elif res:
                    st.error(f"Backend rejected the wipe (status {res.status_code}).")
            else:
                st.warning("Verification phrase mismatch. Please check your spelling.")
