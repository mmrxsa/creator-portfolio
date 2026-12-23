import streamlit as st
import pandas as pd
import numpy as np
import requests
import itertools
import os
from datetime import datetime

st.set_page_config(
    page_title="ผลลัพธ์การจัดพอร์ต - Creator Portfolio",
    layout="wide",
    initial_sidebar_state="collapsed"
)

CSV_CREATORS = "creators_th.csv"
CSV_VIDEOS = "videos_cache.csv"

# ---------------------------------------------------
# 1. ฟังก์ชันจัดการ API และโหลดข้อมูล
# ---------------------------------------------------
def get_api_key() -> str:
    try:
        return st.secrets["SCRAPECREATORS_API_KEY"]
    except Exception:
        return ""

def load_creators() -> pd.DataFrame:
    if os.path.exists(CSV_CREATORS):
        return pd.read_csv(CSV_CREATORS)
    return pd.DataFrame(columns=["username", "nickname", "category", "followers", "total_likes", "fee", "avatar"])

def load_video_cache() -> pd.DataFrame:
    if os.path.exists(CSV_VIDEOS):
        return pd.read_csv(CSV_VIDEOS)
    return pd.DataFrame(columns=["username", "video_id", "views", "likes", "comments", "shares", "fetched_at"])

def save_video_cache(df: pd.DataFrame):
    df.to_csv(CSV_VIDEOS, index=False)

def fetch_tiktok_videos(username: str, api_key: str, max_videos: int = 30) -> list[dict]:
    """ดึงข้อมูลวิดีโอล่าสุดจาก ScrapeCreators API แบบวนลูป Pagination"""
    headers = {"x-api-key": api_key}
    candidate_urls = [
        "https://api.scrapecreators.com/v3/tiktok/profile/videos",
        "https://api.scrapecreators.com/v1/tiktok/profile-videos",
        "https://api.scrapecreators.com/v1/tiktok/user/posts",
        "https://api.scrapecreators.com/v1/tiktok/profile/videos",
    ]

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    videos = []
    seen_ids = set()
    cursor = None
    working_url = None

    for _ in range(5):
        params = {"handle": username}
        if cursor is not None:
            params["max_cursor"] = cursor

        data = None
        last_status = None
        urls_to_try = [working_url] if working_url else candidate_urls

        for url in urls_to_try:
            try:
                res = requests.get(url, headers=headers, params=params, timeout=25)
                last_status = res.status_code
                if res.status_code == 200:
                    data = res.json()
                    working_url = url
                    break
            except Exception:
                continue

        if data is None:
            if not videos:
                st.warning(f"API แจ้งเตือน ({last_status}) สำหรับวิดีโอของ @{username}")
            break

        items = data.get("aweme_list") or data.get("itemList") or data.get("videos") or data.get("data", [])
        if isinstance(items, dict):
            items = items.get("videos") or items.get("aweme_list") or items.get("itemList") or []

        if not items:
            break

        for item in items:
            if item.get("is_top") == 1 or item.get("isPinnedItem") is True:
                continue

            vid = str(item.get("aweme_id") or item.get("id") or "")
            if not vid or vid in seen_ids:
                continue
            seen_ids.add(vid)

            stats = item.get("statistics") or item.get("stats") or {}
            videos.append({
                "username": username,
                "video_id": vid,
                "views": int(stats.get("play_count", stats.get("playCount", 0)) or 0),
                "likes": int(stats.get("digg_count", stats.get("diggCount", 0)) or 0),
                "comments": int(stats.get("comment_count", stats.get("commentCount", 0)) or 0),
                "shares": int(stats.get("share_count", stats.get("shareCount", 0)) or 0),
                "fetched_at": now_str,
            })

            if len(videos) >= max_videos:
                return videos

        has_more = data.get("has_more", data.get("hasMore", False))
        next_cursor = data.get("max_cursor") or data.get("cursor") or data.get("min_cursor")
        if not has_more or not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor

    return videos

# ---------------------------------------------------
# 2. ส่วนหัวเว็บและแถบปุ่มนำทาง (เอาปุ่มดึงข้อมูลออก)
# ---------------------------------------------------
st.title("🏆 ผลลัพธ์การจัดพอร์ต KOL (Portfolio Optimization)")

creators_df = load_creators()
api_key = get_api_key()
selected_kols = st.session_state.get("selected_kols", [])
brief = st.session_state.get("campaign_brief", {})

if creators_df.empty or not selected_kols or not brief:
    st.warning("ไม่พบข้อมูลที่เลือกหรือบรีฟแคมเปญ กรุณาเริ่มจากหน้าแรกและกรอกบรีฟก่อน")
    st.stop()

budget = brief["budget"]
target_count = brief["target_kol_count"]
target_followers = brief["target_followers"]
w_views = brief["w_views"]
w_er = brief["w_er"]
risk_level = brief["risk_level"]

