import psycopg2
import pandas as pd
from psycopg2.extras import execute_values
from dotenv import load_dotenv
import os

# === ENV & DB ===
load_dotenv()
conn = psycopg2.connect(
    host=os.getenv("DB_HOST"),
    database=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    port=os.getenv("DB_PORT")
)
cur = conn.cursor()

# === READ CSV ===
csv_path = "data/strengths.csv"  # ganti sesuai lokasi file
df = pd.read_csv(csv_path, sep=";")

# Bersihkan header & kolom
df.columns = df.columns.str.strip().str.lower()

# Pastikan kolom terpenting ada & urut
expected = ["employee_id", "rank", "theme"]
missing = [c for c in expected if c not in df.columns]
if missing:
    raise ValueError(f"Kolom hilang di CSV: {missing}")
df = df[expected]

# Trim whitespaces pada string
df["employee_id"] = df["employee_id"].astype(str).str.strip()
df["theme"] = df["theme"].astype(str).str.strip()

# Kosong/whitespace -> NaN pada theme
df["theme"] = df["theme"].replace(r"^\s*$", pd.NA, regex=True)

# Konversi rank ke integer; baris invalid dibuang
df["rank"] = pd.to_numeric(df["rank"], errors="coerce").astype("Int64")
df = df[df["rank"].notna() & df["employee_id"].notna()]  # wajib ada employee_id & rank

# NaN -> None supaya jadi NULL di PostgreSQL
df = df.where(pd.notnull(df), None)

# === BULK INSERT ===
records = df.values.tolist()  # [employee_id, rank, theme]
query = """
    INSERT INTO strengths (employee_id, rank, theme)
    VALUES %s
    ON CONFLICT (employee_id, rank) DO NOTHING;
"""
execute_values(cur, query, records, page_size=1000)
conn.commit()

cur.close()
conn.close()
print("✅ strengths: import sukses (bulk, conflict-safe)!")
