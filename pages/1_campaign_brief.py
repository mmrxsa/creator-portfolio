import streamlit.components.v1 as components
import streamlit as st
import pandas as pd
import os

st.set_page_config(
    page_title="บรีฟแคมเปญ - Creator Portfolio",
    layout="wide",
    initial_sidebar_state="collapsed"
)

CSV_CREATORS = "creators_th.csv"

def load_creators() -> pd.DataFrame:
    if os.path.exists(CSV_CREATORS):
        return pd.read_csv(CSV_CREATORS)
    return pd.DataFrame(columns=["username", "nickname", "category", "followers", "total_likes", "fee", "avatar"])

# ---------------------------------------------------
# 1. ส่วนหัวเว็บและปุ่มกลับหน้าแรก
# ---------------------------------------------------
c_back, c_title = st.columns([1, 5])
with c_back:
    if st.button("← กลับหน้าแรก", use_container_width=True):
        st.switch_page("app.py")
with c_title:
    st.title("📝 กรอกบรีฟแคมเปญ (Campaign Brief)")

creators_df = load_creators()
if creators_df.empty:
    st.warning("ยังไม่มีข้อมูลครีเอเตอร์ในระบบ กรุณากลับไปเพิ่มที่หน้าแรกก่อน")
    st.stop()

all_usernames = creators_df["username"].tolist()
selected_kols = [u for u in st.session_state.get("selected_kols", []) if u in all_usernames]

if not selected_kols:
    st.info("ยังไม่ได้เลือกครีเอเตอร์จากหน้าแรก สามารถกดเลือกด้านล่างหรือกลับไปเลือกที่หน้าแรกได้")
    selected_kols = st.multiselect("เลือกครีเอเตอร์ที่สนใจนำมาพิจารณา", all_usernames, default=all_usernames)

if not selected_kols:
    st.stop()

pool_df = creators_df[creators_df["username"].isin(selected_kols)].copy()

max_kols = len(pool_df)
total_pool_fee = int(pool_df["fee"].sum())
total_pool_followers = int(pool_df["followers"].sum())

st.caption(f"ครีเอเตอร์ที่เลือกมาพิจารณา (**{max_kols} คน**): " + ", ".join([f"@{u}" for u in selected_kols]))

s1, s2, s3 = st.columns(3)
with s1:
    with st.container(border=True):
        st.metric("👥 จำนวนครีเอเตอร์ที่เลือกมา", f"{max_kols} คน")
with s2:
    with st.container(border=True):
        st.metric("💰 ค่าตัวรวมทั้งหมด (หากจ้างทุกคน)", f"฿{total_pool_fee:,}")
with s3:
    with st.container(border=True):
        st.metric("🌟 ยอดผู้ติดตามรวมทั้งหมด", f"{total_pool_followers:,} คน")

st.divider()

# ---------------------------------------------------
# 2. ฟอร์มกรอกบรีฟแคมเปญ
# ---------------------------------------------------
prev_brief = st.session_state.get("campaign_brief", {})

with st.container(border=True):
    st.subheader("🎯 กำหนดเงื่อนไขของแคมเปญ")

    col1, col2, col3 = st.columns(3)
    with col1:
        default_budget_str = f"{int(prev_brief['budget']):,}" if prev_brief.get("budget") is not None else ""
        budget_str = st.text_input(
            "1. งบประมาณรวมของแคมเปญ (บาท)",
            value=default_budget_str,
            placeholder=f"เช่น {total_pool_fee:,}",
        )
    with col2:
        default_count = prev_brief.get("target_kol_count", None)
        if default_count is not None:
            default_count = min(int(default_count), max_kols)
        target_kol_count = st.number_input(
            "2. จำนวนอินฟลูเอนเซอร์ที่ต้องการจ้าง (คน)",
            min_value=1,
            max_value=max_kols,
            value=default_count,
            step=1,
            placeholder=f"1 - {max_kols}",
        )
    with col3:
        default_fol_str = f"{int(prev_brief['target_followers']):,}" if prev_brief.get("target_followers") is not None else ""
        target_followers_str = st.text_input(
            "3. ยอดผู้ติดตามรวมที่ต้องการ (คน)",
            value=default_fol_str,
            placeholder=f"เช่น {total_pool_followers:,}",
        )

    st.write("")
    col4, col5 = st.columns(2)
    with col4:
        objective_options = [
            "เน้นการเข้าถึง (Brand Awareness) — Views 80% / ER 20%",
            "เน้นความสมดุล (Balanced) — Views 60% / ER 40%",
            "เน้นการมีส่วนร่วม (Engagement) — Views 30% / ER 70%",
        ]
        objective_idx = objective_options.index(prev_brief["objective"]) if prev_brief.get("objective") in objective_options else 1
        objective = st.radio(
            "4. เป้าหมายหลักของแคมเปญ",
            options=objective_options,
            index=objective_idx,
        )
    with col5:
        risk_options = [
            "ระมัดระวัง (Low Risk) — เน้นยอดวิวสม่ำเสมอ CV ต่ำ",
            "ปานกลาง (Moderate) — สมดุลระหว่าง Performance และ Risk",
            "เชิงรุก (High Return) — ยอมรับความเสี่ยงสูงเพื่อผลลัพธ์สูงสุด",
        ]
        risk_idx = risk_options.index(prev_brief["risk_appetite"]) if prev_brief.get("risk_appetite") in risk_options else 1
        risk_appetite = st.radio(
            "5. ระดับความเสี่ยงที่ยอมรับได้",
            options=risk_options,
            index=risk_idx,
        )

