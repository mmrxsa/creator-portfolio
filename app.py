import streamlit.components.v1 as components
import streamlit as st
import pandas as pd
import requests
import os
import re
import time
from datetime import datetime

# ตั้งค่าหน้าเว็บ (ซ่อน Sidebar โดยค่าเริ่มต้น)
st.set_page_config(
    page_title="Creator Portfolio - หน้าแรก",
    layout="wide",
    initial_sidebar_state="collapsed"
)

CSV_FILE = "creators_th.csv"
AUTO_UPDATE_HOURS = 24  # อัปเดตข้อมูลจริงอัตโนมัติทุก ๆ 24 ชั่วโมง

# ---------------------------------------------------
# 1. ฟังก์ชันจัดการ API และดึงข้อมูลจริง
# ---------------------------------------------------
def get_api_key() -> str:
    try:
        return st.secrets["SCRAPECREATORS_API_KEY"]
    except Exception:
        return ""

def extract_username(text: str) -> str:
    text = text.strip()
    match = re.search(r"@([a-zA-Z0-9._]+)", text)
    return match.group(1) if match else text.replace("@", "")

def fetch_real_tiktok_profile(username: str, api_key: str) -> dict | None:
    url = "https://api.scrapecreators.com/v1/tiktok/profile"
    headers = {"x-api-key": api_key}
    params = {"handle": username}

    try:
        res = requests.get(url, headers=headers, params=params, timeout=20)
        if res.status_code != 200:
            return None

        data = res.json()
        user = data.get("user", {})
        stats = data.get("stats", {})

        if not user and "data" in data:
            user = data["data"].get("user", {})
            stats = data["data"].get("stats", {})

        return {
            "nickname": user.get("nickname", username),
            "avatar": user.get("avatarLarger") or user.get("avatarMedium") or user.get("avatarThumb") or "",
            "followers": int(stats.get("followerCount", 0) or 0),
            "total_likes": int(stats.get("heartCount", stats.get("heart", 0)) or 0),
        }
    except Exception:
        return None

# ---------------------------------------------------
# 2. ฟังก์ชันจัดการไฟล์ CSV และระบบอัปเดตอัตโนมัติ
# ---------------------------------------------------
@st.cache_data
def load_creators() -> pd.DataFrame:
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        for col, default in [("nickname", ""), ("avatar", ""), ("followers", 0), ("total_likes", 0), ("fee", 0)]:
            if col not in df.columns:
                df[col] = default
        return df
    return pd.DataFrame(columns=["username", "nickname", "category", "followers", "total_likes", "fee", "avatar"])

def save_creators(df: pd.DataFrame):
    df.to_csv(CSV_FILE, index=False)
    load_creators.clear()

def get_last_updated_text() -> str:
    if os.path.exists(CSV_FILE):
        ts = os.path.getmtime(CSV_FILE)
        return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M น.")
    return "ยังไม่มีข้อมูล"

def auto_update_if_needed(api_key: str):
    if not api_key or not os.path.exists(CSV_FILE):
        return
    file_age_hours = (time.time() - os.path.getmtime(CSV_FILE)) / 3600
    if file_age_hours >= AUTO_UPDATE_HOURS:
        df_current = load_creators()
        if df_current.empty:
            return
        with st.spinner("กำลังอัปเดตข้อมูลครีเอเตอร์ล่าสุดจาก TikTok..."):
            updated_rows = []
            for _, row in df_current.iterrows():
                info = fetch_real_tiktok_profile(row["username"], api_key)
                if info:
                    row["nickname"] = info["nickname"]
                    row["avatar"] = info["avatar"]
                    row["followers"] = info["followers"]
                    row["total_likes"] = info["total_likes"]
                updated_rows.append(row)
            save_creators(pd.DataFrame(updated_rows))

# ---------------------------------------------------
# 3. โหลดข้อมูลและรันอัปเดตอัตโนมัติ (เบื้องหลัง)
# ---------------------------------------------------
api_key = get_api_key()
auto_update_if_needed(api_key)
df = load_creators()

