-- 1. BUAT TABEL (Script ini di export dari soal)

CREATE TABLE "dim_companies" (
  "company_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_areas" (
  "area_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_positions" (
  "position_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_departments" (
  "department_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_divisions" (
  "division_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_directorates" (
  "directorate_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_grades" (
  "grade_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_education" (
  "education_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_majors" (
  "major_id" serial PRIMARY KEY,
  "name" text UNIQUE NOT NULL
);

CREATE TABLE "dim_competency_pillars" (
  "pillar_code" varchar(3) PRIMARY KEY,
  "pillar_label" text NOT NULL
);

CREATE TABLE "employees" (
  "employee_id" text PRIMARY KEY,
  "fullname" text,
  "nip" text,
  "company_id" int,
  "area_id" int,
  "position_id" int,
  "department_id" int,
  "division_id" int,
  "directorate_id" int,
  "grade_id" int,
  "education_id" int,
  "major_id" int,
  "years_of_service_months" int
);

CREATE TABLE "profiles_psych" (
  "employee_id" text PRIMARY KEY,
  "pauli" numeric,
  "faxtor" numeric,
  "disc" text,
  "disc_word" text,
  "mbti" text,
  "iq" numeric,
  "gtq" int,
  "tiki" int
);

CREATE TABLE "papi_scores" (
  "employee_id" text,
  "scale_code" text,
  "score" int
);

CREATE TABLE "strengths" (
  "employee_id" text,
  "rank" int,
  "theme" text
);

CREATE TABLE "performance_yearly" (
  "employee_id" text,
  "year" int,
  "rating" int
);

CREATE TABLE "competencies_yearly" (
  "employee_id" text,
  "pillar_code" varchar(3),
  "year" int,
  "score" int
);

CREATE UNIQUE INDEX ON "papi_scores" ("employee_id", "scale_code");

CREATE UNIQUE INDEX ON "strengths" ("employee_id", "rank");

CREATE UNIQUE INDEX ON "performance_yearly" ("employee_id", "year");

CREATE INDEX ON "performance_yearly" ("year");

CREATE UNIQUE INDEX ON "competencies_yearly" ("employee_id", "pillar_code", "year");

CREATE INDEX ON "competencies_yearly" ("pillar_code", "year");

COMMENT ON TABLE "dim_competency_pillars" IS 'Codes: GDR, CEX, IDS, QDD, STO, SEA, VCU, LIE, FTC, CSI';

COMMENT ON TABLE "strengths" IS 'CliftonStrengths rank 1..14';

ALTER TABLE "employees" ADD FOREIGN KEY ("company_id") REFERENCES "dim_companies" ("company_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("area_id") REFERENCES "dim_areas" ("area_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("position_id") REFERENCES "dim_positions" ("position_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("department_id") REFERENCES "dim_departments" ("department_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("division_id") REFERENCES "dim_divisions" ("division_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("directorate_id") REFERENCES "dim_directorates" ("directorate_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("grade_id") REFERENCES "dim_grades" ("grade_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("education_id") REFERENCES "dim_education" ("education_id");

ALTER TABLE "employees" ADD FOREIGN KEY ("major_id") REFERENCES "dim_majors" ("major_id");

ALTER TABLE "profiles_psych" ADD FOREIGN KEY ("employee_id") REFERENCES "employees" ("employee_id");

ALTER TABLE "papi_scores" ADD FOREIGN KEY ("employee_id") REFERENCES "employees" ("employee_id");

ALTER TABLE "strengths" ADD FOREIGN KEY ("employee_id") REFERENCES "employees" ("employee_id");

ALTER TABLE "performance_yearly" ADD FOREIGN KEY ("employee_id") REFERENCES "employees" ("employee_id");

ALTER TABLE "competencies_yearly" ADD FOREIGN KEY ("employee_id") REFERENCES "employees" ("employee_id");

ALTER TABLE "competencies_yearly" ADD FOREIGN KEY ("pillar_code") REFERENCES "dim_competency_pillars" ("pillar_code");


-- 2. Tahap Ke 1 Buat View
-- 1) Rating terbaru per karyawan
CREATE OR REPLACE VIEW vw_latest_performance AS
WITH ranked AS (
    SELECT
        p.employee_id,
        p.year,
        p.rating,
        ROW_NUMBER() OVER (PARTITION BY p.employee_id ORDER BY p.year DESC) AS rn
    FROM performance_yearly p
)
SELECT employee_id, year, rating
FROM ranked
WHERE rn = 1;

-- 2) Kompetensi per pilar (pivot per employee-year)
-- Pilar: GDR, CEX, IDS, QDD, STO, SEA, VCU, LIE, FTC, CSI
CREATE OR REPLACE VIEW vw_competencies_pivot AS
SELECT
    c.employee_id,
    c.year,
    MAX(CASE WHEN c.pillar_code = 'GDR' THEN c.score END) AS comp_gdr,
    MAX(CASE WHEN c.pillar_code = 'CEX' THEN c.score END) AS comp_cex,
    MAX(CASE WHEN c.pillar_code = 'IDS' THEN c.score END) AS comp_ids,
    MAX(CASE WHEN c.pillar_code = 'QDD' THEN c.score END) AS comp_qdd,
    MAX(CASE WHEN c.pillar_code = 'STO' THEN c.score END) AS comp_sto,
    MAX(CASE WHEN c.pillar_code = 'SEA' THEN c.score END) AS comp_sea,
    MAX(CASE WHEN c.pillar_code = 'VCU' THEN c.score END) AS comp_vcu,
    MAX(CASE WHEN c.pillar_code = 'LIE' THEN c.score END) AS comp_lie,
    MAX(CASE WHEN c.pillar_code = 'FTC' THEN c.score END) AS comp_ftc,
    MAX(CASE WHEN c.pillar_code = 'CSI' THEN c.score END) AS comp_csi,
    AVG(c.score::numeric) AS comp_avg_all
FROM competencies_yearly c
GROUP BY c.employee_id, c.year;

-- 3) PAPI Kostick dipivot ke kolom (1 baris per employee)
-- Skala contoh: Papi_N, Papi_G, ... (1–9)
CREATE OR REPLACE VIEW vw_papi_pivot AS
SELECT
    ps.employee_id,
    MAX(CASE WHEN ps.scale_code = 'Papi_N' THEN ps.score END) AS papi_n,
    MAX(CASE WHEN ps.scale_code = 'Papi_G' THEN ps.score END) AS papi_g,
    MAX(CASE WHEN ps.scale_code = 'Papi_A' THEN ps.score END) AS papi_a,
    MAX(CASE WHEN ps.scale_code = 'Papi_L' THEN ps.score END) AS papi_l,
    MAX(CASE WHEN ps.scale_code = 'Papi_P' THEN ps.score END) AS papi_p,
    MAX(CASE WHEN ps.scale_code = 'Papi_I' THEN ps.score END) AS papi_i,
    MAX(CASE WHEN ps.scale_code = 'Papi_T' THEN ps.score END) AS papi_t,
    MAX(CASE WHEN ps.scale_code = 'Papi_V' THEN ps.score END) AS papi_v,
    MAX(CASE WHEN ps.scale_code = 'Papi_X' THEN ps.score END) AS papi_x,
    MAX(CASE WHEN ps.scale_code = 'Papi_S' THEN ps.score END) AS papi_s,
    MAX(CASE WHEN ps.scale_code = 'Papi_B' THEN ps.score END) AS papi_b,
    MAX(CASE WHEN ps.scale_code = 'Papi_O' THEN ps.score END) AS papi_o,
    MAX(CASE WHEN ps.scale_code = 'Papi_R' THEN ps.score END) AS papi_r,
    MAX(CASE WHEN ps.scale_code = 'Papi_D' THEN ps.score END) AS papi_d,
    MAX(CASE WHEN ps.scale_code = 'Papi_C' THEN ps.score END) AS papi_c,
    MAX(CASE WHEN ps.scale_code = 'Papi_Z' THEN ps.score END) AS papi_z,
    MAX(CASE WHEN ps.scale_code = 'Papi_E' THEN ps.score END) AS papi_e,
    MAX(CASE WHEN ps.scale_code = 'Papi_K' THEN ps.score END) AS papi_k,
    MAX(CASE WHEN ps.scale_code = 'Papi_F' THEN ps.score END) AS papi_f,
    MAX(CASE WHEN ps.scale_code = 'Papi_W' THEN ps.score END) AS papi_w
FROM papi_scores ps
GROUP BY ps.employee_id;

-- 4) Top Strength per karyawan (rank = 1)
CREATE OR REPLACE VIEW vw_strength_top1 AS
SELECT s.employee_id, s.theme AS strength_top1
FROM strengths s
WHERE s.rank = 1;

-- 5) Gabungan utama EDA (pakai rating terbaru per karyawan)
-- NOTE:
-- - Kompetensi: pakai tahun yang sama dengan rating terbaru (join on employee_id & year)
-- - Psikometri & PAPI: 1 baris per employee (non-yearly)
-- - Employees: konteks organisasi
CREATE OR REPLACE VIEW vw_eda_employee_profile AS
WITH latest_perf AS (
    SELECT * FROM vw_latest_performance
)
SELECT
    e.employee_id,
    e.fullname,
    lp.year AS perf_year,
    lp.rating,
    CASE WHEN lp.rating = 5 THEN 'High' ELSE 'NonHigh' END AS performance_group,
    e.grade_id,
    e.education_id,
    e.major_id,
    e.years_of_service_months,
    comp.comp_gdr, comp.comp_cex, comp.comp_ids, comp.comp_qdd, comp.comp_sto,
    comp.comp_sea, comp.comp_vcu, comp.comp_lie, comp.comp_ftc, comp.comp_csi,
    comp.comp_avg_all,
    pp.iq, pp.gtq, pp.tiki, pp.pauli, pp.faxtor, pp.disc, pp.disc_word, pp.mbti,
    papi.papi_n, papi.papi_g, papi.papi_a, papi.papi_l, papi.papi_p, papi.papi_i,
    papi.papi_t, papi.papi_v, papi.papi_x, papi.papi_s, papi.papi_b, papi.papi_o,
    papi.papi_r, papi.papi_d, papi.papi_c, papi.papi_z, papi.papi_e, papi.papi_k,
    papi.papi_f, papi.papi_w,
    st.strength_top1
FROM employees e
LEFT JOIN latest_perf lp
    ON lp.employee_id = e.employee_id
LEFT JOIN vw_competencies_pivot comp
    ON comp.employee_id = e.employee_id
   AND comp.year       = lp.year
LEFT JOIN profiles_psych pp
    ON pp.employee_id  = e.employee_id
LEFT JOIN vw_papi_pivot papi
    ON papi.employee_id = e.employee_id
LEFT JOIN vw_strength_top1 st
    ON st.employee_id   = e.employee_id;


-- 2. Tahap Ke 2
-- 1) Baseline
DROP VIEW IF EXISTS vw_tv_baseline CASCADE;

CREATE OR REPLACE VIEW vw_tv_baseline AS
SELECT
    tv_name,
    tgv_name,
    ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY tv_value::numeric))::numeric, 2) AS baseline_score
FROM (
    -- Cognitive
    SELECT employee_id, 'iq' AS tv_name, 'Cognitive' AS tgv_name, iq AS tv_value FROM vw_eda_employee_profile
    UNION ALL
    SELECT employee_id, 'gtq', 'Cognitive', gtq FROM vw_eda_employee_profile

    -- Personality
    UNION ALL SELECT employee_id, 'pauli', 'Personality', pauli FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'faxtor', 'Personality', faxtor FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'tiki', 'Personality', tiki FROM vw_eda_employee_profile

    -- Competency
    UNION ALL SELECT employee_id, 'comp_cex', 'Competency', comp_cex FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_gdr', 'Competency', comp_gdr FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_ids', 'Competency', comp_ids FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_qdd', 'Competency', comp_qdd FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_sto', 'Competency', comp_sto FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_sea', 'Competency', comp_sea FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_vcu', 'Competency', comp_vcu FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_lie', 'Competency', comp_lie FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_ftc', 'Competency', comp_ftc FROM vw_eda_employee_profile
    UNION ALL SELECT employee_id, 'comp_csi', 'Competency', comp_csi FROM vw_eda_employee_profile
) AS tvs
JOIN performance_yearly p ON tvs.employee_id = p.employee_id
WHERE p.rating >= 4
GROUP BY tv_name, tgv_name;

SELECT * FROM vw_tv_baseline ORDER BY tgv_name, tv_name LIMIT 10;

-- 2) Kesesuaian kandidat dengan baseline TV
DROP VIEW IF EXISTS vw_tv_match_rate CASCADE;

CREATE OR REPLACE VIEW vw_tv_match_rate AS
SELECT
    e.employee_id,
    b.tv_name,
    b.tgv_name,
    b.baseline_score,
    CASE b.tv_name
        WHEN 'iq' THEN e.iq
        WHEN 'gtq' THEN e.gtq
        WHEN 'pauli' THEN e.pauli
        WHEN 'faxtor' THEN e.faxtor
        WHEN 'tiki' THEN e.tiki
        WHEN 'comp_cex' THEN e.comp_cex
        WHEN 'comp_gdr' THEN e.comp_gdr
        WHEN 'comp_ids' THEN e.comp_ids
        WHEN 'comp_qdd' THEN e.comp_qdd
        WHEN 'comp_sto' THEN e.comp_sto
        WHEN 'comp_sea' THEN e.comp_sea
        WHEN 'comp_vcu' THEN e.comp_vcu
        WHEN 'comp_lie' THEN e.comp_lie
        WHEN 'comp_ftc' THEN e.comp_ftc
        WHEN 'comp_csi' THEN e.comp_csi
    END AS user_score,
    ROUND(
        CASE
            WHEN b.baseline_score IS NULL OR b.baseline_score = 0 THEN NULL
            ELSE ((CASE b.tv_name
                    WHEN 'iq' THEN e.iq
                    WHEN 'gtq' THEN e.gtq
                    WHEN 'pauli' THEN e.pauli
                    WHEN 'faxtor' THEN e.faxtor
                    WHEN 'tiki' THEN e.tiki
                    WHEN 'comp_cex' THEN e.comp_cex
                    WHEN 'comp_gdr' THEN e.comp_gdr
                    WHEN 'comp_ids' THEN e.comp_ids
                    WHEN 'comp_qdd' THEN e.comp_qdd
                    WHEN 'comp_sto' THEN e.comp_sto
                    WHEN 'comp_sea' THEN e.comp_sea
                    WHEN 'comp_vcu' THEN e.comp_vcu
                    WHEN 'comp_lie' THEN e.comp_lie
                    WHEN 'comp_ftc' THEN e.comp_ftc
                    WHEN 'comp_csi' THEN e.comp_csi
                 END)::numeric / b.baseline_score::numeric) * 100
        END
    , 2) AS tv_match_rate
FROM vw_eda_employee_profile e
CROSS JOIN vw_tv_baseline b;

-- 3) Rata-rata kesesuaian perdomain TGV
DROP VIEW IF EXISTS vw_tgv_match_rate CASCADE;

CREATE OR REPLACE VIEW vw_tgv_match_rate AS
SELECT
    employee_id,
    tgv_name,
    ROUND(AVG(tv_match_rate)::numeric, 2) AS tgv_match_rate
FROM vw_tv_match_rate
GROUP BY employee_id, tgv_name;

-- 4) Score akhir keseluruhan
DROP VIEW IF EXISTS vw_final_match_rate CASCADE;

