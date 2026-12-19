import datetime as dt
import time
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Saans Forecast", page_icon="🫁", layout="centered")

CITIES = {
    "Lucknow": (26.8467, 80.9462),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
}
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WX_URL = "https://api.open-meteo.com/v1/forecast"
LV = {"low": ("#22C55E", "🟢"), "med": ("#FFB000", "🟠"), "high": ("#FF1744", "🔴")}

# ---------------------------------------------------------------- text
T = {
    "en": {
        "sub": "Air-quality risk planner for students with asthma",
        "city": "City", "lang": "Language",
        "tabs": ["🏠 Today", "📝 Exam Forecast", "🧬 My Triggers", "🏫 Teacher View", "🔬 Method"],
        "low": "LOW", "med": "MEDIUM", "high": "HIGH",
        "adv_low": "Air is fine today. Normal routine. Keep your inhaler with you, as always.",
        "adv_med": "Moderate risk. Avoid long hard exercise outdoors. Keep your inhaler handy.",
        "adv_high": "High risk. Prefer indoor PE, wear a mask outside, keep your inhaler with you and follow your doctor's action plan.",
        "t_low": "Normal outdoor class", "t_med": "Short outdoor activity only", "t_high": "PE indoors today",
        "why": "Why this score", "score": "Saans Score",
        "exam_pick": "Your exam date", "exam_day": "Exam-day risk",
        "exam_far": "This date is beyond the 7-day forecast. Check again closer to the exam.",
        "exam_plan": "Plan: carry your inhaler and your doctor's action plan, wear a mask while travelling, leave early.",
        "strip": "Next 7 days",
        "win": "Smart outdoor window", "win_best": "Cleanest 2 hours: {t} (PM2.5 about {v:.0f})",
        "win_avoid": "Worst 2 hours: {t} (PM2.5 about {v:.0f})",
        "wa": "Share on WhatsApp", "doc": "Download doctor-visit summary",
        "replay": "Backtest: replay of the last 60 days",
        "replay_txt": "On real past data, our score would have flagged {h} of {n} days as HIGH.",
        "replay_note": "This replays our score on real past air data. It is not a clinical validation.",
        "diary": "Symptom diary", "d_date": "Date", "d_sev": "How were you?", "save": "Save entry",
        "sev": ["0 · No symptoms", "1 · Mild (cough / wheeze)", "2 · Moderate (needed reliever)", "3 · Severe (needed urgent help)"],
        "demo_on": "Use DEMO data (synthetic)",
        "demo_tag": "DEMO DATA: synthetic diary with a PM2.5 link built in on purpose. For demonstration only.",
        "low_data": "Not enough data yet (n={n}). We need at least 10 entries before saying anything about triggers.",
        "found": "Possible personal trigger: {f} (rank correlation {r:+.2f}, n={n}).",
        "none": "No clear trigger found in your data so far (n={n}).",
        "caveat": "Correlation is not causation. Discuss any pattern with your doctor.",
        "conf": "Data confidence",
        "sev3": "Severe symptoms: follow your doctor's action plan and get urgent help. Emergency: call 112.",
        "teacher_note": "No medical details are shown in this view.",
        "download": "Download diary (CSV)", "none_yet": "No entries yet. Add one above or switch on DEMO data.",
        "disc": "Awareness and planning tool. It does not diagnose or treat. Always follow your doctor's asthma action plan. Emergency: call 112.",
        "err": "Could not load air-quality data. Check internet and try again.",
        "factors": {"pm25": "PM2.5", "pm10": "PM10", "o3": "Ozone", "hum": "Humidity", "temp": "Temperature"},
    },
    "hi": {
        "sub": "अस्थमा वाले छात्रों के लिए हवा के जोखिम का प्लानर",
        "city": "शहर", "lang": "भाषा",
        "tabs": ["🏠 आज", "📝 परीक्षा फोरकास्ट", "🧬 मेरे ट्रिगर", "🏫 टीचर व्यू", "🔬 तरीका"],
        "low": "कम", "med": "मध्यम", "high": "ज़्यादा",
        "adv_low": "आज हवा ठीक है। सामान्य दिनचर्या रखें। इनहेलर हमेशा की तरह साथ रखें।",
        "adv_med": "मध्यम जोखिम। बाहर लंबी कसरत से बचें। इनहेलर पास रखें।",
        "adv_high": "ज़्यादा जोखिम। PE इनडोर करें, बाहर मास्क पहनें, इनहेलर साथ रखें और डॉक्टर के एक्शन प्लान का पालन करें।",
        "t_low": "सामान्य आउटडोर क्लास", "t_med": "बाहर सिर्फ़ छोटी गतिविधि", "t_high": "आज PE इनडोर",
        "why": "यह स्कोर क्यों", "score": "साँस स्कोर",
        "exam_pick": "आपकी परीक्षा की तारीख", "exam_day": "परीक्षा के दिन का जोखिम",
        "exam_far": "यह तारीख 7 दिन के फोरकास्ट से बाहर है। परीक्षा के पास दोबारा देखें।",
        "exam_plan": "प्लान: इनहेलर और डॉक्टर का एक्शन प्लान साथ रखें, सफ़र में मास्क पहनें, जल्दी निकलें।",
        "strip": "अगले 7 दिन",
        "win": "बाहर जाने का स्मार्ट समय", "win_best": "सबसे साफ़ 2 घंटे: {t} (PM2.5 लगभग {v:.0f})",
        "win_avoid": "सबसे खराब 2 घंटे: {t} (PM2.5 लगभग {v:.0f})",
        "wa": "WhatsApp पर शेयर करें", "doc": "डॉक्टर विज़िट सारांश डाउनलोड करें",
        "replay": "बैकटेस्ट: पिछले 60 दिनों का रीप्ले",
        "replay_txt": "असली पुराने डेटा पर हमारा स्कोर {n} में से {h} दिनों को ज़्यादा जोखिम बताता।",
        "replay_note": "यह असली पुराने हवा-डेटा पर स्कोर का रीप्ले है, क्लिनिकल वैलिडेशन नहीं।",
        "diary": "लक्षण डायरी", "d_date": "तारीख", "d_sev": "आज कैसा रहा?", "save": "एंट्री सेव करें",
        "sev": ["0 · कोई लक्षण नहीं", "1 · हल्का (खाँसी / घरघराहट)", "2 · मध्यम (रिलीवर लेना पड़ा)", "3 · गंभीर (तुरंत मदद चाहिए थी)"],
        "demo_on": "DEMO डेटा इस्तेमाल करें (नकली)",
        "demo_tag": "DEMO डेटा: जानबूझकर PM2.5 से जुड़ा नकली डायरी डेटा। सिर्फ़ दिखाने के लिए।",
        "low_data": "अभी डेटा कम है (n={n})। ट्रिगर के बारे में कुछ कहने के लिए कम से कम 10 एंट्री चाहिए।",
        "found": "संभावित निजी ट्रिगर: {f} (रैंक सहसंबंध {r:+.2f}, n={n})।",
        "none": "अब तक आपके डेटा में कोई साफ़ ट्रिगर नहीं मिला (n={n})।",
        "caveat": "सहसंबंध का मतलब कारण नहीं होता। कोई भी पैटर्न डॉक्टर से ज़रूर बताएँ।",
        "conf": "डेटा भरोसा",
        "sev3": "गंभीर लक्षण: डॉक्टर के एक्शन प्लान का पालन करें और तुरंत मदद लें। इमरजेंसी: 112 पर कॉल करें।",
        "teacher_note": "इस व्यू में कोई मेडिकल जानकारी नहीं दिखती।",
        "download": "डायरी डाउनलोड करें (CSV)", "none_yet": "अभी कोई एंट्री नहीं। ऊपर जोड़ें या DEMO डेटा चालू करें।",
        "disc": "यह जागरूकता और प्लानिंग टूल है। यह निदान या इलाज नहीं करता। हमेशा डॉक्टर का अस्थमा एक्शन प्लान मानें। इमरजेंसी: 112।",
        "err": "हवा का डेटा लोड नहीं हो सका। इंटरनेट जाँचकर दोबारा कोशिश करें।",
        "factors": {"pm25": "PM2.5", "pm10": "PM10", "o3": "ओज़ोन", "hum": "नमी", "temp": "तापमान"},
    },
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Poppins', sans-serif; }
.stApp { background: radial-gradient(circle at 15% 0%, #2a0f1f 0%, #0A0A0F 45%); }
.block-container { padding-top: 1.2rem; max-width: 720px; }
.brand { font-size: 38px; font-weight: 800; line-height: 1.1;
  background: linear-gradient(90deg,#FF6A00,#FF2D87); -webkit-background-clip: text;
  -webkit-text-fill-color: transparent; }
.sub { opacity: .75; margin-bottom: 8px; }
.card { background: #15121C; border: 1px solid #2a2234; border-radius: 20px; padding: 16px 18px; margin: 10px 0; }
.big { font-size: 34px; font-weight: 800; }
.tag { display:inline-block; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:600;
  background: linear-gradient(90deg,#FF6A00,#FF2D87); color:#fff; }
.stButton>button, .stDownloadButton>button, div[data-testid="stFormSubmitButton"] button {
  background: linear-gradient(90deg,#FF6A00,#FF2D87); color:#fff; border:0; border-radius:14px; font-weight:700; }
.stTabs [data-baseweb="tab"] { font-weight:600; }
</style>
"""


# ---------------------------------------------------------------- data
def risk_parts(pm25, pm10, o3, hum, temp):
    """Transparent heuristic (not clinical). Max points: PM2.5 60, PM10 15, Ozone 10, Humidity 8, Cold 7."""
    return {
        "pm25": min(pm25 / 120, 1) * 60,
        "pm10": min(pm10 / 250, 1) * 15,
        "o3": min(max(o3 - 60, 0) / 100, 1) * 10,
        "hum": 8 if (hum >= 85 or hum <= 25) else 0,
        "temp": 7 if temp <= 10 else 0,
    }


PART_MAX = {"pm25": 60, "pm10": 15, "o3": 10, "hum": 8, "temp": 7}


def level(s):
    return "low" if s < 35 else "med" if s < 65 else "high"


def fetch_hourly(url, params):
    last = None
    for _ in range(3):
        try:
            j = requests.get(url, params=params, timeout=25).json()
        except Exception as e:
            last = str(e)
            time.sleep(1.5)
            continue
        if "hourly" in j:
            return j["hourly"]
        last = j.get("reason", str(j))
        time.sleep(1.5)
    raise RuntimeError(f"{url} failed: {last}")


@st.cache_data(ttl=3600, show_spinner=False)
def load(city):
    lat, lon = CITIES[city]
    common = {"latitude": lat, "longitude": lon, "past_days": 60, "forecast_days": 7, "timezone": "auto"}
    aq = fetch_hourly(AQ_URL, {**common, "hourly": "pm2_5,pm10,ozone"})
    try:
        wx = fetch_hourly(WX_URL, {**common, "hourly": "temperature_2m,relative_humidity_2m"})
    except Exception:
        wx = None
    a = pd.DataFrame(aq)
    if wx is None:
        a["temperature_2m"] = np.nan
        a["relative_humidity_2m"] = np.nan
        h = a
    else:
        h = a.merge(pd.DataFrame(wx), on="time", how="outer")
    h["time"] = pd.to_datetime(h["time"])
    h["date"] = h["time"].dt.date
    hourly = h.dropna(subset=["pm2_5"])[["time", "date", "pm2_5"]].reset_index(drop=True)
    d = h.groupby("date").agg(
        pm25=("pm2_5", "mean"), pm10=("pm10", "mean"), o3=("ozone", "max"),
        temp=("temperature_2m", "mean"), hum=("relative_humidity_2m", "mean"),
    ).reset_index()
    d = d.dropna(subset=["pm25", "pm10"]).copy()
    d["o3"] = d["o3"].fillna(0)
    d["temp"] = d["temp"].fillna(25)
    d["hum"] = d["hum"].fillna(50)
    d["wx_ok"] = wx is not None
    d["score"] = d.apply(lambda r: round(sum(risk_parts(r.pm25, r.pm10, r.o3, r.hum, r.temp).values())), axis=1)
    return d, hourly


def demo_diary(past):
    rng = np.random.default_rng(7)
    p = past.tail(45)
    z = (p.pm25 - p.pm25.mean()) / (p.pm25.std() + 1e-9)
    raw = 0.9 * z.values + 0.5 * rng.standard_normal(len(p))
    sev = np.digitize(raw, [0.3, 1.0, 1.8])
    return pd.DataFrame({"date": p.date.values, "severity": sev})


def find_triggers(diary, past):
    m = diary.merge(past, on="date")
    out = []
    if m["severity"].nunique() > 1:
        for col in ["pm25", "pm10", "o3", "hum", "temp"]:
            if m[col].nunique() > 1:
                out.append((col, m["severity"].rank().corr(m[col].rank())))
    out.sort(key=lambda x: -abs(x[1]))
    return len(m), out


def best_window(h, day, start=6, end=21, width=2):
    x = h[(h["date"] == day) & (h["time"].dt.hour >= start) & (h["time"].dt.hour <= end)]
    x = x.sort_values("time").reset_index(drop=True)
    if len(x) < width:
        return None
    roll = x["pm2_5"].rolling(width).mean()
    i, j = int(roll.idxmin()), int(roll.idxmax())

    def fmt(k):
        a = x["time"][k - width + 1]
        b = x["time"][k] + pd.Timedelta(hours=1)

        def hr(t):
            return f"{t.hour % 12 or 12} {'AM' if t.hour < 12 else 'PM'}"

        return f"{hr(a)}-{hr(b)}"

    return fmt(i), float(roll[i]), fmt(j), float(roll[j])


def doctor_report(diary, data, city, n, res, demo):
    m = diary.merge(data, on="date")
    names = {"pm25": "PM2.5", "pm10": "PM10", "o3": "Ozone", "hum": "Humidity", "temp": "Temperature"}
    L = ["SAANS FORECAST - SUMMARY FOR DOCTOR VISIT", "=" * 42]
    if demo:
        L.append("*** DEMO DATA: synthetic, not a real patient ***")
    L += [f"City (air data): {city}", f"Diary entries: {n}"]
    if n:
        L.append(f"Period: {m['date'].min()} to {m['date'].max()}")
        bad, ok = m[m["severity"] >= 2], m[m["severity"] <= 1]
        L.append(f"Days with moderate/severe symptoms (2-3): {len(bad)}")
        if len(bad) and len(ok):
            L.append(f"Average PM2.5 on those days: {bad.pm25.mean():.0f} ug/m3")
            L.append(f"Average PM2.5 on other days: {ok.pm25.mean():.0f} ug/m3")
    if n >= 10 and res:
        L.append("Rank correlation of symptom severity with daily air/weather:")
        L += [f"  - {names[c]}: {r:+.2f}" for c, r in res]
        L.append("(Correlation is not causation.)")
    else:
        L.append("Not enough entries (need 10+) to comment on triggers.")
    L += [
        "", "Questions to ask the doctor:",
        "1. Is my asthma action plan up to date?",
        "2. Do I need to change my reliever/controller use on high-pollution days?",
        "3. What should I do on exam days with bad air?",
        "4. When should I seek urgent help?",
        "", "This summary is self-reported and does not diagnose or treat anything.",
    ]
    return "\n".join(L)


# ---------------------------------------------------------------- html bits
def gauge(score, lv, label):
    c, ic = LV[lv]
    return (
        f'<div style="display:flex;justify-content:center;margin:8px 0">'
        f'<div style="width:230px;height:230px;border-radius:50%;'
        f'background:conic-gradient({c} {score * 3.6}deg,#241d2e 0);display:flex;align-items:center;'
        f'justify-content:center;box-shadow:0 0 45px {c}66">'
        f'<div style="width:178px;height:178px;border-radius:50%;background:#0A0A0F;display:flex;'
        f'flex-direction:column;align-items:center;justify-content:center">'
        f'<div style="font-size:58px;font-weight:800;line-height:1">{score}</div>'
        f'<div style="color:{c};font-weight:700;margin-top:4px">{ic} {label}</div>'
        f'</div></div></div>'
    )


def strip(df, exam=None):
    cells = ""
    for r in df.itertuples():
        c, ic = LV[level(r.score)]
        border = "2px solid #ffffff" if exam == r.date else f"1px solid {c}66"
        mark = "📝" if exam == r.date else "&nbsp;"
        cells += (
            f'<div style="min-width:80px;flex:1;text-align:center;padding:10px 4px;border-radius:16px;'
            f'background:#15121C;border:{border}">'
            f'<div style="font-size:12px;opacity:.7">{r.date.strftime("%a %d")}</div>'
            f'<div style="font-size:26px;font-weight:800;color:{c}">{r.score}</div>'
            f'<div style="font-size:18px">{ic}</div><div style="font-size:14px">{mark}</div></div>'
        )
    return f'<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:4px">{cells}</div>'


# ---------------------------------------------------------------- app
st.markdown(CSS, unsafe_allow_html=True)

if "diary" not in st.session_state:
    st.session_state.diary = []

c1, c2 = st.columns(2)
lang_choice = c1.radio("Language / भाषा", ["English", "हिन्दी"], horizontal=True)
L = "en" if lang_choice == "English" else "hi"
tx = T[L]
city = c2.selectbox(tx["city"], list(CITIES.keys()), index=0)

st.markdown('<div class="brand">🫁 Saans Forecast</div>', unsafe_allow_html=True)
st.markdown(f'<div class="sub">{tx["sub"]}</div>', unsafe_allow_html=True)

try:
    with st.spinner("..."):
        data, hourly = load(city)
except Exception as e:
    st.error(tx["err"])
    st.exception(e)
    st.stop()

if not data["wx_ok"].all():
    st.caption("Weather (humidity/temperature) unavailable right now. Score uses air-quality data only.")

today = pd.Timestamp.now(tz="Asia/Kolkata").date()
past = data[data["date"] < today].tail(60).reset_index(drop=True)
future = data[data["date"] >= today].head(7).reset_index(drop=True)
if future.empty:
    future = data.tail(1).reset_index(drop=True)
now = future.iloc[0]
now_score = int(now["score"])
now_lv = level(now_score)

tab_home, tab_exam, tab_trig, tab_teacher, tab_method = st.tabs(tx["tabs"])

# ---- Home
with tab_home:
    st.markdown(gauge(now_score, now_lv, tx[now_lv]), unsafe_allow_html=True)
    c, ic = LV[now_lv]
    st.markdown(
        f'<div class="card" style="border-color:{c}88">{ic} {tx["adv_" + now_lv]}</div>',
        unsafe_allow_html=True,
    )
    h_start = max(6, pd.Timestamp.now(tz="Asia/Kolkata").hour + 1) if now["date"] == today else 6
    wnd = best_window(hourly, now["date"], h_start)
    if wnd:
        st.markdown(
            f'<div class="card"><b>⏱️ {tx["win"]}</b><br>✅ {tx["win_best"].format(t=wnd[0], v=wnd[1])}'
            f'<br>⚠️ {tx["win_avoid"].format(t=wnd[2], v=wnd[3])}</div>',
            unsafe_allow_html=True,
        )
    m1, m2, m3 = st.columns(3)
    m1.metric("PM2.5", f"{now.pm25:.0f} µg/m³")
    m2.metric("PM10", f"{now.pm10:.0f} µg/m³")
    m3.metric(tx["factors"]["hum"], f"{now.hum:.0f}%")
    st.subheader(tx["why"])
    parts = risk_parts(now.pm25, now.pm10, now.o3, now.hum, now.temp)
    for k, v in parts.items():
        st.progress(min(v / PART_MAX[k], 1.0), text=f"{tx['factors'][k]}: {v:.0f} / {PART_MAX[k]}")
    st.subheader(tx["strip"])
    st.markdown(strip(future), unsafe_allow_html=True)

# ---- Exam
with tab_exam:
    exam = st.date_input(tx["exam_pick"], value=today + dt.timedelta(days=3), min_value=today)
    st.markdown(strip(future, exam), unsafe_allow_html=True)
    row = future[future["date"] == exam]
    if row.empty:
        st.info(tx["exam_far"])
    else:
        s = int(row.iloc[0]["score"])
        lv = level(s)
        c, ic = LV[lv]
        st.markdown(
            f'<div class="card" style="border-color:{c}88"><div>{tx["exam_day"]}</div>'
            f'<div class="big" style="color:{c}">{ic} {s} · {tx[lv]}</div>'
            f'<div style="margin-top:6px">{tx["exam_plan"]}</div></div>',
            unsafe_allow_html=True,
        )
    w2 = best_window(hourly, exam, 6)
    if w2 and not row.empty:
        st.markdown(
            f'<div class="card"><b>⏱️ {tx["win"]}</b><br>✅ {tx["win_best"].format(t=w2[0], v=w2[1])}'
            f'<br>⚠️ {tx["win_avoid"].format(t=w2[2], v=w2[3])}</div>',
            unsafe_allow_html=True,
        )
    st.subheader(tx["replay"])
    n_high = int((past["score"] >= 65).sum())
    st.write(tx["replay_txt"].format(h=n_high, n=len(past)))
    st.bar_chart(past.set_index("date")["score"], color="#FF6A00")
    st.caption(tx["replay_note"])

# ---- Triggers
with tab_trig:
    st.subheader(tx["diary"])
    use_demo = st.toggle(tx["demo_on"], value=False)
    with st.form("diary_form", clear_on_submit=True):
        d_date = st.date_input(tx["d_date"], value=today - dt.timedelta(days=1), max_value=today)
        d_sev = st.selectbox(tx["d_sev"], range(4), format_func=lambda i: tx["sev"][i])
        saved = st.form_submit_button(tx["save"])
    if saved:
        st.session_state.diary = [e for e in st.session_state.diary if e["date"] != d_date]
        st.session_state.diary.append({"date": d_date, "severity": int(d_sev)})
        if d_sev == 3:
            st.error(tx["sev3"])

    if use_demo:
        diary = demo_diary(past)
        st.markdown(f'<span class="tag">DEMO</span> {tx["demo_tag"]}', unsafe_allow_html=True)
    else:
        diary = pd.DataFrame(st.session_state.diary, columns=["date", "severity"])

    if diary.empty:
        st.info(tx["none_yet"])
    else:
        n, res = find_triggers(diary, data)
        st.write(f"**{tx['conf']}**")
        st.progress(min(n / 30, 1.0), text=f"n = {n} / 30")
        if n < 10 or not res:
            st.warning(tx["low_data"].format(n=n))
        else:
            for col, r in res:
                st.progress(min(abs(r), 1.0), text=f"{tx['factors'][col]}: {r:+.2f}")
            top, r = res[0]
            if abs(r) >= 0.3:
                st.success(tx["found"].format(f=tx["factors"][top], r=r, n=n))
            else:
                st.info(tx["none"].format(n=n))
            st.caption(tx["caveat"])
        st.download_button(tx["doc"], doctor_report(diary, data, city, n, res, use_demo), "doctor_visit_summary.txt", "text/plain")
        csv = diary.to_csv(index=False).encode()
        st.download_button(tx["download"], csv, "saans_diary.csv", "text/csv")

# ---- Teacher
with tab_teacher:
    c, ic = LV[now_lv]
    st.markdown(
        f'<div class="card" style="text-align:center;border:2px solid {c};box-shadow:0 0 35px {c}55">'
        f'<div style="font-size:64px">{ic}</div>'
        f'<div class="big" style="color:{c}">{tx[now_lv]}</div>'
        f'<div style="font-size:22px;font-weight:600;margin-top:8px">{tx["t_" + now_lv]}</div></div>',
        unsafe_allow_html=True,
    )
    w3 = best_window(hourly, now["date"], 6)
    msg = f"Saans Forecast {city} {now['date']:%d %b}: {tx[now_lv]} ({now_score}/100). {tx['t_' + now_lv]}."
    if w3:
        msg += f" Cleanest time: {w3[0]}."
    st.link_button("📲 " + tx["wa"], "https://wa.me/?text=" + quote(msg))
    st.caption(f"{city} · {now['date']:%d %b} · PM2.5 {now.pm25:.0f} µg/m³")
    st.caption(tx["teacher_note"])

# ---- Method
with tab_method:
    st.markdown(
        """
**Data (live, free):** Open-Meteo Air Quality API (PM2.5, PM10, ozone; CAMS model data) and Open-Meteo Weather API (temperature, humidity). Values are model estimates for the city centre, not a sensor in your classroom.

**Saans Score (0-100):** a transparent heuristic, not a clinical tool.
PM2.5 up to 60 pts, PM10 up to 15, ozone up to 10, extreme humidity 8, cold 7.
Levels: under 35 LOW, 35-64 MEDIUM, 65 and above HIGH.

**Reference levels (verify before quoting in the PDF):** India CPCB 24-hour PM2.5 standard 60 µg/m³; WHO 2021 guideline 15 µg/m³.

**Personal triggers:** Spearman-style rank correlation between daily symptom severity and that day's air/weather values. Needs at least 10 entries. Correlation is not causation.

**Backtest:** replays our score on the last 60 real days. It shows how often the alert would have fired. It does not prove medical accuracy.

**Not claimed:** diagnosis, treatment, or prediction of an individual asthma attack.
"""
    )

st.divider()
st.caption(tx["disc"])