# ---------------------------------------------------
# 4. ส่วนหัวเว็บ + ป้ายสถานะข้อมูล (Data Freshness)
# ---------------------------------------------------
st.title("✨ Creator Portfolio: ครีเอเตอร์ไทย")
st.caption(f"ข้อมูลจริงจาก TikTok ผ่าน ScrapeCreators API  |  🕒 อัปเดตล่าสุด: {get_last_updated_text()}")

# ---------------------------------------------------
# 5. การ์ดสรุปภาพรวม (KPI Cards)
# ---------------------------------------------------
total_kols = len(df)
total_videos_est = total_kols * 30

k1, k2 = st.columns(2)
with k1:
    with st.container(border=True):
        st.metric(label="👥 จำนวน KOL ในระบบทั้งหมด", value=f"{total_kols:,} คน")
with k2:
    with st.container(border=True):
        st.metric(label="🎬 จำนวนวิดีโอรวม (สูงสุด 30 คลิป/คน)", value=f"{total_videos_est:,} คลิป")

# ---------------------------------------------------
# 6. ส่วนครีเอเตอร์แนะนำประจำช่วงเวลา
# ---------------------------------------------------
now = datetime.now()
time_seed = int(now.strftime("%Y%m%d%H"))
time_label = now.strftime("%d/%m/%Y %H:00 น.")

st.subheader(f"🔥 ครีเอเตอร์แนะนำประจำช่วงเวลา ({time_label})")

if not df.empty:
    sample_n = min(3, len(df))
    rec_df = df.sample(n=sample_n, random_state=time_seed)

    cols = st.columns(sample_n)
    for col, (_, row) in zip(cols, rec_df.iterrows()):
        with col:
            with st.container(border=True):
                c_img, c_info = st.columns([1, 2])
                with c_img:
                    if pd.notna(row["avatar"]) and str(row["avatar"]).startswith("http"):
                        st.image(row["avatar"], use_container_width=True)
                    else:
                        st.write("👤")
                with c_info:
                    display_name = row["nickname"] if pd.notna(row["nickname"]) and row["nickname"] else row["username"]
                    st.markdown(f"**{display_name}**")
                    st.caption(f"@{row['username']} • {row['category']}")
                    st.write(f"👥 {int(row['followers']):,} ผู้ติดตาม")
                    st.write(f"💰 ฿{int(row['fee']):,}")
else:
    st.info("ยังไม่มีข้อมูลครีเอเตอร์ กดเพิ่มครีเอเตอร์ด้านล่างได้เลย")

st.divider()

# ---------------------------------------------------
# 7. ส่วนค้นหาและกรองหมวดหมู่
# ---------------------------------------------------
st.subheader("📋 รายชื่อครีเอเตอร์ไทยในระบบ")

f1, f2 = st.columns([2, 2])
with f1:
    search = st.text_input("🔍 ค้นหาชื่อบัญชี", placeholder="พิมพ์ Username หรือชื่อ...")
with f2:
    categories = sorted(df["category"].dropna().unique().tolist()) if not df.empty else []
    selected_cats = st.multiselect(
        "กรองตามหมวดหมู่",
        categories,
        default=[],
        placeholder="เลือกหมวดหมู่ (ไม่เลือก = แสดงทั้งหมด)"
    )

filtered_df = df.copy()
if selected_cats:
    filtered_df = filtered_df[filtered_df["category"].isin(selected_cats)]
if search:
    filtered_df = filtered_df[
        filtered_df["username"].str.contains(search, case=False, na=False)
        | filtered_df["nickname"].astype(str).str.contains(search, case=False, na=False)
    ]

filtered_df = filtered_df.reset_index(drop=True)

# เพิ่มคอลัมน์ลิงก์ TikTok
filtered_df["tiktok_url"] = "https://www.tiktok.com/@" + filtered_df["username"].astype(str)

