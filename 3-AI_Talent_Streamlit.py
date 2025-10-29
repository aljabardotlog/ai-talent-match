# ==============================================================
# app_postgres.py — AI Talent App (Direct PostgreSQL)
# ==============================================================

import os
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import psycopg2
import psycopg2.extras as pgx
import requests
from dotenv import load_dotenv

# ------------------
# Setup & Config
# ------------------
load_dotenv()
st.set_page_config(page_title="AI Talent App (Postgres)", layout="wide")

DB_CFG = dict(
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "talent_match"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", ""),
    port=os.getenv("DB_PORT", "5432"),
)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
print(OPENROUTER_API_KEY)
# ------------------
# DB Helpers
# ------------------
def get_conn():
    return psycopg2.connect(**DB_CFG)

def read_sql_df(sql: str, params=None) -> pd.DataFrame:
    with get_conn() as conn, conn.cursor(cursor_factory=pgx.RealDictCursor) as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return pd.DataFrame(rows)

@st.cache_data
def fetch_employee_master() -> pd.DataFrame:
    """
    Ambil master info (employee_id, fullname, role/directorate/grade)
    View mungkin beda-beda, jadi cek kolom yang tersedia dulu.
    """
    # Cek kolom yang tersedia di view
    cols_df = read_sql_df("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'vw_eda_employee_profile';
    """)
    cols = [c.lower() for c in cols_df['column_name'].tolist()]

    # Tentukan kolom mana yang bisa dipakai
    role_col = 'position_id' if 'position_id' in cols else (
        'department_id' if 'department_id' in cols else (
            'company_id' if 'company_id' in cols else None
        )
    )
    dir_col = 'directorate_id' if 'directorate_id' in cols else None
    grade_col = 'grade_id' if 'grade_id' in cols else None

    # Bangun query dinamis
    select_parts = ["employee_id", "COALESCE(fullname, employee_id) AS fullname"]
    if role_col:
        select_parts.append(f"{role_col}::text AS role")
    if dir_col:
        select_parts.append(f"{dir_col}::text AS directorate")
    if grade_col:
        select_parts.append(f"{grade_col}::text AS grade")

    sql = f"SELECT {', '.join(select_parts)} FROM vw_eda_employee_profile"
    df = read_sql_df(sql)
    return df


def recompute_all(benchmark_ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Recompute baseline (median) dari benchmark_ids, lalu hitung:
      - tv_match_rate (per TV)
      - tgv_match_rate (avg per TGV)
      - final_match_rate (avg semua TGV)
    Return: tv_df, tgv_df, fin_df
    """
    if not benchmark_ids:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    # Gunakan raw triple single quotes agar Pylance tidak salah parsing kutip/kurung.
    sql = r"""
        WITH raw AS (
            SELECT employee_id, 'Cognitive' AS tgv_name, 'iq' AS tv_name, iq::numeric AS tv_value FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Cognitive','gtq', gtq::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Personality','pauli', pauli::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Personality','faxtor', faxtor::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Personality','tiki', tiki::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_cex', comp_cex::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_gdr', comp_gdr::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_ids', comp_ids::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_qdd', comp_qdd::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_sto', comp_sto::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_sea', comp_sea::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_vcu', comp_vcu::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_lie', comp_lie::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_ftc', comp_ftc::numeric FROM vw_eda_employee_profile
            UNION ALL SELECT employee_id, 'Competency','comp_csi', comp_csi::numeric FROM vw_eda_employee_profile
        ),
        bench AS (
            SELECT * FROM raw WHERE employee_id = ANY(%s)
        ),
        baseline AS (
            SELECT
                tv_name,
                tgv_name,
                ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY tv_value))::numeric, 2) AS baseline_score
            FROM bench
            GROUP BY tv_name, tgv_name
        ),
        tv AS (
            SELECT
                r.employee_id,
                r.tgv_name,
                r.tv_name,
                b.baseline_score,
                r.tv_value::numeric AS user_score,
                ROUND(
                    CASE
                        WHEN b.baseline_score IS NULL OR b.baseline_score = 0 OR r.tv_value IS NULL THEN NULL
                        ELSE (r.tv_value / b.baseline_score) * 100
                    END, 2
                ) AS tv_match_rate
            FROM raw r
            JOIN baseline b USING (tv_name, tgv_name)
        ),
        tgv AS (
            SELECT
                employee_id,
                tgv_name,
                ROUND(AVG(tv_match_rate)::numeric, 2) AS tgv_match_rate
            FROM tv
            GROUP BY employee_id, tgv_name
        ),
        fin AS (
            SELECT
                employee_id,
                ROUND(AVG(tgv_match_rate)::numeric, 2) AS final_match_rate
            FROM tgv
            GROUP BY employee_id
        )
        SELECT 'TV' AS lvl,
            t.employee_id,
            t.tgv_name,
            t.tv_name,
            t.baseline_score,
            t.user_score,
            t.tv_match_rate,
            NULL::numeric AS tgv_match_rate,
            NULL::numeric AS final_match_rate
        FROM tv t
        UNION ALL
        SELECT 'TGV',
            g.employee_id,
            g.tgv_name,
            NULL AS tv_name,
            NULL::numeric AS baseline_score,
            NULL::numeric AS user_score,
            NULL::numeric AS tv_match_rate,
            g.tgv_match_rate,
            NULL::numeric AS final_match_rate
        FROM tgv g
        UNION ALL
        SELECT 'FIN',
            f.employee_id,
            NULL AS tgv_name,
            NULL AS tv_name,
            NULL::numeric AS baseline_score,
            NULL::numeric AS user_score,
            NULL::numeric AS tv_match_rate,
            NULL::numeric AS tgv_match_rate,
            f.final_match_rate
        FROM fin AS f;
        """


    df = read_sql_df(sql, (benchmark_ids,))

    # Split ke 3 dataframe
    tv_df  = df[df['lvl'] == 'TV' ][['employee_id','tgv_name','tv_name','baseline_score','user_score','tv_match_rate']].reset_index(drop=True)
    tgv_df = df[df['lvl'] == 'TGV'][['employee_id','tgv_name','tgv_match_rate']].reset_index(drop=True)
    fin_df = df[df['lvl'] == 'FIN'][['employee_id','final_match_rate']].reset_index(drop=True)

    # Cast numerik
    for c in ['baseline_score','user_score','tv_match_rate']:
        if c in tv_df.columns:  tv_df[c]  = pd.to_numeric(tv_df[c],  errors='coerce')
    for c in ['tgv_match_rate']:
        if c in tgv_df.columns: tgv_df[c] = pd.to_numeric(tgv_df[c], errors='coerce')
    for c in ['final_match_rate']:
        if c in fin_df.columns: fin_df[c] = pd.to_numeric(fin_df[c], errors='coerce')

    return tv_df, tgv_df, fin_df


# ------------------
# LLM Helpers
# ------------------

# def call_openrouter(prompt: str, model: str = "openai/gpt-4o-mini") -> str:
def call_openrouter(prompt: str, model: str = "meta-llama/llama-3.3-8b-instruct:free") -> str: 
    if not OPENROUTER_API_KEY:
        return ""
    try:
        r = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json"},
            data=json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are an HR analytics assistant. Write concise Indonesian business text."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.4,
            }),
            timeout=45
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        st.warning(f"LLM error/fallback: {e}")
        return ""