st.caption(
    f"**สรุปบรีฟ:** งบประมาณ ฿{budget:,}  |  "
    f"จำนวนที่ต้องการ {target_count} คน  |  "
    f"เป้าหมายผู้ติดตามรวม {target_followers:,} คน  |  "
    f"สูตรคะแนน: Views {int(w_views*100)}% / ER {int(w_er*100)}%  |  "
    f"ความเสี่ยง: {risk_level.upper()}"
)

nav1, nav2, _ = st.columns([1.2, 1.4, 5.4])
with nav1:
    if st.button("← หน้าแรก", use_container_width=True):
        st.switch_page("app.py")
with nav2:
    if st.button("← แก้ไขบรีฟ", use_container_width=True):
        st.switch_page("pages/1_campaign_brief.py")

st.divider()

# ---------------------------------------------------
# 3. โหลดข้อมูลวิดีโอจากแคช หรือดึงอัตโนมัติเฉพาะคนที่ยังไม่มีข้อมูล
# ---------------------------------------------------
video_cache = load_video_cache()
missing_users = [u for u in selected_kols if u not in video_cache["username"].values]

if missing_users:
    if not api_key:
        st.error("ไม่พบ API Key ในไฟล์ .streamlit/secrets.toml")
    else:
        with st.spinner(f"กำลังดึงข้อมูลวิดีโอเพิ่มเติม {len(missing_users)} คน (จากที่เลือกทั้งหมด {len(selected_kols)} คน)..."):
            new_rows = []
            for u in missing_users:
                vids = fetch_tiktok_videos(u, api_key, max_videos=30)
                if vids:
                    new_rows.extend(vids)
                    video_cache = video_cache[video_cache["username"] != u]
            if new_rows:
                video_cache = pd.concat([video_cache, pd.DataFrame(new_rows)], ignore_index=True)
                save_video_cache(video_cache)

selected_videos = video_cache[video_cache["username"].isin(selected_kols)].copy()
if selected_videos.empty:
    st.warning("ยังไม่มีข้อมูลวิดีโอสำหรับครีเอเตอร์ที่เลือก กรุณาตรวจสอบ API Key")
    st.stop()

# ---------------------------------------------------
# 4. คำนวณตัวแปรรายบุคคลตามบรีฟ (Performance Score & Risk CV)
# ---------------------------------------------------
rows = []
for u in selected_kols:
    vdf = selected_videos[selected_videos["username"] == u]
    c_row = creators_df[creators_df["username"] == u].iloc[0]
    if vdf.empty:
        continue

    views_clean = vdf["views"].replace(0, np.nan)
    er_series = ((vdf["likes"] + vdf["comments"] + vdf["shares"]) / views_clean) * 100

    avg_views = float(vdf["views"].mean())
    std_views = float(vdf["views"].std(ddof=1)) if len(vdf) > 1 else 0.0
    cv_risk = (std_views / avg_views) if avg_views > 0 else 0.0
    avg_er = float(er_series.mean()) if not er_series.dropna().empty else 0.0

    rows.append({
        "avatar": c_row.get("avatar", ""),
        "username": u,
        "nickname": c_row.get("nickname", u),
        "category": c_row.get("category", ""),
        "followers": int(c_row.get("followers", 0) or 0),
        "fee": float(c_row.get("fee", 0) or 0),
        "videos_count": len(vdf),
        "avg_views": avg_views,
        "avg_er": avg_er,
        "cv_risk": cv_risk,
    })

res_df = pd.DataFrame(rows)
if res_df.empty:
    st.warning("ไม่สามารถคำนวณผลลัพธ์ได้ กรุณาลองรีเฟรชหน้าเว็บใหม่อีกครั้ง")
    st.stop()

max_v = res_df["avg_views"].max() or 1
max_er = res_df["avg_er"].max() or 1
res_df["perf_score"] = ((res_df["avg_views"] / max_v) * (w_views * 100)) + ((res_df["avg_er"] / max_er) * (w_er * 100))

if risk_level == "low":
    res_df["port_utility"] = res_df["perf_score"] / (1 + (res_df["cv_risk"] * 1.5))
elif risk_level == "high":
    res_df["port_utility"] = res_df["perf_score"]
else:
    res_df["port_utility"] = res_df["perf_score"] / (1 + (res_df["cv_risk"] * 0.6))

res_df = res_df.sort_values("port_utility", ascending=False).reset_index(drop=True)

# ---------------------------------------------------
# 5. ค้นหาพอร์ตที่เหมาะสมที่สุด (ไม่เกินงบ & ตรงจำนวนคน)
# ---------------------------------------------------
k = min(target_count, len(res_df))
best_combo = None
best_score = -1
feasible_found = False

