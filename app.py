import streamlit as st
import pandas as pd
import io
from datetime import datetime
from fpdf import FPDF
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="المطابقة المحاسبية | GL Recon", page_icon="⚖️", layout="wide")

st.markdown("""
    <style>
    .stApp {
        background-color: #f4f7f9;
        background-image: radial-gradient(#cbd5e1 0.8px, transparent 0.8px), linear-gradient(135deg, #eef2f6 0%, #dbe4ee 100%);
        background-size: 20px 20px, 100% 100%;
    }
    .main { direction: rtl; text-align: right; }
    .header-card {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
        color: white; padding: 22px; border-radius: 15px; border-bottom: 4px solid #f59e0b;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.15); margin-bottom: 20px; text-align: center;
    }
    .header-logo { font-size: 42px; margin-bottom: 5px; }
    .header-title { font-size: 24px; font-weight: bold; color: #ffffff; margin: 0; }
    .header-subtitle { font-size: 14px; color: #cbd5e1; margin-top: 5px; }
    div.stButton > button {
        width: 100%; background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%);
        color: white; font-weight: bold; border: none; border-radius: 10px; padding: 10px;
    }
    .ai-box {
        background-color: #ffffff; border-right: 5px solid #f59e0b; padding: 18px;
        border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); margin: 15px 0;
    }
    </style>
    <div class="header-card">
        <div class="header-logo">⚖️📊</div>
        <div class="header-title">نظام المطابقة المحاسبية الذكي</div>
        <div class="header-subtitle">Subledger to General Ledger Reconciliation</div>
    </div>
""", unsafe_allow_html=True)

def explain_discrepancy(row):
    sub_val = row['رصيد الأستاذ الفرعي']
    gl_val = row['رصيد الأستاذ العام']
    diff = row['الفرق (Difference)']
    if round(diff, 2) == 0:
        return "متطابق تماماً"
    elif gl_val == 0 and sub_val != 0:
        return "غير موجود في الأستاذ العام (عملية غير مرحّلة)"
    elif sub_val == 0 and gl_val != 0:
        return "غير موجود في الأستاذ الفرعي (قيد مباشر بالعام)"
    elif diff > 0:
        return "الفرعي أكبر (احتمال عملية مفقودة في العام)"
    else:
        return "العام أكبر (احتمال قيد مكرر بالعام أو حذف من الفرعي)"

def generate_pdf_report(recon_df, mode_label):
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 297, 28, 'F')
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, "Smart Accounting Reconciliation Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Mode: {mode_label}", ln=True, align="C")
    pdf.ln(10)
    
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 11)
    sub_total = recon_df['رصيد الأستاذ الفرعي'].sum()
    gl_total = recon_df['رصيد الأستاذ العام'].sum()
    diff_total = recon_df['الفرق (Difference)'].sum()
    total_count = len(recon_df)
    matched_count = len(recon_df[recon_df['الحالة'] == '✅ مطابق'])
    success_rate = (matched_count / total_count * 100) if total_count > 0 else 0
    
    pdf.cell(68, 10, f"Subledger: {sub_total:,.2f}", border=1, align="C")
    pdf.cell(68, 10, f"General Ledger: {gl_total:,.2f}", border=1, align="C")
    pdf.cell(68, 10, f"Net Diff: {diff_total:,.2f}", border=1, align="C")
    pdf.cell(72, 10, f"Match Rate: {success_rate:.1f}%", border=1, align="C", ln=True)
    pdf.ln(8)
    
    pdf_df = recon_df.drop(columns=['تفسير الاختلاف'], errors='ignore').copy()
    col_map = {
        'رقم الحساب': 'Account ID', 'رقم الوثيقة / المرجع': 'Doc / Ref',
        'تاريخ العملية': 'Date', 'رصيد الأستاذ الفرعي': 'Subledger',
        'رصيد الأستاذ العام': 'General Ledger', 'الفرق (Difference)': 'Difference', 'الحالة': 'Status'
    }
    pdf_df.rename(columns=col_map, inplace=True)
    if 'Status' in pdf_df.columns:
        pdf_df['Status'] = pdf_df['Status'].apply(lambda x: 'Matched' if 'مطابق' in str(x) else 'Mismatch')
        
    cols = list(pdf_df.columns)
    col_width = 276 / len(cols)
    pdf.set_fill_color(30, 58, 138)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    for col in cols:
        pdf.cell(col_width, 9, str(col), border=1, fill=True, align="C")
    pdf.ln()
    
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9)
    for _, row in pdf_df.iterrows():
        pdf.set_fill_color(254, 226, 226) if row.get('Status') == 'Mismatch' else pdf.set_fill_color(255, 255, 255)
        for col in cols:
            val = row[col]
            text = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
            pdf.cell(col_width, 8, text[:22], border=1, fill=True, align="C")
        pdf.ln()
    return bytes(pdf.output())

def load_file(uploaded_file):
    return pd.read_csv(uploaded_file) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file)

if 'recon_df' not in st.session_state:
    st.session_state.recon_df = None
if 'recon_history' not in st.session_state:
    st.session_state.recon_history = []
if 'last_mode' not in st.session_state:
    st.session_state.last_mode = "Account Summary"

tab1, tab2 = st.tabs(["⚖️ إجراء المطابقة والإحصائيات", "📜 سجل عمليات المطابقة"])