st.caption("💡 ติ๊กถูกหน้าแถวที่ต้องการ เพื่อส่งต่อรายชื่อไปหน้ากรอกบรีฟแคมเปญ (คลิกที่ Username เพื่อเปิดโปรไฟล์ TikTok)")

event = st.dataframe(
    filtered_df[["avatar", "tiktok_url", "nickname", "category", "followers", "total_likes", "fee"]],
    column_config={
        "avatar": st.column_config.ImageColumn("โปรไฟล์", width="small"),
        "tiktok_url": st.column_config.LinkColumn(
            "Username",
            display_text=r"https://www\.tiktok\.com/@(.*)",
            help="คลิกเพื่อเปิดโปรไฟล์ TikTok",
        ),
        "nickname": "ชื่อบัญชี",
        "category": "หมวดหมู่",
        "followers": st.column_config.NumberColumn("ผู้ติดตาม", format="localized"),
        "total_likes": st.column_config.NumberColumn("ถูกใจรวม", format="localized"),
        "fee": st.column_config.NumberColumn("ค่าตัว (บาท)", format="฿%,d"),
    },
    hide_index=True,
    use_container_width=True,
    on_select="rerun",
    selection_mode="multi-row",
)

# ---------------------------------------------------
# 8. ส่วนเชื่อมไปหน้า 2: กรอกบรีฟแคมเปญ
# ---------------------------------------------------
selected_rows = event.selection.rows
selected_kols = filtered_df.iloc[selected_rows]["username"].tolist() if selected_rows else []

with st.container(border=True):
    a1, a2 = st.columns([3, 1])
    with a1:
        if selected_kols:
            names_text = ", ".join([f"@{u}" for u in selected_kols])
            st.markdown(f"**เลือกแล้ว {len(selected_kols)} คน:** {names_text}")
        else:
            st.markdown("**ยังไม่ได้เลือกครีเอเตอร์** (ติ๊กถูกหน้าชื่อในตารางด้านบนเพื่อเลือก)")
    with a2:
        go_btn = st.button(
            "ไปหน้ากรอกบรีฟแคมเปญ →",
            type="primary",
            use_container_width=True,
            disabled=(len(selected_kols) == 0),
        )

    if go_btn and selected_kols:
        st.session_state["selected_kols"] = selected_kols
        st.switch_page("pages/1_campaign_brief.py")