def fallback_job_profile(role, level, purpose, top_tgv, top_tvs):
    lines = [
        f"**Role**: {role}  |  **Level**: {level}",
        f"**Purpose**: {purpose}",
        "",
        "### Key Responsibilities",
        "- Menganalisis data dan menyusun insight yang berdampak bisnis.",
        "- Mendesain metrik, eksperimen, dan pelaporan berkala.",
        "- Berkolaborasi lintas fungsi untuk memvalidasi temuan.",
        "- Menyusun rekomendasi berprioritas dan action plan.",
        "",
        "### Required Competencies",
        f"- Dominan pada domain: **{', '.join(top_tgv[:3])}**.",
        f"- Prioritas variabel: {', '.join([f'{n} ({round(s,1)}%)' for n,s in top_tvs[:6]])}",
        "",
        "### Nice-to-have",
        "- Pengalaman BI/visualisasi, manajemen stakeholder, problem solving kuat.",
        "",
        "_Rationale: Profil dibentuk dari median benchmark terpilih & kesesuaian kandidat pada TGV/TV utama._",
    ]
    return "\n".join(lines)

# ------------------
# UI — Sidebar
# ------------------
st.sidebar.title("⚙️ Settings (PostgreSQL)")
st.sidebar.write(f"DB: **{DB_CFG['database']}** @ {DB_CFG['host']}:{DB_CFG['port']}")

