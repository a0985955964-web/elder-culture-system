import streamlit as st
import pandas as pd
import datetime
import requests
import time

# 設定頁面標題與佈局
st.set_page_config(page_title="課研處 - 文化協同耆老與工作費管理系統", layout="wide")

RATE_EXPERIMENTAL = 400
RATE_IMMERSIVE = 405
RATE_HUOHUA = 405
RATE_WORK_FEE = 196
LIMIT_WORK_HOURS_MONTH = 15

# -----------------------------------------------------------------------------
# 🔗 已設定好的 Google 表單與無快取即時連動網址
# -----------------------------------------------------------------------------
SPREADSHEET_ID = "1v95evJoAwJcorh_ZOLFcoYi9DchgwB_g2vvGAGC-FL8"
CSV_READ_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/gviz/tq?tqx=out:csv"

# 表單發送網址
FORM_RESPONSE_URL = "https://docs.google.com/forms/d/e/1FAIpQLSezslon8cEj-oz3jTightu8mlbYgDZM_4g0oSc2FiIGb2pE0A/formResponse"

# 從原始碼解析出之 10 個欄位 Entry ID
ENTRY_MAP = {
    "日期": "entry.473107486",
    "申請處室": "entry.1727400163",
    "活動型態": "entry.1738420152",
    "年級班級": "entry.1573715840",
    "主辦/授課教師": "entry.878245312",
    "人員/耆老姓名": "entry.110849016",
    "課程/活動/工作項目": "entry.514214010",
    "支領類別": "entry.1785090542",
    "登記時數/節數": "entry.1636897842",
    "備註": "entry.1103509139"
}
# -----------------------------------------------------------------------------

COLUMNS = [
    "日期", "申請處室", "活動型態", "年級班級", "主辦/授課教師", "人員/耆老姓名", "課程/活動/工作項目", "支領類別", "登記時數/節數", "備註"
]

# 各年級、各教師之最新配額設定 (承彥老師 92 節)
GRADE_QUOTAS = {
    "一年級": {
        "玉如": 36,
        "代課": 12,
        "玉英": 6
    },
    "二年級": {
        "媛晨": 24,
        "信勇": 24,
        "丹妮": 6
    },
    "三年級": {
        "貴雪": 12,
        "蔚銘": 12,
        "述帆": 18,
        "代課": 18
    },
    "四年級": {
        "媛晨": 24,
        "代課": 24,
        "宜婷": 12
    },
    "五年級": {
        "美玲": 12,
        "正輝": 12,
        "媛晨": 24,
        "代課": 12
    },
    "六年級": {
        "晨皓": 36,
        "富傑": 12,
        "思蘋": 12
    },
    "全校": {
        "承彥": 92,
        "宋承彥": 92
    }
}

# 自動從 Google 試算表即時讀取歷史紀錄
def load_data_from_gsheets():
    try:
        url_with_ts = f"{CSV_READ_URL}&_ts={int(time.time())}"
        df = pd.read_csv(url_with_ts)
        if "時間戳記" in df.columns:
            df = df.drop(columns=["時間戳記"])
        for col in COLUMNS:
            if col not in df.columns:
                df[col] = ""
        df = df[COLUMNS]
        df = df.dropna(how="all")
        df = df[df["人員/耆老姓名"].astype(str).str.strip() != ""]
        df = df[df["人員/耆老姓名"].astype(str).str.lower() != "nan"]
        return df
    except Exception as e:
        return pd.DataFrame(columns=COLUMNS)

# 發送數據至 Google 表單
def send_to_google_form(row_data):
    form_data = {}
    for col_name, entry_id in ENTRY_MAP.items():
        form_data[entry_id] = str(row_data.get(col_name, ""))
    try:
        res = requests.post(FORM_RESPONSE_URL, data=form_data, timeout=10)
        return res.status_code == 200
    except Exception as e:
        return False

st.title("🌾 課研處 - 文化協同耆老時數、鐘點費與工作費管理系統")

st.success("🟢 系統連線成功！資料將自動寫入 Google 雲端試算表。")

if st.button("🔄 重新載入雲端試算表最新資料"):
    st.cache_data.clear()
    st.session_state.records = load_data_from_gsheets()
    st.rerun()

if 'records' not in st.session_state:
    st.session_state.records = load_data_from_gsheets()