CREATE OR REPLACE VIEW vw_final_match_rate AS
SELECT
    employee_id,
    ROUND(AVG(tgv_match_rate)::numeric, 2) AS final_match_rate
FROM vw_tgv_match_rate
GROUP BY employee_id;

--5) Gabungan semua hasil per-karyawan
DROP VIEW IF EXISTS vw_talent_scorecard CASCADE;

CREATE OR REPLACE VIEW vw_talent_scorecard AS
SELECT
    emp.employee_id,
    emp.fullname,
    emp.company_id,
    emp.area_id,
    emp.division_id,
    emp.department_id,
    emp.position_id,
    emp.grade_id,
    emp.education_id,
    emp.years_of_service_months,
    tgv.tgv_name,
    tgv.tgv_match_rate,
    fin.final_match_rate,
    CASE 
        WHEN fin.final_match_rate >= 100 THEN 'Benchmark Match'
        WHEN fin.final_match_rate >= 90 THEN 'Strong Match'
        WHEN fin.final_match_rate >= 80 THEN 'Potential Match'
        ELSE 'Below Match'
    END AS match_category
FROM employees emp
LEFT JOIN vw_tgv_match_rate tgv ON emp.employee_id = tgv.employee_id
LEFT JOIN vw_final_match_rate fin ON emp.employee_id = fin.employee_id;


