import streamlit as st
import pandas as pd
import io
from datetime import datetime
from fpdf import FPDF
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="المطابقة المحاسبية | GL Recon", page_icon="⚖️", layout="wide")

st.markdown("""<style>
.stApp { background-color: #f4f7f9; background-image: radial-gradient(#cbd5e1 0.8px, transparent 0.8px), linear-gradient(135deg, #eef2f6 0%, #dbe4ee 100%); background-size: 20px 20px, 100% 100%; }
.main { direction: rtl; text-align: right; }
.header-card { background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); color: white; padding: 20px; border-radius: 15px; border-bottom: 4px solid #f59e0b; text-align: center; margin-bottom: 20px; }
div.stButton > button { width: 100%; background: linear-gradient(90deg, #1e3a8a 0%, #2563eb 100%); color: white; font-weight: bold; border-radius: 10px; }
</style><div class="header-card"><h1>⚖️📊 نظام المطابقة المحاسبية الذكي</h1><p>Subledger to General Ledger Reconciliation</p></div>""", unsafe_allow_html=True)

def explain_diff(row):
    s, g, d = row['رصيد الأستاذ الفرعي'], row['رصيد الأستاذ العام'], row['الفرق (Difference)']
    if round(d, 2) == 0: return "متطابق تماماً"
    if g == 0 and s != 0: return "غير موجود في الأستاذ العام (عملية غير مرحّلة)"
    if s == 0 and g != 0: return "غير موجود في الأستاذ الفرعي (قيد مباشر بالعام)"
    return "الفرعي أكبر (عملية مفقودة بالعام)" if d > 0 else "العام أكبر (قيد مكرر أو حذف من الفرعي)"

def make_pdf(df, mode):
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42); pdf.rect(0, 0, 297, 25, 'F'); pdf.set_text_color(255, 255, 255); pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 12, f"Reconciliation Report ({mode}) - {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True, align="C"); pdf.ln(10)
    pdf.set_text_color(0, 0, 0); pdf.set_font("Helvetica", "B", 10)
    pdf.cell(92, 9, f"Subledger: {df['رصيد الأستاذ الفرعي'].sum():,.2f}", border=1, align="C")
    pdf.cell(92, 9, f"General Ledger: {df['رصيد الأستاذ العام'].sum():,.2f}", border=1, align="C")
    pdf.cell(92, 9, f"Net Diff: {df['الفرق (Difference)'].sum():,.2f}", border=1, align="C", ln=True); pdf.ln(6)
    p_df = df.drop(columns=['تفسير الاختلاف'], errors='ignore').rename(columns={'رقم الحساب': 'Account', 'رقم الوثيقة / المرجع': 'Ref', 'تاريخ العملية': 'Date', 'رصيد الأستاذ الفرعي': 'Subledger', 'رصيد الأستاذ العام': 'GL', 'الفرق (Difference)': 'Diff', 'الحالة': 'Status'})
    if 'Status' in p_df.columns: p_df['Status'] = p_df['Status'].apply(lambda x: 'Matched' if 'مطابق' in str(x) else 'Mismatch')
    w = 276 / len(p_df.columns)
    pdf.set_fill_color(30, 58, 138); pdf.set_text_color(255, 255, 255)
    for c in p_df.columns: pdf.cell(w, 8, str(c), border=1, fill=True, align="C")
    pdf.ln(); pdf.set_text_color(0, 0, 0); pdf.set_font("Helvetica", "", 9)
    for _, r in p_df.iterrows():
        pdf.set_fill_color(254, 226, 226) if r.get('Status') == 'Mismatch' else pdf.set_fill_color(255, 255, 255)
        for c in p_df.columns: pdf.cell(w, 7, f"{r[c]:,.2f}" if isinstance(r[c], (int, float)) else str(r[c])[:20], border=1, fill=True, align="C")
        pdf.ln()
    return bytes(pdf.output())

for k, v in [('recon_df', None), ('history', []), ('mode', 'Account')]:
    if k not in st.session_state: st.session_state[k] = v

t1, t2 = st.tabs(["⚖️ المطابقة والإحصائيات", "📜 سجل العمليات"])