# ---------------------------------------------------
# 9. ส่วนเพิ่มครีเอเตอร์ใหม่ (ดึงข้อมูลจริงทันทีตอนกดบันทึก)
# ---------------------------------------------------
with st.expander("➕ เพิ่มครีเอเตอร์ใหม่ (ดึงข้อมูลจริงจาก TikTok)", expanded=False):
    # ล้างค่าก่อนสร้าง widget หากบันทึกสำเร็จจากรอบก่อนหน้า
    if st.session_state.pop("clear_add_form", False):
        st.session_state["add_input_key"] = ""
        st.session_state["add_fee_key"] = ""

    # แสดงข้อความแจ้งเตือนหลังบันทึกสำเร็จ (ถ้ามี)
    if "add_msg" in st.session_state:
        st.success(st.session_state.pop("add_msg"))

    for k, default in [("add_input_key", ""), ("add_fee_key", "")]:
        if k not in st.session_state:
            st.session_state[k] = default

    with st.form("add_creator_form", clear_on_submit=False):
        c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
        with c1:
            new_input = st.text_input("ลิงก์โปรไฟล์หรือ Username", placeholder="เช่น @brinkkty", key="add_input_key")
        with c2:
            new_cat = st.selectbox("หมวดหมู่", ["Beauty & Fashion", "Lifestyle", "Food & Drink", "Tech & Gadget", "Travel", "Other"], key="add_cat_key")
        with c3:
            new_fee_str = st.text_input("ค่าตัว (บาท) *", placeholder="เช่น 15,000", key="add_fee_key")
        with c4:
            st.write("")
            st.write("")
            submitted = st.form_submit_button("ดึงและบันทึก", use_container_width=True)

        if submitted:
            uname = extract_username(new_input) if new_input else ""
            clean_fee = new_fee_str.replace(",", "").strip()

            if not uname:
                st.error("⚠️ กรุณากรอกลิงก์โปรไฟล์หรือ Username")
            elif not clean_fee:
                st.error("⚠️ กรุณากรอกค่าตัว (ห้ามเว้นว่าง)")
            elif not clean_fee.isdigit():
                st.error("⚠️ กรุณากรอกค่าตัวเป็นตัวเลขที่ถูกต้อง (เช่น 15,000)")
            elif uname in df["username"].values:
                st.warning(f"มี @{uname} อยู่ในระบบแล้ว")
            elif not api_key:
                st.error("ไม่พบ API Key ในไฟล์ .streamlit/secrets.toml")
            else:
                new_fee = int(clean_fee)
                with st.spinner(f"กำลังดึงข้อมูลจริงของ @{uname} จาก TikTok..."):
                    info = fetch_real_tiktok_profile(uname, api_key)
                if info:
                    new_row = pd.DataFrame([{
                        "username": uname,
                        "nickname": info["nickname"],
                        "category": new_cat,
                        "followers": info["followers"],
                        "total_likes": info["total_likes"],
                        "fee": new_fee,
                        "avatar": info["avatar"],
                    }])
                    save_creators(pd.concat([df, new_row], ignore_index=True))
                    st.session_state["add_msg"] = f"✅ ดึงข้อมูลจริงและบันทึก @{uname} (ค่าตัว ฿{new_fee:,}) เรียบร้อยแล้ว"
                    st.session_state["clear_add_form"] = True
                    st.rerun()
                else:
                    st.error(f"ไม่พบข้อมูลหรือดึง API สำหรับ @{uname} ไม่สำเร็จ")

# ---------------------------------------------------
# สคริปต์ช่วยให้ช่องกรอก "ค่าตัว" เติมลูกน้ำอัตโนมัติขณะพิมพ์
# ---------------------------------------------------
components.html(
    """
    <script>
    const doc = window.parent.document;

    function attachCommaFormatter() {
        const inputs = doc.querySelectorAll('input[type="text"]');
        inputs.forEach(input => {
            const label = input.closest('[data-testid="stTextInput"]')?.querySelector('label')?.innerText || "";
            if (label.includes("ค่าตัว") && !input.dataset.commaAttached) {
                input.dataset.commaAttached = "true";
                input.addEventListener("input", function () {
                    let raw = this.value.replace(/[^0-9]/g, "");
                    if (raw) {
                        let formatted = Number(raw).toLocaleString("en-US");
                        if (this.value !== formatted) {
                            const nativeSetter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, "value").set;
                            nativeSetter.call(this, formatted);
                            this.dispatchEvent(new Event("input", { bubbles: true }));
                        }
                    }
                });
            }
        });
    }

    setInterval(attachCommaFormatter, 500);
    </script>
    """,
    height=0,
    width=0,
)

