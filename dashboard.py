import hashlib
import secrets

import pandas as pd
import requests
import streamlit as st

import database
from datetime import datetime, timezone

from news_data import generate_news

CATEGORIES = ["All", "Technology", "Business", "Science", "Sports", "World"]

st.set_page_config(page_title="The Daily Brief", page_icon="📰", layout="wide")
database.init_db()

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Abril+Fatface&family=Old+Standard+TT:ital,wght@0,400;0,700;1,400&display=swap');
.stApp{background:radial-gradient(ellipse at center,#F3EAD3 0%,#E6D6B3 100%);color:#2B2118}
.block-container{max-width:100%;padding:2.5rem 3rem 2rem}
h1,h2,h3,h4,p,li,label,span,div{font-family:'Old Standard TT',Georgia,serif}
.mast{text-align:center;border-top:5px solid #2B2118;border-bottom:5px double #2B2118;padding:14px 0 10px}
.mast h1{font-family:'Abril Fatface',serif;font-weight:400;letter-spacing:2px;text-transform:uppercase;font-size:clamp(34px,8vw,76px);margin:0;padding:0;line-height:1.1;color:#2B2118}
.mast p{font-style:italic;margin:4px 0 0;color:#5A3A22}
.edition{display:flex;justify-content:space-between;border-bottom:2px solid #2B2118;padding:5px 2px;font-size:13px;font-variant:small-caps;letter-spacing:1px}
.ticker{border-bottom:1px solid #2B2118;padding:8px 0;margin-bottom:12px}
.ticker b{background:#8B3A1E;color:#F3EAD3;padding:2px 10px;margin-right:8px;letter-spacing:1px}
.story{border-top:2px solid #2B2118;padding:10px 0 18px}
.story h3{font-family:'Abril Fatface',serif;font-weight:400;font-size:22px;line-height:1.25;margin:4px 0;padding:0}
.lead h3{font-size:clamp(28px,5vw,46px)}
.lead p::first-letter{float:left;font-family:'Abril Fatface',serif;font-size:3.2em;line-height:.85;padding:4px 8px 0 0;color:#8B3A1E}
.meta{color:#5A3A22;font-size:13px;font-style:italic}
.kicker{color:#8B3A1E;font-weight:700;font-size:14px;letter-spacing:2px;text-transform:uppercase}
div[data-testid="stMetric"]{border:1px solid #2B2118;padding:8px 12px;background:rgba(255,250,235,.55)}
.vt-wrap{max-height:420px;overflow:auto;border:1px solid #2B2118;margin-bottom:1rem}
.vt{width:100%;border-collapse:collapse;font-size:13px;background:#F3EAD3;color:#2B2118}
.vt th{position:sticky;top:0;background:#8B3A1E !important;color:#F3EAD3 !important;text-align:left !important;padding:7px 10px;letter-spacing:1px;text-transform:uppercase;font-size:12px}
.vt td{padding:6px 10px;border-top:1px solid #C9B88F !important;color:#2B2118}
.vt tr:nth-child(even) td{background:#EADFC4}
button[kind="secondary"],button[kind="secondaryFormSubmit"]{border:1px solid #2B2118;background:#F3EAD3;color:#2B2118;border-radius:2px}
button[kind="secondary"]:hover,button[kind="secondaryFormSubmit"]:hover{background:#8B3A1E;color:#F3EAD3;border-color:#8B3A1E}
.story h3,.story p,.lead h3{color:#2B2118 !important}
.story .kicker{color:#8B3A1E !important}
.story .meta{color:#5A3A22 !important}
div[data-testid="stDialog"]{align-items:center !important;justify-content:center !important}
div[data-testid="stDialog"] div[role="dialog"]{margin:auto !important;max-width:380px;background:#F3EAD3;border:2px solid #2B2118;color:#2B2118}
div[data-testid="stDialog"] div[role="dialog"] *{color:#2B2118}
div[data-testid="stDialog"] button[aria-label="Close"] svg{color:#2B2118;fill:#2B2118}
</style>""", unsafe_allow_html=True)

st.markdown(
    '<div class="mast"><h1>The Daily Brief</h1><p>A protected news feed, with every request checked at the gate</p></div>'
    f'<div class="edition"><span>Vol. XII</span><span>{datetime.now().strftime("%A, %d %B %Y")}</span><span>Price: Two Cents</span></div>'
    '<div class="ticker"><b>LIVE</b>Keys verified, input validated, 5 requests per user each minute</div>',
    unsafe_allow_html=True)

counters = st.empty()  # filled at the end, so it includes the latest request


def time_ago(iso):
    minutes = int((datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() // 60)
    return f"{minutes} min ago" if minutes < 60 else f"{minutes // 60} h ago"


def build_feed(category, count=10):
    items, seen = [], set()
    for _ in range(count * 6):
        item = generate_news(category)
        if item["headline"] not in seen:
            seen.add(item["headline"])
            items.append(item)
        if len(items) == count:
            break
    return items


def story(item, lead=False):
    summary = f"<p>{item['summary']}</p>"
    st.markdown(
        f'<div class="story {"lead" if lead else ""}"><div class="kicker">{item["category"]}</div>'
        f'<h3>{item["headline"]}</h3>{summary}'
        f'<div class="meta">{item["source"]} | {item["location"]} | {time_ago(item["published_at"])} | '
        f'{item["views"]:,} sample views | {max(1, len(item["summary"].split()) // 25)} min read</div></div>',
        unsafe_allow_html=True)


@st.dialog("Status")
def show_result(code, payload):
    if code == 200:
        used = payload.get("rate_limit", {}).get("requests_used_in_current_minute")
        message = "Request accepted." + (f" {used} of 5 requests used." if used else "")
        st.success(f"HTTP {code}")
    elif code == 429:
        message = "Rate limit hit. Please wait a minute before sending more requests."
        st.warning(f"HTTP {code}")
    else:
        message = payload.get("error", "Request rejected.")
        st.error(f"HTTP {code}")
    st.write(message)


front, desk, log = st.tabs(["Front page", "API control room", "Activity log"])

with front:
    category = st.radio("Section", CATEGORIES, horizontal=True, label_visibility="collapsed")
    refresh = st.button("Refresh headlines")
    feeds = st.session_state.setdefault("feeds", {})
    if refresh or category not in feeds:
        feeds[category] = build_feed(category)
    first, *rest = feeds[category]
    story(first, lead=True)
    columns = st.columns(3)
    for i, item in enumerate(rest):
        with columns[i % 3]:
            story(item)
    st.caption("All headlines are randomly generated sample content.")

with desk:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Get an API key")
        with st.form("create_key_form"):
            username = st.text_input("User name", placeholder="e.g. User 1")
            create = st.form_submit_button("Generate API key")
        if create:
            if not username.strip():
                st.error("Enter a user name first.")
            else:
                raw_key = "news_" + secrets.token_urlsafe(24)
                database.add_api_key(username.strip(), hashlib.sha256(raw_key.encode()).hexdigest())
                st.session_state["new_api_key"] = raw_key
        if st.session_state.get("new_api_key"):
            st.code(st.session_state["new_api_key"])
            st.warning("Copy this key now. It is lost when you refresh the page.")
    with right:
        st.subheader("Send a test request")
        with st.form("api_test_form"):
            api_url = st.text_input("API URL", "http://127.0.0.1:8000/news")
            api_key = st.text_input("API key", type="password")
            body = st.text_area("Request body (JSON)", '{"category": "Technology"}')
            send = st.form_submit_button("Send request")
        st.caption('To test a 400 error, send {"category": 123} or broken JSON.')
        if send:
            try:
                response = requests.post(
                    api_url, data=body.encode("utf-8"), timeout=5,
                    headers={"X-API-Key": api_key, "Content-Type": "application/json"})
                show_result(response.status_code, response.json())
            except (requests.RequestException, ValueError) as exc:
                st.error(f"Could not get a reply. Check that the API is running. {exc}")

with log:
    for title, rows, empty in [
        ("Recent requests", database.get_logs(100), "No requests yet. Send one from the control room."),
        ("API users", database.list_api_keys(), "No users yet. Generate a key in the control room."),
    ]:
        st.subheader(title)
        if rows:
            table = pd.DataFrame([dict(r) for r in rows]).to_html(index=False, border=0, classes="vt")
            st.markdown(f'<div class="vt-wrap">{table}</div>', unsafe_allow_html=True)
        else:
            st.info(empty)

stats = database.get_stats()
with counters.container():
    for col, (label, key) in zip(st.columns(5), [
            ("Total requests", "total"), ("Successful", "successful"), ("Invalid", "invalid"),
            ("Rate limited", "limited"), ("Active users", "users")]):
        col.metric(label, stats[key])