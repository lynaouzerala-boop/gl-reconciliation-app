import streamlit as st
import pandas as pd
import io

st.set_page_config(page_title="مطابقة الأستاذ الفرعي والعام", layout="wide")

st.markdown("""
    <style>
    .main { direction: rtl; text-align: right; }
    div.stButton > button { width: 100%; background-color: #2e6fdf; color: white; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

st.title("📊 تطبيق مطابقة الأستاذ الفرعي مع الأستاذ العام")
st.write("ارفع ملف الأستاذ الفرعي (Subledger) وملف الأستاذ العام (GL) لاكتشاف الفروقات تلقائياً.")

def load_file(uploaded_file):
    if uploaded_file.name.endswith('.csv'):
        return pd.read_csv(uploaded_file)
    else:
        return pd.read_excel(uploaded_file)

col1, col2 = st.columns(2)

with col1:
    sub_file = st.file_uploader("1️⃣ ارفع ملف الأستاذ الفرعي (Subledger)", type=["xlsx", "xls", "csv"])

with col2:
    gl_file = st.file_uploader("2️⃣ ارفع ملف الأستاذ العام (GL)", type=["xlsx", "xls", "csv"])

if sub_file and gl_file:
    try:
        df_sub = load_file(sub_file)
        df_gl = load_file(gl_file)

        st.subheader("⚙️ تحديد الأعمدة للمطابقة")
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            sub_acc_col = st.selectbox("عمود رقم الحساب (الفرعي)", df_sub.columns)
        with c2:
            sub_amt_col = st.selectbox("عمود الرصيد/المبلغ (الفرعي)", df_sub.columns)
        with c3:
            gl_acc_col = st.selectbox("عمود رقم الحساب (العام)", df_gl.columns)
        with c4:
            gl_amt_col = st.selectbox("عمود الرصيد/المبلغ (العام)", df_gl.columns)

        if st.button("🔍 بدء المطابقة الآن"):
            df_sub[sub_acc_col] = df_sub[sub_acc_col].astype(str).str.strip()
            df_gl[gl_acc_col] = df_gl[gl_acc_col].astype(str).str.strip()

            sub_grouped = df_sub.groupby(sub_acc_col)[sub_amt_col].sum().reset_index()
            sub_grouped.columns = ['رقم الحساب', 'رصيد الأستاذ الفرعي']

            gl_grouped = df_gl.groupby(gl_acc_col)[gl_amt_col].sum().reset_index()
            gl_grouped.columns = ['رقم الحساب', 'رصيد الأستاذ العام']

            recon = pd.merge(sub_grouped, gl_grouped, on='رقم الحساب', how='outer').fillna(0)
            recon['الفرق (Difference)'] = recon['رصيد الأستاذ الفرعي'] - recon['رصيد الأستاذ العام']
            recon['الحالة'] = recon['الفرق (Difference)'].apply(
                lambda x: '✅ مطابق' if round(x, 2) == 0 else '❌ يوجد فرق'
            )

            st.subheader("📈 ملخص المطابقة")
            m1, m2, m3 = st.columns(3)
            m1.metric("إجمالي الأستاذ الفرعي", f"{recon['رصيد الأستاذ الفرعي'].sum():,.2f}")
            m2.metric("إجمالي الأستاذ العام", f"{recon['رصيد الأستاذ العام'].sum():,.2f}")
            m3.metric("صافي الفروقات", f"{recon['الفرق (Difference)'].sum():,.2f}")

            st.subheader("📋 تفاصيل الحسابات")
            filter_option = st.radio("تصفية العرض:", ["عرض الكل", "عرض الحسابات التي بها فروقات فقط"], horizontal=True)
            
            if filter_option == "عرض الحسابات التي بها فروقات فقط":
                display_df = recon[recon['الحالة'] == '❌ يوجد فرق']
            else:
                display_df = recon

            st.dataframe(display_df, use_container_width=True)

            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                recon.to_excel(writer, index=False, sheet_name='Reconciliation')
            
            st.download_button(
                label="📥 تحميل تقرير المطابقة (Excel)",
                data=output.getvalue(),
                file_name="Subledger_to_GL_Reconciliation.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    except Exception as e:
        st.error(f"حدث خطأ أثناء معالجة الملفات: {e}")