master = fetch_employee_master()
all_ids = sorted(master['employee_id'].unique().tolist())

st.sidebar.markdown("### Vacancy Inputs")
role_name   = st.sidebar.text_input("Role name", value="Data Analyst")
job_level   = st.sidebar.text_input("Job level", value="Middle")
role_purpose= st.sidebar.text_area("Role purpose", value="Deliver insights that drive business decisions and efficiency.")
# benchmarks  = st.sidebar.multiselect("Benchmark employee IDs (max 3)", all_ids, max_selections=3)
# === Build label dictionary (fullname + ID)
if 'fullname' in master.columns:
    emp_label_map = {f"{row.fullname} ({row.employee_id})": row.employee_id for _, row in master.iterrows()}
else:
    emp_label_map = {eid: eid for eid in all_ids}

# === Multiselect dengan label nama + ID, tapi value tetap ID
benchmarks_labels = st.sidebar.multiselect(
    "Benchmark employees (max 3)",
    options=list(emp_label_map.keys()),
    max_selections=3
)
benchmarks = [emp_label_map[label] for label in benchmarks_labels]

gen_btn = st.sidebar.button("🚀 Generate & Recompute")

# ------------------
# Main
# ------------------
st.title("AI Talent App & Dashboard — PostgreSQL Live")

m1, m2, m3 = st.columns(3)

# 1️⃣ Total employees
m1.metric("Total Employees", len(all_ids))

# 2️⃣ Hitung kolom label yang tersedia
label_cols = [c for c in ['role','directorate','grade'] if c in master.columns]
if label_cols:
    filled_labels = master[label_cols].notna().all(axis=1).sum()
    m2.metric(f"Have Labels ({'/'.join(label_cols)})", filled_labels)
else:
    m2.metric("Have Labels", 0)

# 3️⃣ Jumlah domain TGV
m3.metric("TGV Domains (fixed)", 3 + 10)


st.divider()

if not benchmarks:
    st.info("Pilih **benchmark employee IDs** dulu di sidebar lalu klik **Generate & Recompute**.")
    st.stop()

# --- Recompute via SQL ---
tv_df, tgv_df, fin_df = recompute_all(benchmarks)

# --- Scorecard & ranking (gabung master labels) ---
scorecard = master.merge(fin_df, on="employee_id", how="right")
scorecard['match_category'] = pd.cut(
    scorecard['final_match_rate'],
    bins=[-np.inf,80,90,100,np.inf],
    labels=['Below Match','Potential Match','Strong Match','Benchmark Match']
)
ranked = scorecard.sort_values('final_match_rate', ascending=False).reset_index(drop=True)
ranked['rank'] = np.arange(1, len(ranked)+1)

st.subheader("📊 Ranked Talent List")
rank_cols = ['rank','employee_id','fullname','role','directorate','grade','final_match_rate','match_category']
rank_cols = [c for c in rank_cols if c in ranked.columns]
st.dataframe(ranked[rank_cols].head(50), use_container_width=True)

# --- Charts ---
c1, c2 = st.columns(2)
with c1:
    fig_hist = px.histogram(ranked, x='final_match_rate', nbins=20, title="Distribusi Final Match Rate")
    st.plotly_chart(fig_hist, use_container_width=True)

with c2:
    avg_tgv = tgv_df.groupby('tgv_name')['tgv_match_rate'].mean().sort_values(ascending=False).reset_index()
    fig_tgv = px.bar(avg_tgv, x='tgv_name', y='tgv_match_rate', title="Rata-rata Match per TGV")
    st.plotly_chart(fig_tgv, use_container_width=True)