if len(res_df) <= 20:
    combos = list(itertools.combinations(res_df.index.tolist(), k))
    for idxs in combos:
        sub = res_df.loc[list(idxs)]
        tot_fee = sub["fee"].sum()
        tot_fol = sub["followers"].sum()
        if tot_fee <= budget:
            feasible_found = True
            fol_bonus = 1.05 if tot_fol >= target_followers else 1.0
            score = sub["port_utility"].mean() * fol_bonus
            if score > best_score:
                best_score = score
                best_combo = list(idxs)

if not best_combo:
    best_combo = res_df.head(k).index.tolist()

port_df = res_df.loc[best_combo].copy().reset_index(drop=True)
total_port_fee = port_df["fee"].sum()
port_df["budget_share"] = (port_df["fee"] / total_port_fee * 100) if total_port_fee > 0 else (100 / len(port_df))

# ---------------------------------------------------
# 6. แสดงผลลัพธ์พอร์ตที่แนะนำ (Executive Summary)
# ---------------------------------------------------
if not feasible_found:
    st.warning(f"⚠️ ไม่มีชุดครีเอเตอร์ {k} คนที่ค่าตัวรวมไม่เกินงบ ฿{budget:,} ระบบจึงแสดงชุดที่คะแนนความคุ้มค่าสูงสุดแทน")

m1, m2, m3, m4 = st.columns(4)
with m1:
    with st.container(border=True, height=130):
        st.metric("💰 งบประมาณที่ใช้รวม", f"฿{total_port_fee:,.0f}", f"จากงบ ฿{budget:,}")
with m2:
    with st.container(border=True, height=130):
        st.metric("🌟 ผู้ติดตามรวมในพอร์ต", f"{int(port_df['followers'].sum()):,} คน")
with m3:
    with st.container(border=True, height=130):
        st.metric("📈 Performance Score เฉลี่ย", f"{port_df['perf_score'].mean():.1f} / 100")
with m4:
    with st.container(border=True, height=130):
        st.metric("🛡️ Risk (CV) เฉลี่ยของพอร์ต", f"{port_df['cv_risk'].mean():.2f}")

st.subheader("✨ พอร์ตครีเอเตอร์ที่แนะนำ")

col_tbl, col_chart = st.columns([3, 2])
with col_tbl:
    st.dataframe(
        port_df[["avatar", "username", "category", "followers", "perf_score", "cv_risk", "fee", "budget_share"]],
        column_config={
            "avatar": st.column_config.ImageColumn("โปรไฟล์", width="small"),
            "username": "Username",
            "category": "หมวดหมู่",
            "followers": st.column_config.NumberColumn("ผู้ติดตาม", format="localized"),
            "perf_score": st.column_config.NumberColumn("Score", format="%.1f"),
            "cv_risk": st.column_config.NumberColumn("Risk (CV)", format="%.2f"),
            "fee": st.column_config.NumberColumn("ค่าตัว (บาท)", format="฿%,d"),
            "budget_share": st.column_config.NumberColumn("สัดส่วนงบ", format="%.1f%%"),
        },
        hide_index=True,
        use_container_width=True,
    )
with col_chart:
    st.markdown("**สัดส่วนการใช้งบประมาณในพอร์ต (%)**")
    st.bar_chart(port_df.set_index("username")["budget_share"])

st.divider()

# ---------------------------------------------------
# 7. รายละเอียดเบื้องหลัง (กดเปิดดูได้เมื่อต้องการ)
# ---------------------------------------------------
with st.expander("🔍 ดูรายละเอียดการวิเคราะห์ครีเอเตอร์ทั้งหมด (Performance Score & Risk CV)", expanded=False):
    st.dataframe(
        res_df[["avatar", "username", "category", "videos_count", "avg_views", "avg_er", "perf_score", "cv_risk", "fee"]],
        column_config={
            "avatar": st.column_config.ImageColumn("โปรไฟล์", width="small"),
            "username": "Username",
            "category": "หมวดหมู่",
            "videos_count": st.column_config.NumberColumn("จำนวนคลิป", format="%d"),
            "avg_views": st.column_config.NumberColumn("ยอดวิวเฉลี่ย", format="localized"),
            "avg_er": st.column_config.NumberColumn("ER เฉลี่ย (%)", format="%.2f%%"),
            "perf_score": st.column_config.NumberColumn("Performance Score", format="%.1f"),
            "cv_risk": st.column_config.NumberColumn("Risk (CV)", format="%.2f"),
            "fee": st.column_config.NumberColumn("ค่าตัว (บาท)", format="฿%,d"),
        },
        hide_index=True,
        use_container_width=True,
    )

    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**เปรียบเทียบ Performance Score (ยิ่งสูงยิ่งดี)**")
        st.bar_chart(res_df.set_index("username")["perf_score"])
    with g2:
        st.markdown("**เปรียบเทียบ Risk - ค่า CV ของยอดวิว (ยิ่งต่ำยิ่งสม่ำเสมอ)**")
        st.bar_chart(res_df.set_index("username")["cv_risk"])