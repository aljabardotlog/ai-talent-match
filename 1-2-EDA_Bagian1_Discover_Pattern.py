import os
import psycopg2
import pandas as pd
from dotenv import load_dotenv

# === Load environment dari .env ===
load_dotenv()

# === Koneksi ke PostgreSQL ===
conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    port=os.getenv("DB_PORT")
)

# 1) Ambil data gabungan
df = pd.read_sql("SELECT * FROM vw_eda_employee_profile;", conn)

# 2) Cek bentuk data
print(df.shape)
print(df.head(3))

# 3) Distribusi rating & proporsi High vs NonHigh
print(df['rating'].value_counts(dropna=False).sort_index())
print(df['performance_group'].value_counts(normalize=True).round(3))

# 4) Ringkas psikometri per grup
num_cols = ['iq','gtq','tiki','pauli','faxtor','years_of_service_months']
print(df.groupby('performance_group')[num_cols].mean().round(2))

# 5) Ringkas kompetensi per pilar (contoh 5 pilar utama)
pillars = ['comp_cex','comp_gdr','comp_ids','comp_qdd','comp_sea',
           'comp_sto','comp_vcu','comp_lie','comp_ftc','comp_csi','comp_avg_all']
print(df.groupby('performance_group')[pillars].mean().round(2))

# OPTIONAL: simpan ke CSV buat dicek di Excel/BI
df.to_csv("eda_employee_profile.csv", sep=';', index=False)
print("✅ Saved: eda_employee_profile.csv (delimiter = ;)")

# Tutup koneksi
conn.close()