# -----------------------------------------------------------------------------
# ⚙️ 側邊欄：登錄紀錄
# -----------------------------------------------------------------------------
st.sidebar.header("📝 登錄耆老協同 / 臨時工作費紀錄")

with st.sidebar.form("entry_form", clear_on_submit=True):
    date_val = st.date_input("授課/工作日期", datetime.date.today())
    dept_val = "課研處"
    st.text_input("申請處室", value=dept_val, disabled=True)
    
    activity_type = st.selectbox("活動/計畫型態", ["一般年級文化課", "校外參訪協同", "全校性大活動", "校本課程/研習研發", "行政支援/臨時工作"])
    grade_val = st.selectbox("適用年級/對象", ["一年級", "二年級", "三年級", "四年級", "五年級", "六年級", "全校"])
    teacher_val = st.text_input("主辦/授課教師", placeholder="例如：玉如老師 / 承彥老師")
    
    elder_input = st.text_input("人員 / 耆老姓名（若多位協同請用逗號隔開）", placeholder="例如：姜耆老, 羅耆老")
    course_title = st.text_input("課程/工作項目名稱", placeholder="例如：舊北葉部落尋根參訪 / 傳統工藝協同")
    
    pay_category = st.selectbox("支領類別", [
        "實驗教育授課鐘點費 (400元/節)", 
        "沉浸式族語授課鐘點費 (405元/節)", 
        "活化子四授課鐘點費 (405元/節)",
        "臨時工作費 (196元/小時，每月限15小時)"
    ])
    
    hours_val = st.number_input("登記時數 / 節數 (每一位耆老個別認列)", min_value=0.5, max_value=20.0, value=1.0, step=0.5)
    note_val = st.text_input("備註", placeholder="例如：課研處專案多位耆老同時入場協同")
    
    submitted = st.form_submit_button("新增紀錄")

if submitted:
    if not teacher_val or not elder_input:
        st.sidebar.error("⚠️ 請填寫主辦/授課教師與人員/耆老姓名！")
    else:
        date_str = date_val.strftime("%Y-%m-%d")
        
        cleaned_input = elder_input.replace("、", ",").replace("；", ",").replace(";", ",").replace("/", ",").replace(" ", ",")
        raw_elders = cleaned_input.split(",")
        elder_list = [e.strip() for e in raw_elders if e.strip()]
        
        if not elder_list and elder_input.strip():
            elder_list = [elder_input.strip()]
            
        success_count = 0
        with st.spinner("⏳ 正在將紀錄同步寫入 Google 雲端..."):
            for single_elder in elder_list:
                row_dict = {
                    "日期": date_str,
                    "申請處室": dept_val,
                    "活動型態": activity_type,
                    "年級班級": grade_val,
                    "主辦/授課教師": teacher_val,
                    "人員/耆老姓名": single_elder,
                    "課程/活動/工作項目": course_title,
                    "支領類別": pay_category,
                    "登記時數/節數": hours_val,
                    "備註": note_val
                }
                
                if send_to_google_form(row_dict):
                    success_count += 1
            
            time.sleep(1.5)
            st.session_state.records = load_data_from_gsheets()

        if success_count > 0:
            st.sidebar.success(f"✅ 已成功同步 {success_count} 筆紀錄至 Google 雲端！")
        else:
            st.sidebar.error("❌ 送出失敗，請檢查網路連線或表單設定。")

# -----------------------------------------------------------------------------
# 📊 分頁呈現
# -----------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(["📋 明細管理", "🎯 各年級/班級節數控管", "📊 自然月結與費用清冊", "📈 處室與人員時數統計"])

with tab1:
    st.subheader("明細資料表")
    records_df = load_data_from_gsheets()
    if not records_df.empty:
        display_df = records_df.copy()
        display_df.index = range(1, len(display_df) + 1)
        st.dataframe(display_df, use_container_width=True)
    else:
        st.info("目前尚無登記紀錄，請由左側邊欄輸入資料。")