with tab1:
    with st.expander("🧪 تحميل ملفات Excel تجريبية شاملة"):
        sample_sub = pd.DataFrame({
            'Account_ID': ['1010', '1010', '1020', '1030', '1040'],
            'Doc_Ref': ['INV-001', 'INV-002', 'BILL-10', 'JV-50', 'EXP-99'],
            'Trans_Date': ['2026-12-01', '2026-12-03', '2026-12-05', '2026-12-08', '2026-12-10'],
            'Amount': [5000.00, 3000.00, 4500.00, 12000.00, 1500.00]
        })
        sample_gl = pd.DataFrame({
            'GL_Account': ['1010', '1010', '1020', '1030', '1050'],
            'Reference': ['INV-001', 'INV-002', 'BILL-10', 'JV-50', 'ADJ-01'],
            'Posting_Date': ['2026-12-01', '2026-12-03', '2026-12-05', '2026-12-08', '2026-12-11'],
            'Balance': [5000.00, 3000.00, 4000.00, 12000.00, 2000.00]
        })
        b_sub, b_gl = io.BytesIO(), io.BytesIO()
        with pd.ExcelWriter(b_sub, engine='openpyxl') as w:
            sample_sub.to_excel(w, index=False)
        with pd.ExcelWriter(b_gl, engine='openpyxl') as w:
            sample_gl.to_excel(w, index=False)
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Subledger تجريبي", b_sub.getvalue(), "Subledger_Test.xlsx")
        d2.download_button("⬇️ GL تجريبي", b_gl.getvalue(), "GL_Test.xlsx")

    col1, col2 = st.columns(2)
    sub_file = col1.file_uploader("1️⃣ ارفع ملف الأستاذ الفرعي (Subledger)", type=["xlsx", "xls", "csv"])
    gl_file = col2.file_uploader("2️⃣ ارفع ملف الأستاذ العام (GL)", type=["xlsx", "xls", "csv"])

    if sub_file and gl_file:
        try:
            df_sub = load_file(sub_file)
            df_gl = load_file(gl_file)
            st.subheader("⚙️ إعدادات المطابقة")
            match_level = st.radio("مستوى المطابقة:", ["مطابقة إجمالية (برقم الحساب فقط)", "مطابقة تفصيلية (رقم الحساب + الوثيقة + التاريخ)"], horizontal=True)
            
            c1, c2, c3, c4 = st.columns(4)
            sub_acc_col = c1.selectbox("رقم الحساب (الفرعي)", df_sub.columns)
            sub_amt_col = c2.selectbox("المبلغ (الفرعي)", df_sub.columns)
            gl_acc_col = c3.selectbox("رقم الحساب (العام)", df_gl.columns)
            gl_amt_col = c4.selectbox("المبلغ (العام)", df_gl.columns)
            
            use_ref, use_date = False, False
            if match_level == "مطابقة تفصيلية (رقم الحساب + الوثيقة + التاريخ)":
                d1, d2, d3, d4 = st.columns(4)
                s_opts = ["(عدم الاستخدام)"] + list(df_sub.columns)
                g_opts = ["(عدم الاستخدام)"] + list(df_gl.columns)
                sub_ref_col = d1.selectbox("رقم الوثيقة (الفرعي)", s_opts)
                gl_ref_col = d2.selectbox("رقم الوثيقة (العام)", g_opts)
                sub_date_col = d3.selectbox("التاريخ (الفرعي)", s_opts)
                gl_date_col = d4.selectbox("التاريخ (العام)", g_opts)
                use_ref = (sub_ref_col != "(عدم الاستخدام)" and gl_ref_col != "(عدم الاستخدام)")
                use_date = (sub_date_col != "(عدم الاستخدام)" and gl_date_col != "(عدم الاستخدام)")

            if st.button("🔍 بدء المطابقة الآن"):
                df_s, df_g = df_sub.copy(), df_gl.copy()
                df_s['رقم الحساب'] = df_s[sub_acc_col].astype(str).str.strip()
                df_g['رقم الحساب'] = df_g[gl_acc_col].astype(str).str.strip()
                keys = ['رقم الحساب']
                
                if use_ref:
                    df_s['رقم الوثيقة / المرجع'] = df_s[sub_ref_col].astype(str).str.strip()
                    df_g['رقم الوثيقة / المرجع'] = df_g[gl_ref_col].astype(str).str.strip()
                    keys.append('رقم الوثيقة / المرجع')
                if use_date:
                    df_s['تاريخ العملية'] = pd.to_datetime(df_s[sub_date_col], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df_s[sub_date_col].astype(str))
                    df_g['تاريخ العملية'] = pd.to_datetime(df_g[gl_date_col], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df_g[gl_date_col].astype(str))
                    keys.append('تاريخ العملية')
                
                s_grp = df_s.groupby(keys)[sub_amt_col].sum().reset_index().rename(columns={sub_amt_col: 'رصيد الأستاذ الفرعي'})
                g_grp = df_g.groupby(keys)[gl_amt_col].sum().reset_index().rename(columns={gl_amt_col: 'رصيد الأستاذ العام'})
                
                recon = pd.merge(s_grp, g_grp, on=keys, how='outer').fillna(0)
                recon['الفرق (Difference)'] = recon['رصيد الأستاذ الفرعي'] - recon['رصيد الأستاذ العام']
                recon['الحالة'] = recon['الفرق (Difference)'].apply(lambda x: '✅ مطابق' if round(x, 2) == 0 else '❌ يوجد فرق')
