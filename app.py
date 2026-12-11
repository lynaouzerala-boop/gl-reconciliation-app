import streamlit as st
import pandas as pd
import io

# إعداد اسم التطبيق وأيقونته
st.set_page_config(
    page_title="المطابقة المحاسبية | GL Recon",
    page_icon="⚖️",
    layout="wide"
)

# تصميم الخلفية المالية الهندسية والشعار المخصص
st.markdown("""
    <style>
    /* خلفية مالية احترافية متدرجة مع نمط شبكي محاسبي خفيف */
    .stApp {
        background-color: #f4f7f9;
        background-image: 
            radial-gradient(#cbd5e1 0.8px, transparent 0.8px),
            linear-gradient(135deg, #eef2f6 0%, #dbe4ee 100%);
        background-size: 20px 20px, 100% 100%;
    }
    
    .main {
        direction: rtl;
        text-align: right;
    }

    /* بطاقة الترويسة والشعار المخصص */
    .header-card {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: white;
        padding: 22px;
        border-radius: 15px;
        border-bottom: 4px solid #f59e0b;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15);
        margin-bottom: 20px;
        text-align: center;
    }
    .header-logo {
        font-size: 42px;
        margin-bottom: 5px;
    }
    .header-title {
        font-size: 24px;
        font-weight: bold;
        color: #ffffff;
        margin: 0;
    }
    .header-subtitle {
        font-size: 14px;
        color: #cbd5e1;
        margin-top: 5px;
    }

    /* تنسيق الأزرار */
    div.stButton > button {
        width: 100%;
        background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 10px;
        padding: 10px;
        box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3);
    }
    </style>

    <div class="header-card">
        <div class="header-logo">⚖️ 📊</div>
        <div class="header-title">نظام المطابقة المحاسبية الذكي</div>
        <div class="header-subtitle">Subledger to General Ledger Reconciliation</div>
    </div>
""", unsafe_allow_html=True)

# --- قسم تحميل ملفات تجريبية للاختبار ---
with st.expander("🧪 تحميل ملفات Excel تجريبية للاختبار"):
    sample_sub = pd.DataFrame({
        'Account_ID': ['1010', '1010', '1020', '1030', '1040'],
        'Description': ['فاتورة عميل أ', 'فاتورة عميل ب', 'مورد س', 'مخزون', 'مصاريف'],
        'Amount': [5000.00, 3000.00, 4500.00, 12000.00, 1500.00]
    })
    sample_gl = pd.DataFrame({
        'GL_Account': ['1010', '1020', '1030'],
        'Account_Name': ['العملاء', 'الموردون', 'المخزون'],
        'Balance': [8000.00, 4000.00, 12000.00]
    })

    buf_sub = io.BytesIO()
    with pd.ExcelWriter(buf_sub, engine='openpyxl') as w:
        sample_sub.to_excel(w, index=False)

    buf_gl = io.BytesIO()
    with pd.ExcelWriter(buf_gl, engine='openpyxl') as w:
        sample_gl.to_excel(w, index=False)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button("⬇️ تحميل Subledger تجريبي", buf_sub.getvalue(), "Subledger_Test.xlsx")
    with d2:
        st.download_button("⬇️ تحميل GL تجريبي", buf_gl.getvalue(), "GL_Test.xlsx")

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
            display_df = recon[recon['الحالة'] == '❌ يوجد فرق'] if filter_option == "عرض الحسابات التي بها فروقات فقط" else recon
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
# ==========================================
# المساعد المحاسبي الذكي - اقتراح التسويات
# ==========================================

st.markdown("---")
st.header("🤖 المساعد المحاسبي الذكي")
st.write("تحليل الفروقات واقتراح الإجراءات المحاسبية المناسبة.")

if st.button("🧠 تحليل الفروقات واقتراح التسويات"):
    
    # التحقق من أن المستخدم قام بعملية المطابقة أولاً
    if "reconciliation_result" not in st.session_state:
        st.error("⚠️ يرجى رفع الملفات والضغط على زر 'بدء المطابقة الآن' أولاً.")
    else:
        result = st.session_state["reconciliation_result"]
        
        # تحديد أسماء الأعمدة ديناميكياً (سواء كانت بالعربية أو الإنجليزية)
        diff_col = "الفرق (Difference)" if "الفرق (Difference)" in result.columns else "Difference"
        acc_col = "رقم الحساب" if "رقم الحساب" in result.columns else "Account"
        sub_col = "رصيد الأستاذ الفرعي" if "رصيد الأستاذ الفرعي" in result.columns else "Subledger"
        gl_col = "رصيد الأستاذ العام" if "رصيد الأستاذ العام" in result.columns else "GL"

        # استخراج الحسابات التي تحتوي على فروقات
        differences = result[result[diff_col].abs() > 0.01].copy()

        if differences.empty:
            st.success("🎉 جميع الحسابات متطابقة، لا توجد فروقات!")
        else:
            st.warning(f"تم اكتشاف {len(differences)} حسابات تحتوي على فروقات.")

            for _, row in differences.iterrows():
                account = row[acc_col]
                subledger = float(row[sub_col])
                gl = float(row[gl_col])
                difference = subledger - gl

                st.markdown("---")
                st.subheader(f"📌 الحساب رقم: {account}")

                col1, col2, col3 = st.columns(3)
                col1.metric("الأستاذ الفرعي", f"{subledger:,.2f}")
                col2.metric("الأستاذ العام", f"{gl:,.2f}")
                col3.metric("قيمة الفرق", f"{abs(difference):,.2f}")

                if difference > 0:
                    st.warning("الرصيد في الأستاذ الفرعي أكبر من الأستاذ العام.")
                    st.info("السبب المحتمل: عملية مسجلة في الأستاذ الفرعي ولم يتم ترحيلها إلى الأستاذ العام.")
                else:
                    st.warning("الرصيد في الأستاذ العام أكبر من الأستاذ الفرعي.")
                    st.info("السبب المحتمل: عملية غير موجودة في الأستاذ الفرعي أو اختلاف في التسجيل المحاسبي.")

                st.markdown("**الإجراء المقترح:** مراجعة القيود والوثائق المحاسبية المرتبطة بهذا الحساب.")
                st.caption("هذا اقتراح أولي، ويجب التحقق من تفاصيل العمليات قبل اعتماد أي تسوية محاسبية.")