# ---------------------------------------------------
# 10. ส่วนแก้ไขข้อมูลครีเอเตอร์ที่มีอยู่ (ค้นหาชื่อ -> แก้ค่าตัว / หมวดหมู่ / ลบ)
# ---------------------------------------------------
with st.expander("✏️ แก้ไขข้อมูลครีเอเตอร์ที่มีอยู่", expanded=False):
    # ล้างช่องค้นหาก่อนสร้าง widget หากแก้ไข/ลบสำเร็จจากรอบก่อนหน้า
    if st.session_state.pop("clear_edit_search", False):
        st.session_state["search_edit_user"] = ""

    # แสดงข้อความแจ้งเตือนหลังบันทึกหรือลบเสร็จ (ถ้ามี)
    if "edit_msg" in st.session_state:
        msg_type, msg_text = st.session_state.pop("edit_msg")
        if msg_type == "success":
            st.success(msg_text)
        else:
            st.warning(msg_text)

    if df.empty:
        st.info("ยังไม่มีข้อมูลครีเอเตอร์ให้แก้ไข")
    else:
        cat_options = ["Beauty & Fashion", "Lifestyle", "Food & Drink", "Tech & Gadget", "Travel", "Other"]
        search_edit = st.text_input(
            "🔍 ค้นหาชื่อครีเอเตอร์ที่ต้องการแก้ไข (Username หรือชื่อบัญชี)",
            placeholder="พิมพ์เช่น brinkkty หรือ ไข่มุก...",
            key="search_edit_user"
        )

        if search_edit:
            match_df = df[
                df["username"].str.contains(search_edit, case=False, na=False)
                | df["nickname"].astype(str).str.contains(search_edit, case=False, na=False)
            ]

            if match_df.empty:
                st.warning(f"ไม่พบครีเอเตอร์ที่ตรงกับคำว่า '{search_edit}'")
            else:
                if len(match_df) > 1:
                    edit_user = st.selectbox(
                        f"พบ {len(match_df)} คนที่ตรงกัน กรุณาเลือกคนที่ต้องการแก้:",
                        match_df["username"].tolist(),
                        key="edit_user_select"
                    )
                else:
                    edit_user = match_df.iloc[0]["username"]

                current_row = df[df["username"] == edit_user].iloc[0]
                display_name = current_row["nickname"] if pd.notna(current_row["nickname"]) and current_row["nickname"] else edit_user
                st.caption(f"กำลังแก้ไขข้อมูลของ: **{display_name}** (`@{edit_user}`)")

                current_cat = current_row["category"]
                cat_idx = cat_options.index(current_cat) if current_cat in cat_options else len(cat_options) - 1
                current_fee = int(current_row["fee"]) if pd.notna(current_row["fee"]) else 0

                with st.form("edit_creator_form"):
                    e1, e2, e3, e4 = st.columns([2.5, 2, 1.5, 1.5])
                    with e1:
                        edit_cat = st.selectbox("หมวดหมู่", cat_options, index=cat_idx)
                    with e2:
                        edit_fee_str = st.text_input("ค่าตัวใหม่ (บาท)", value=f"{current_fee:,}")
                    with e3:
                        st.write("")
                        st.write("")
                        save_edit = st.form_submit_button("💾 บันทึกการแก้ไข", type="primary", use_container_width=True)
                    with e4:
                        st.write("")
                        st.write("")
                        delete_user = st.form_submit_button("🗑️ ลบรายชื่อ", use_container_width=True)

                    if save_edit:
                        clean_edit_fee = edit_fee_str.replace(",", "").strip()
                        if not clean_edit_fee or not clean_edit_fee.isdigit():
                            st.error("⚠️ กรุณากรอกค่าตัวเป็นตัวเลขที่ถูกต้อง (เช่น 75,000)")
                        else:
                            new_edit_fee = int(clean_edit_fee)
                            df.loc[df["username"] == edit_user, "category"] = edit_cat
                            df.loc[df["username"] == edit_user, "fee"] = new_edit_fee
                            save_creators(df)
                            st.session_state["edit_msg"] = ("success", f"✅ อัปเดตข้อมูล {display_name} (@{edit_user}) เป็นค่าตัว ฿{new_edit_fee:,} เรียบร้อยแล้ว")
                            st.session_state["clear_edit_search"] = True
                            st.rerun()

                    if delete_user:
                        df_new = df[df["username"] != edit_user].reset_index(drop=True)
                        save_creators(df_new)
                        st.session_state["edit_msg"] = ("warning", f"🗑️ ลบ {display_name} (@{edit_user}) ออกจากระบบแล้ว")
                        st.session_state["clear_edit_search"] = True
                        st.rerun()