-- 6) last score for query
DROP VIEW IF EXISTS vw_tv_match_enriched CASCADE;

CREATE OR REPLACE VIEW vw_tv_match_enriched AS
SELECT
    emp.employee_id,
    emp.fullname,
    emp.directorate_id AS directorate,
    emp.position_id AS role,
    emp.grade_id AS grade,
    base.tgv_name,
    base.tv_name,
    base.baseline_score,
    CASE base.tv_name
        WHEN 'iq' THEN e.iq
        WHEN 'gtq' THEN e.gtq
        WHEN 'pauli' THEN e.pauli
        WHEN 'faxtor' THEN e.faxtor
        WHEN 'tiki' THEN e.tiki
        WHEN 'comp_cex' THEN e.comp_cex
        WHEN 'comp_gdr' THEN e.comp_gdr
        WHEN 'comp_ids' THEN e.comp_ids
        WHEN 'comp_qdd' THEN e.comp_qdd
        WHEN 'comp_sto' THEN e.comp_sto
        WHEN 'comp_sea' THEN e.comp_sea
        WHEN 'comp_vcu' THEN e.comp_vcu
        WHEN 'comp_lie' THEN e.comp_lie
        WHEN 'comp_ftc' THEN e.comp_ftc
        WHEN 'comp_csi' THEN e.comp_csi
    END AS user_score,
    v.tv_match_rate,
    tgv.tgv_match_rate,
    fin.final_match_rate,
    CASE base.tgv_name
        WHEN 'Cognitive' THEN 'Ability to think, reason, and learn quickly'
        WHEN 'Competency' THEN 'Skills and behavioral capabilities'
        WHEN 'Personality' THEN 'Work preferences and motivation style'
        WHEN 'Behavioral' THEN 'Natural strengths and tendencies'
        WHEN 'Experience' THEN 'Seniority and contextual background'
        ELSE 'Talent Variable representing success pattern'
    END AS meaning
FROM employees emp
JOIN vw_eda_employee_profile e ON emp.employee_id = e.employee_id
JOIN vw_tv_baseline base ON TRUE
JOIN vw_tv_match_rate v 
    ON e.employee_id = v.employee_id 
   AND base.tv_name = v.tv_name
LEFT JOIN vw_tgv_match_rate tgv 
    ON e.employee_id = tgv.employee_id 
   AND base.tgv_name = tgv.tgv_name
LEFT JOIN vw_final_match_rate fin 
    ON e.employee_id = fin.employee_id;