# 🎯 依「年級/班級」選取並進行額度控管
with tab2:
    st.subheader("🎯 各年級/班級「協同耆老節數」使用與剩餘控管")
    
    selected_grade = st.selectbox(
        "📌 請選擇欲監控的年級/班級：",
        ["一年級", "二年級", "三年級", "四年級", "五年級", "六年級", "全校"]
    )
    
    df = load_data_from_gsheets()
    
    if not df.empty:
        df["登記時數/節數"] = pd.to_numeric(df["登記時數/節數"], errors="coerce").fillna(0)
        
        grade_df = df[
            (df["年級班級"] == selected_grade) & 
            (df["支領類別"].str.contains("鐘點費|授課|活化子四", na=False))
        ]
        
        current_grade_quotas = GRADE_QUOTAS.get(selected_grade, {})
        
        if not grade_df.empty:
            used_summary = grade_df.groupby("主辦/授課教師")["登記時數/節數"].sum().to_dict()
        else:
            used_summary = {}

        summary_rows = []
        
        all_teachers_in_grade = set(current_grade_quotas.keys())
        for t in used_summary.keys():
            all_teachers_in_grade.add(str(t))

        for teacher_name in all_teachers_in_grade:
            used_h = 0.0
            for u_k, u_v in used_summary.items():
                if teacher_name in str(u_k):
                    used_h += u_v
            
            quota_h = 12
            for q_k, q_v in current_grade_quotas.items():
                if q_k in teacher_name:
                    quota_h = q_v
                    break

            remaining_h = quota_h - used_h
            
            status_str = "🟢 額度正常"
            if remaining_h < 0:
                status_str = f"🔴 已超出 {-remaining_h:.1f} 節"
            elif remaining_h <= 4:
                status_str = f"🟡 僅剩 {remaining_h:.1f} 節 (快滿)"

            summary_rows.append({
                "年級/班級": selected_grade,
                "授課教師": teacher_name,
                "已使用節數": used_h,
                "該年級總配額 (節)": quota_h,
                "剩餘節數 (節)": remaining_h,
                "狀態提示": status_str
            })

        summary_df = pd.DataFrame(summary_rows)
        if not summary_df.empty:
            summary_df.index = range(1, len(summary_df) + 1)
            
            st.write(f"### 📊 【{selected_grade}】教師協同節數監控表")
            st.dataframe(summary_df, use_container_width=True)
            
            st.markdown(f"#### 📌 {selected_grade} 各教師即時卡片")
            cols = st.columns(min(max(len(summary_df), 1), 4))
            for idx, row in summary_df.iterrows():
                col_idx = (idx - 1) % 4
                with cols[col_idx]:
                    st.metric(
                        label=f"👨‍🏫 {row['授課教師']}",
                        value=f"剩 {row['剩餘節數 (節)']} 節",
                        delta=f"已用 {row['已使用節數']} / 配額 {row['該年級總配額 (節)']} 節",
                        delta_color="normal" if row['剩餘節數 (節)'] >= 0 else "inverse"
                    )
        else:
            st.info(f"【{selected_grade}】目前尚無額度設定與紀錄。")

    else:
        st.info("尚無資料可供計算。")

