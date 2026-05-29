import streamlit as st
import pandas as pd
import plotly.express as px
import google.generativeai as genai
import os
from google.api_core.exceptions import ResourceExhausted

# ── Config ──────────────────────────────────────────────
st.set_page_config(page_title="Lead Generation Dashboard", layout="wide")
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel("gemini-2.0-flash")

# ── Session state for chat ───────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Header ───────────────────────────────────────────────
st.title("📊 Lead Generation Dashboard")
st.caption("Upload CSV leads kamu → AI langsung analisis & visualisasi")

# ── Upload CSV ───────────────────────────────────────────
uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

if uploaded_file:
    df = pd.read_csv(uploaded_file)
    st.success(f"✅ {len(df)} leads berhasil dimuat!")

    # ── Preview ─────────────────────────────────────────
    with st.expander("🔍 Preview Data"):
        st.dataframe(df.head(10), use_container_width=True)

    # ── Auto Charts ─────────────────────────────────────
    st.subheader("📈 Visualisasi Otomatis")
    cols = df.columns.tolist()
    cat_cols = df.select_dtypes(include="object").columns.tolist()
    num_cols = df.select_dtypes(include="number").columns.tolist()

    if cat_cols:
        col1, col2 = st.columns(2)
        with col1:
            col_pick = st.selectbox("Pilih kolom untuk chart", cat_cols)
            vc = df.value_counts(col_pick).reset_index()
            vc.columns = ["kategori", "jumlah"]
            fig = px.bar(
                vc, x="kategori", y="jumlah",
                title=f"Distribusi {col_pick}"
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig2 = px.pie(
                df, names=col_pick,
                title=f"Proporsi {col_pick}"
            )
            st.plotly_chart(fig2, use_container_width=True)

    # ── AI Insights ──────────────────────────────────────
    st.subheader("🤖 AI Insights")
    if st.button("Generate Insights dari Data"):
        with st.spinner("AI sedang menganalisis..."):
            sample = df.head(50).to_string()
            prompt = f"""
Kamu adalah analis leads profesional.
Berikut sample data leads:

{sample}

Berikan:
1. Ringkasan singkat data ini (2-3 kalimat)
2. 3 insight paling penting untuk tim sales
3. Rekomendasi aksi nyata berdasarkan data

Jawab dalam Bahasa Indonesia, singkat dan to the point.
"""
            try:
                response = model.generate_content(prompt)
                st.markdown(response.text)
            except ResourceExhausted:
                st.error("⚠️ Batas limit akun gratisan (5 request/menit) tercapai. Silakan tunggu sekitar 1 menit, lalu klik tombol kembali.")

    # ── Chat with Data ───────────────────────────────────
    st.subheader("💬 Tanya tentang Data Kamu")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question := st.chat_input("Contoh: Berapa leads yang statusnya Closed?"):
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Berpikir..."):
                context = df.head(100).to_string()
                full_prompt = f"""
Data CSV leads (100 baris pertama):
{context}

Kolom yang ada: {', '.join(cols)}

Pertanyaan user: {question}

Jawab berdasarkan data di atas. Kalau butuh hitungan, lakukan dengan teliti.
Jawab dalam Bahasa Indonesia.
"""
                try:
                    response = model.generate_content(full_prompt)
                    st.markdown(response.text)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response.text
                    })
                except ResourceExhausted:
                    st.error("⚠️ Batas limit akun gratisan (5 request/menit) tercapai. Tunggu 1 menit ya, baru kirim pesan lagi.")

else:
    st.info("👆 Upload file CSV leads kamu untuk memulai")
    st.markdown("""
    **Contoh kolom CSV yang cocok:**
    - `name`, `email`, `company`, `status`, `source`, `value`, `date`
    """)