# Radar untuk top-1
def radar_figure(emp_id: str) -> go.Figure | None:
    d = tgv_df[tgv_df['employee_id'] == emp_id]
    if d.empty:
        return None
    s = d.groupby('tgv_name')['tgv_match_rate'].mean().sort_index()
    labels = s.index.tolist()
    values = s.values.tolist()
    labels += [labels[0]]
    values += [values[0]]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=values, theta=labels, fill='toself', name=str(emp_id)))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, max(100, np.nanmax(values)+5)])
        ),
        showlegend=False,
        title=f"Radar — {emp_id}"
    )
    return fig

top_emp = ranked.iloc[0]['employee_id']
st.subheader(f"🧭 Radar — Top Candidate ({top_emp})")
st.plotly_chart(radar_figure(top_emp), use_container_width=False)

# --- AI Generation ---
st.subheader("🤖 AI-Generated Job Profile & Narrative")

top_tgv_names = avg_tgv['tgv_name'].tolist()
top_tv = (tv_df.groupby('tv_name')['tv_match_rate'].mean()
          .sort_values(ascending=False).reset_index())
top_tv_pairs = list(zip(top_tv['tv_name'].tolist(), top_tv['tv_match_rate'].tolist()))

prompt = f"""
You are an HR analytics assistant. Write a concise Indonesian job profile.

Inputs:
- Role: {role_name}
- Level: {job_level}
- Purpose: {role_purpose}
- Benchmarks: {', '.join(benchmarks)}
- Strongest TGV: {', '.join(top_tgv_names[:3])}
- Top TVs: {', '.join([f"{n} ({round(s,1)}%)" for n,s in top_tv_pairs[:8]])}

Write:
1) Job Purpose (2 kalimat)
2) 6–8 Key Responsibilities (bullets)
3) 6–8 Required Competencies (campur Cognitive/Competency/Personality)
4) Nice-to-have (bullets)
5) Satu paragraf rationale yang refer ke benchmark & pola TGV/TV
"""

if gen_btn:
    with st.spinner("🔮 Generating AI Job Profile..."):
        ai_text = ""
        error_text = ""
        if not OPENROUTER_API_KEY:
            error_text = "❌ OPENROUTER_API_KEY tidak tersedia di environment (.env)"
        else:
            try:
                r = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    data=json.dumps({
                        "model": "meta-llama/llama-3.3-8b-instruct:free",
                        "messages": [
                            {"role": "system", "content": "You are an HR analytics assistant. Write concise Indonesian business text."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.4,
                    }),
                    timeout=60
                )
                if r.status_code != 200:
                    error_text = f"❌ OpenRouter API Error {r.status_code}: {r.text}"
                else:
                    j = r.json()
                    ai_text = j.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                    if not ai_text:
                        error_text = "⚠️ Response kosong dari OpenRouter."
            except Exception as e:
                error_text = f"⚠️ Exception: {e}"

        # --- Fallback kalau gagal atau kosong ---
        if not ai_text:
            st.warning("⚠️ Gagal memanggil LLM, menggunakan fallback job profile.")
            ai_text = fallback_job_profile(role_name, job_level, role_purpose, top_tgv_names, top_tv_pairs)

        # --- Tampilkan hasil ---
        st.markdown(ai_text)

        # --- Debug log tambahan kalau error ---
        if error_text:
            st.error("**Debug Info:**\n\n" + error_text)



# --- Downloads ---
st.divider()
st.subheader("⬇️ Download CSV")
tv_out  = tv_df.copy();  tv_out['tv_match_rate']  = tv_out['tv_match_rate'].round(2)
tgv_out = tgv_df.copy(); tgv_out['tgv_match_rate'] = tgv_out['tgv_match_rate'].round(2)
fin_out = ranked.copy(); fin_out['final_match_rate'] = fin_out['final_match_rate'].round(2)

st.download_button("TV Match (CSV)",  data=tv_out.to_csv(index=False, sep=';').encode('utf-8'),
                   file_name="tv_match_recomputed_db.csv",  mime="text/csv")
st.download_button("TGV Match (CSV)", data=tgv_out.to_csv(index=False, sep=';').encode('utf-8'),
                   file_name="tgv_match_recomputed_db.csv", mime="text/csv")
st.download_button("Ranked Talent (CSV)", data=fin_out.to_csv(index=False, sep=';').encode('utf-8'),
                   file_name="ranked_talent_db.csv",        mime="text/csv")

st.caption("© 2025 — AI Talent Match (PostgreSQL Live)")