# แปลงข้อความที่มีลูกน้ำเป็นตัวเลข
clean_budget = budget_str.replace(",", "").strip()
budget = int(clean_budget) if clean_budget.isdigit() else None

clean_fol = target_followers_str.replace(",", "").strip()
target_followers = int(clean_fol) if clean_fol.isdigit() else None

# ---------------------------------------------------
# 3. ตรวจสอบเงื่อนไขเบื้องต้น (ทำงานเมื่อกรอกครบแล้ว)
# ---------------------------------------------------
if budget is not None and target_kol_count is not None:
    min_possible_fee = int(pool_df["fee"].nsmallest(int(target_kol_count)).sum())
    if budget < min_possible_fee:
        st.warning(f"⚠️ งบประมาณ (฿{budget:,}) น้อยกว่าค่าตัวรวมขั้นต่ำของครีเอเตอร์ {int(target_kol_count)} คนที่ถูกที่สุด (฿{min_possible_fee:,}) แนะนำให้เพิ่มงบหรือลดจำนวนอินฟลูเอนเซอร์")

if target_followers is not None and target_followers > total_pool_followers:
    st.info(f"ℹ️ ยอดผู้ติดตามรวมที่ต้องการ ({target_followers:,} คน) สูงกว่ายอดรวมของครีเอเตอร์ที่เลือกมาทั้งหมด ({total_pool_followers:,} คน)")

if "Awareness" in objective:
    w_views, w_er = 0.8, 0.2
elif "Engagement" in objective:
    w_views, w_er = 0.3, 0.7
else:
    w_views, w_er = 0.6, 0.4

if "Low Risk" in risk_appetite:
    risk_level = "low"
elif "High Return" in risk_appetite:
    risk_level = "high"
else:
    risk_level = "moderate"

# ---------------------------------------------------
# 4. ปุ่มยืนยันและส่งต่อไปหน้า 3 (ผลลัพธ์การจัดพอร์ต)
# ---------------------------------------------------
st.write("")
_, btn_col = st.columns([3, 1])
with btn_col:
    go_portfolio = st.button("วิเคราะห์และจัดพอร์ต →", type="primary", use_container_width=True)

if go_portfolio:
    if budget is None or target_kol_count is None or target_followers is None:
        st.error("⚠️ กรุณากรอกงบประมาณ จำนวนอินฟลูเอนเซอร์ และยอดผู้ติดตามรวมให้ครบถ้วนเป็นตัวเลขที่ถูกต้องก่อนดำเนินการต่อ")
    elif budget < 1000:
        st.error("⚠️ งบประมาณรวมต้องไม่ต่ำกว่า 1,000 บาท")
    else:
        st.session_state["selected_kols"] = selected_kols
        st.session_state["campaign_brief"] = {
            "budget": budget,
            "target_kol_count": int(target_kol_count),
            "target_followers": target_followers,
            "objective": objective,
            "w_views": w_views,
            "w_er": w_er,
            "risk_appetite": risk_appetite,
            "risk_level": risk_level,
        }

        next_page = "pages/2_portfolio_result.py"
        if os.path.exists(next_page):
            st.switch_page(next_page)
        else:
            st.success("บันทึกบรีฟแคมเปญเรียบร้อยแล้ว")

# ---------------------------------------------------
# 5. สคริปต์เติมลูกน้ำอัตโนมัติขณะพิมพ์ (ทำงานทันทีทุกช่อง text_input)
# ---------------------------------------------------
components.html(
    """
    <script>
    const doc = window.parent.document;

    function formatComma(e) {
        const input = e.target;
        if (!input || input.tagName !== "INPUT" || input.type !== "text") return;

        const oldVal = input.value;
        const raw = oldVal.replace(/[^0-9]/g, "");
        if (!raw) return;

        const formatted = Number(raw).toLocaleString("en-US");
        if (oldVal !== formatted) {
            const cursor = input.selectionStart || oldVal.length;
            const diff = formatted.length - oldVal.length;

            // อัปเดตค่าในช่องทันที
            const setter = Object.getOwnPropertyDescriptor(
                window.parent.HTMLInputElement.prototype,
                "value"
            ).set;
            setter.call(input, formatted);

            try {
                const newPos = Math.max(0, cursor + diff);
                input.setSelectionRange(newPos, newPos);
            } catch (err) {}
        }
    }

    // ผูก event ให้ทุกช่อง text input ที่มีอยู่ในหน้าตอนนี้
    function bindInputs() {
        const inputs = doc.querySelectorAll('input[type="text"]');
        inputs.forEach((inp) => {
            if (!inp.__hasCommaListener) {
                inp.__hasCommaListener = true;
                inp.addEventListener("input", formatComma, true);
                inp.addEventListener("keyup", formatComma, true);
            }
        });
    }

    // รันทันทีและเช็กซ้ำเผื่อ Streamlit วาด DOM ใหม่
    bindInputs();
    const timer = setInterval(bindInputs, 300);
    window.addEventListener("unload", () => clearInterval(timer));
    </script>
    """,
    height=0,
    width=0,
)