with t1:
    with st.expander("🧪 تحميل ملفات تجريبية"):
        s_sub = pd.DataFrame({'Account_ID': ['1010', '1010', '1020', '1030', '1040'], 'Doc_Ref': ['INV-1', 'INV-2', 'BIL-1', 'JV-1', 'EXP-1'], 'Date': ['2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-05'], 'Amount': [5000, 3000, 4500, 12000, 1500]})
        s_gl = pd.DataFrame({'GL_Account': ['1010', '1010', '1020', '1030', '1050'], 'Reference': ['INV-1', 'INV-2', 'BIL-1', 'JV-1', 'ADJ-1'], 'Date': ['2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04', '2026-12-06'], 'Balance': [5000, 3000, 4000, 12000, 2000]})
        b1, b2 = io.BytesIO(), io.BytesIO()
        with pd.ExcelWriter(b1, engine='openpyxl') as w: s_sub.to_excel(w, index=False)
        with pd.ExcelWriter(b2, engine='openpyxl') as w: s_gl.to_excel(w, index=False)
        c_d1, c_d2 = st.columns(2)
        c_d1.download_button("⬇️ Subledger تجريبي", b1.getvalue(), "Sub_Test.xlsx")
        c_d2.download_button("⬇️ GL تجريبي", b2.getvalue(), "GL_Test.xlsx")
    u1, u2 = st.columns(2)
    f_sub = u1.file_uploader("1️⃣ ملف الأستاذ الفرعي (Subledger)", type=["xlsx", "xls", "csv"])
    f_gl = u2.file_uploader("2️⃣ ملف الأستاذ العام (GL)", type=["xlsx", "xls", "csv"])

    if f_sub and f_gl:
        try:
            df_s = pd.read_csv(f_sub) if f_sub.name.endswith('.csv') else pd.read_excel(f_sub)
            df_g = pd.read_csv(f_gl) if f_gl.name.endswith('.csv') else pd.read_excel(f_gl)
            lvl = st.radio("مستوى المطابقة:", ["إجمالية (الحساب فقط)", "تفصيلية (الحساب + الوثيقة + التاريخ)"], horizontal=True)
            c1, c2, c3, c4 = st.columns(4)
            sa = c1.selectbox("الحساب (الفرعي)", df_s.columns); sm = c2.selectbox("المبلغ (الفرعي)", df_s.columns)
            ga = c3.selectbox("الحساب (العام)", df_g.columns); gm = c4.selectbox("المبلغ (العام)", df_g.columns)
            
            use_r, use_d = False, False
            if lvl == "تفصيلية (الحساب + الوثيقة + التاريخ)":
                d1, d2, d3, d4 = st.columns(4)
                so, go_cols = ["(تجاهل)"] + list(df_s.columns), ["(تجاهل)"] + list(df_g.columns)
                sr = d1.selectbox("الوثيقة (الفرعي)", so); gr = d2.selectbox("الوثيقة (العام)", go_cols)
                sd = d3.selectbox("التاريخ (الفرعي)", so); gd = d4.selectbox("التاريخ (العام)", go_cols)
                use_r = (sr != "(تجاهل)" and gr != "(تجاهل)"); use_d = (sd != "(تجاهل)" and gd != "(تجاهل)")

            if st.button("🔍 بدء المطابقة الآن"):
                df_s['رقم الحساب'] = df_s[sa].astype(str).str.strip()
                df_g['رقم الحساب'] = df_g[ga].astype(str).str.strip()
                keys = ['رقم الحساب']
                if use_r:
                    df_s['رقم الوثيقة / المرجع'] = df_s[sr].astype(str).str.strip()
                    df_g['رقم الوثيقة / المرجع'] = df_g[gr].astype(str).str.strip()
                    keys.append('رقم الوثيقة / المرجع')
                if use_d:
                    df_s['تاريخ العملية'] = pd.to_datetime(df_s[sd], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df_s[sd].astype(str))
                    df_g['تاريخ العملية'] = pd.to_datetime(df_g[gd], errors='coerce').dt.strftime('%Y-%m-%d').fillna(df_g[gd].astype(str))
                    keys.append('تاريخ العملية')
                gs = df_s.groupby(keys)[sm].sum().reset_index().rename(columns={sm: 'رصيد الأستاذ الفرعي'})
                gg = df_g.groupby(keys)[gm].sum().reset_index().rename(columns={gm: 'رصيد الأستاذ العام'})
                rec = pd.merge(gs, gg, on=keys, how='outer').fillna(0)
                rec['الفرق (Difference)'] = rec['رصيد الأستاذ الفرعي'] - rec['رصيد الأستاذ العام']
                rec['الحالة'] = rec['الفرق (Difference)'].apply(lambda x: '✅ مطابق' if round(x, 2) == 0 else '❌ يوجد فرق')
                rec['تفسير الاختلاف'] = rec.apply(explain_diff, axis=1)
                st.session_state.recon_df = rec
                st.session_state.mode = "Detailed" if len(keys) > 1 else "Account"
                st.session_state.history.insert(0, {"التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"), "الفرعي": f_sub.name, "العام": f_gl.name, "النوع": st.session_state.mode, "فروقات": len(rec[rec['الحالة'] == '❌ يوجد فرق']), "data": rec.copy()})

            if st.session_state.recon_df is not None:
                rec = st.session_state.recon_df
                tot, mat, unm = len(rec), len(rec[rec['الحالة'] == '✅ مطابق']), len(rec[rec['الحالة'] == '❌ يوجد فرق'])
                rate = (mat / tot * 100) if tot > 0 else 0.0
                
                st.subheader("📊 لوحة الإحصائيات المتقدمة")
                m1, m2, m3 = st.columns(3)
                m1.metric("إجمالي الفرعي", f"{rec['رصيد الأستاذ الفرعي'].sum():,.2f}")
                m2.metric("إجمالي العام", f"{rec['رصيد الأستاذ العام'].sum():,.2f}")
                m3.metric("صافي الفروقات", f"{rec['الفرق (Difference)'].sum():,.2f}")
                
                s1, s2, s3, s4 = st.columns(4)
                s1.metric("إجمالي البنود", tot); s2.metric("✅ متطابق", mat); s3.metric("❌ غير متطابق", unm); s4.metric("🎯 نسبة النجاح", f"{rate:.1f}%")
                
                g1, g2 = st.columns(2)
                g1.plotly_chart(px.pie(names=['متطابق', 'غير متطابق'], values=[mat, unm], title="نسبة المطابقة", color=['متطابق', 'غير متطابق'], color_discrete_map={'متطابق': '#10b981', 'غير متطابق': '#ef4444'}, hole=0.45), use_container_width=True)
                fig_b = go.Figure(data=[go.Bar(name='الفرعي', x=rec['رقم الحساب'], y=rec['رصيد الأستاذ الفرعي']), go.Bar(name='العام', x=rec['رقم الحساب'], y=rec['رصيد الأستاذ العام'])])
                fig_b.update_layout(barmode='group', title="مقارنة الأرصدة حسب الحساب")
                g2.plotly_chart(fig_b, use_container_width=True)
                
                st.subheader("📋 تفاصيل البنود وتفسير الفروقات")
                flt = st.radio("تصفية:", ["عرض الكل", "الفروقات فقط"], horizontal=True)
                st.dataframe(rec[rec['الحالة'] == '❌ يوجد فرق'] if flt == "الفروقات فقط" else rec, use_container_width=True)
                
                st.subheader("🤖 المساعد المحاسبي الذكي")
                diffs = rec[rec['الحالة'] == '❌ يوجد فرق']
                if diffs.empty: st.success("🎉 جميع الحسابات متطابقة تماماً!")
                elif st.button("✨ تحليل الفروقات واقتراح قيود التسوية"):
                    for _, r in diffs.iterrows():
                        acc, sv, gv, dv, rsn = r['رقم الحساب'], r['رصيد الأستاذ الفرعي'], r['رصيد الأستاذ العام'], r['الفرق (Difference)'], r['تفسير الاختلاف']
                        ad = abs(dv)
                        st.info(f"**الحساب:** {acc} | **الفرعي:** {sv:,.2f} | **العام:** {gv:,.2f} | **الفرق:** {dv:,.2f} — **السبب:** {rsn}")
                        if gv == 0 or dv > 0: st.code(f"من حـ/ {acc}   {ad:,.2f}\n  إلى حـ/ حساب التسويات / الطرف المقابل   {ad:,.2f}")
                        else: st.code(f"من حـ/ حساب التسويات / الطرف المقابل   {ad:,.2f}\n  إلى حـ/ {acc}   {ad:,.2f}")

                dl1, dl2 = st.columns(2)
                xl = io.BytesIO()
                with pd.ExcelWriter(xl, engine='openpyxl') as w: rec.to_excel(w, index=False, sheet_name='Reconciliation')
                dl1.download_button("📊 تحميل تقرير Excel", xl.getvalue(), "Reconciliation.xlsx")
                dl2.download_button("📄 تحميل تقرير PDF", make_pdf(rec, st.session_state.mode), "Reconciliation.pdf", mime="application/pdf")
        except Exception as e:
            st.error(f"خطأ في المعالجة: {e}")

with t2:
    st.subheader("📜 سجل عمليات المطابقة")
    if not st.session_state.history: st.info("لا توجد عمليات مسجلة بعد.")
    else:
        st.dataframe(pd.DataFrame([{k: v for k, v in h.items() if k != "data"} for h in st.session_state.history]), use_container_width=True)
        idx = st.selectbox("معاينة عملية:", range(len(st.session_state.history)), format_func=lambda i: f"{st.session_state.history[i]['التاريخ']} | {st.session_state.history[i]['الفرعي']}")
        st.dataframe(st.session_state.history[idx]["data"], use_container_width=True)
        if st.button("🗑️ مسح السجل"): st.session_state.history = []; st.rerun()