with tab3:
    st.subheader("🗓️ 自然月結算與費用分攤清冊")
    df = load_data_from_gsheets()
    if not df.empty:
        df["月份"] = pd.to_datetime(df["日期"], errors="coerce").dt.strftime("%Y-%m")
        month_list = sorted([m for m in df["月份"].unique() if pd.notna(m)])
        
        if month_list:
            selected_month = st.selectbox("選擇結算月份", month_list)
            m_df = df[df["月份"] == selected_month].copy()
            summary_list = []
            for idx, row in m_df.iterrows():
                try:
                    h = float(row["登記時數/節數"])
                except Exception:
                    h = 0.0
                p_cat = str(row["支領類別"])
                exp_h, imm_h, huohua_h, work_h = 0.0, 0.0, 0.0, 0.0
                
                if "沉浸式" in p_cat:
                    imm_h = h
                elif "活化子四" in p_cat:
                    huohua_h = h
                elif "實驗教育" in p_cat:
                    exp_h = h
                elif "工作費" in p_cat:
                    work_h = h
                    
                summary_list.append({
                    "人員/耆老姓名": row["人員/耆老姓名"],
                    "申請處室": row["申請處室"],
                    "沉浸式節數": imm_h,
                    "活化子四節數": huohua_h,
                    "實驗教育節數": exp_h,
                    "工作費小時數": work_h,
                    "沉浸式金額": imm_h * RATE_IMMERSIVE,
                    "活化子四金額": huohua_h * RATE_HUOHUA,
                    "實驗教育金額": exp_h * RATE_EXPERIMENTAL,
                    "工作費金額": work_h * RATE_WORK_FEE,
                    "總金額": (imm_h * RATE_IMMERSIVE) + (huohua_h * RATE_HUOHUA) + (exp_h * RATE_EXPERIMENTAL) + (work_h * RATE_WORK_FEE)
                })
            
            summary_df = pd.DataFrame(summary_list)
            if not summary_df.empty:
                final_person_summary = summary_df.groupby("人員/耆老姓名").agg({
                    "沉浸式節數": "sum", "活化子四節數": "sum", "實驗教育節數": "sum", "工作費小時數": "sum",
                    "沉浸式金額": "sum", "活化子四金額": "sum", "實驗教育金額": "sum", "工作費金額": "sum", "總金額": "sum"
                }).reset_index()
                
                final_person_summary["工作費狀態"] = final_person_summary["工作費小時數"].apply(
                    lambda x: "⚠️超過每月15小時上限" if x > LIMIT_WORK_HOURS_MONTH else "正常"
                )
                
                dept_summary = summary_df.groupby("申請處室").agg({
                    "沉浸式金額": "sum", "活化子四金額": "sum", "實驗教育金額": "sum", "工作費金額": "sum", "總金額": "sum"
                }).reset_index()
                
                final_person_summary.index = range(1, len(final_person_summary) + 1)
                dept_summary.index = range(1, len(dept_summary) + 1)
                
                st.write(f"### 📍 {selected_month} 月份 - 個人領據發放清冊")
                st.dataframe(final_person_summary, use_container_width=True)
                
                st.write(f"### 🏢 {selected_month} 月份 - 處室經費分攤總計")
                st.dataframe(dept_summary, use_container_width=True)
                
                col1, col2, col3, col4, col5 = st.columns(5)
                col1.metric("實驗教育 (400元/節)", f"NT$ {final_person_summary['實驗教育金額'].sum():,.0f}")
                col2.metric("沉浸式 (405元/節)", f"NT$ {final_person_summary['沉浸式金額'].sum():,.0f}")
                col3.metric("活化子四 (405元/節)", f"NT$ {final_person_summary['活化子四金額'].sum():,.0f}")
                col4.metric("工作費 (196元/時)", f"NT$ {final_person_summary['工作費金額'].sum():,.0f}")
                col5.metric("本月應發放總金額", f"NT$ {final_person_summary['總金額'].sum():,.0f}")

                output_filename = f"{selected_month}_課研處經費分攤表與清冊.xlsx"
                m_df_export = m_df.copy()
                m_df_export.index = range(1, len(m_df_export) + 1)
                
                with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
                    final_person_summary.to_excel(writer, index=True, sheet_name="個人領據清冊")
                    dept_summary.to_excel(writer, index=True, sheet_name="處室分攤表")
                    m_df_export.to_excel(writer, index=True, sheet_name="當月明細")
                    
                with open(output_filename, "rb") as file:
                    st.download_button(
                        label="📥 下載本月經費分攤表與清冊 (Excel)",
                        data=file,
                        file_name=output_filename,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
    else:
        st.info("尚無統計數據。")

with tab4:
    st.subheader("📈 處室、項目與人員時數統計")
    df = load_data_from_gsheets()
    if not df.empty:
        df["登記時數/節數"] = pd.to_numeric(df["登記時數/節數"], errors="coerce").fillna(0)
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.write("#### 1. 課研處累積申請總時數/節數")
            st_dept = df.groupby("申請處室")["登記時數/節數"].sum().reset_index()
            st_dept.index = range(1, len(st_dept) + 1)
            st.dataframe(st_dept, use_container_width=True)
            
        with col_b:
            st.write("#### 2. 各計畫/活動型態分布")
            st_act = df.groupby("活動型態")["登記時數/節數"].sum().reset_index()
            st_act.index = range(1, len(st_act) + 1)
            st.dataframe(st_act, use_container_width=True)

        st.write("#### 3. 個人支領類別與總時數/節數")
        st_person = df.groupby(["人員/耆老姓名", "支領類別"])["登記時數/節數"].sum().unstack(fill_value=0).reset_index()
        st_person.index = range(1, len(st_person) + 1)
        st.dataframe(st_person, use_container_width=True)
    else:
        st.info("尚無統計數據。")
