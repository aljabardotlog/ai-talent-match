# 🧠 AI Talent Match

> **Program Language:** Python => 3.10.13    
> **Database:** PostgreSQL  
> **App Type:** Streamlit Dashboard + AI (OpenRouter API)

Jangan lupa rename env.txt menjadi `.env` dan sesuaikan dengan environment di local.

## 🧩 1 — Siapkan Data dan Database

Dalam pembuatan tabel bisa dengan menjalankan perintah SQL yang ada pada file "query.sql" sampai dengan baris ke 50

# Tabel
- `dim_companies`
- `dim_areas`
- `dim_positions`
- `dim_departments`
- `dim_divisions`
- `dim_directorates`
- `dim_grades`
- `dim_education`
- `dim_majors`
- `dim_competency_pillars`
- `employees`
- `profiles_psych`
- `papi_scores`
- `strengths`
- `performance_yearly`
- `competencies_yearly`

# Load Data
Untuk mengurangi missing data, sebaiknya export ke csv masing-masing data yang ada pada file "Study_Case_DA ORI.xlsx" terus di load sesuai nama tabel

**Rumusnya:**
SuccessScore = 0.4 * Competency + 0.3 * Psychometric + 0.2 * Strengths + 0.1 * Tenure

- Jalankan file python 1-1-LoadData.py untuk melakukan load data sesuaikan datanya dan scriptnya dengan file csv dan tabel tujuan
- Jalankan file python 1-2-EDA_Bagian1_Discover_Pattern.py untuk EDA (Exploratory Data Analysis) pattern
- Jalankan file python 1-3-Success_Pattern_Discovery.ipynb untuk menentukan success pettern berdasarkan rumus tadi.


## 🧩 2 — Join Tabel

Pada bagian ini kita akan coba mengulang kembali apa yang telah kita lakukan sebelumnya dengan menggunakan data yang ada pada database postgresql. Join beberapa tabel sesuai kebutuhan untuk menentukan high performance :
- Nilai Kompetensi **GDR**, **SEA**, and **CSI**
- Psikomotorik (**Pauli**, **GTQ**)
- Strength **Futuristic**, **Learner**, and **Belief**

Jalankan perintah SQL yang ada pada file "query.sql" :
- Baris 155 sampai dengan 166 - vw_latest_performance - rating terbaru per karyawan
- Baris 170 sampai dengan 186 - vw_competencies_pivot - kompetensi per pilar (GDR, CEX, IDS, QDD, STO, SEA, VCU, LIE, FTC, CSI)
- Baris 190 sampai dengan 214 - vw_papi_pivot - PAPI (Personality and Preference Inventory)
- Baris 217 sampai dengan 220 - vw_strength_top1 - Top Strength per karyawan
- Baris 227 sampai dengan 261 - vw_eda_employee_profile - EDA (Exploratory Data Analysis)
- Baris 266 sampai dengan 298 - vw_tv_baseline - Baseline Score
- Baris 303 sampai dengan 351 - vw_tv_match_rate - Kesesuaian kandidat dengan TV
- Baris 354 sampai dengan 362 - vw_tgv_match_rate - Kesesuaian kandidat dengan TGV
- Baris 365 sampai dengan 372 - vw_final_match_rate - Score Akhir
- Baris 375 sampai dengan 400 - vw_talent_scorecard - Gabungan semua hasil karyawan
- Baris 406 sampai dengan 454 - vw_tv_match_enriched - Untuk kebutuhan CSV agar mudah dieksekusi menggunakan Jupiter (.ipynb)

## 🧩 3 — Talent Scorecard

Sebelum menggunakan streamlit, coba jalankan 3-talent_scorecard_from_step_2.ipynb. Makanya di proses sebelumnya dibutuhkan view vw_tv_match_enriched untuk export data ke csv. Boleh dibilang ini versi manual dari goal.

Terakhir jalankan streamlit dengan ```streamlit run 3-AI_Talent_Streamlit.py```

Adapun hasil akhir, atau contoh screen shoot dari streamlit pada file ```3-AI_Talent_Streamlit_OUTPUT.pdf```


Thank you

