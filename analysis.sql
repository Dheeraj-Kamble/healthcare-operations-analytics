-- Healthcare Operations Analytics | SQL Server
-- Load hospital_admissions.csv into dbo.HospitalAdmissions before running these queries.

-- 1. Monthly admissions, flow and estimated cost. Useful for the overview page.
SELECT
    DATEFROMPARTS(YEAR(admission_date), MONTH(admission_date), 1) AS admission_month,
    COUNT(*) AS admissions,
    CAST(AVG(CAST(wait_minutes AS decimal(10,2))) AS decimal(10,1)) AS avg_wait_minutes,
    CAST(AVG(CAST(length_of_stay_days AS decimal(10,2))) AS decimal(10,2)) AS avg_length_of_stay_days,
    CAST(SUM(estimated_cost_usd) AS decimal(18,2)) AS estimated_cost_usd
FROM dbo.HospitalAdmissions
GROUP BY DATEFROMPARTS(YEAR(admission_date), MONTH(admission_date), 1)
ORDER BY admission_month;

-- 2. Department scorecard. Review volume beside wait, stay, cost and readmissions.
SELECT
    department,
    COUNT(*) AS admissions,
    CAST(AVG(CAST(wait_minutes AS decimal(10,2))) AS decimal(10,1)) AS avg_wait_minutes,
    CAST(AVG(CAST(length_of_stay_days AS decimal(10,2))) AS decimal(10,2)) AS avg_los_days,
    CAST(AVG(estimated_cost_usd) AS decimal(12,2)) AS avg_estimated_cost_usd,
    CAST(100.0 * AVG(CAST(readmitted_30d AS decimal(5,2))) AS decimal(5,2)) AS readmission_rate_pct,
    CAST(100.0 * AVG(CAST(CASE WHEN wait_minutes <= 60 THEN 1 ELSE 0 END AS decimal(5,2))) AS decimal(5,2)) AS seen_within_60m_pct
FROM dbo.HospitalAdmissions
GROUP BY department
ORDER BY admissions DESC;

-- 3. Waiting-time bands by department for a stacked bar visual.
SELECT
    department,
    CASE
        WHEN wait_minutes <= 30 THEN '01 | 0-30 min'
        WHEN wait_minutes <= 60 THEN '02 | 31-60 min'
        WHEN wait_minutes <= 120 THEN '03 | 61-120 min'
        WHEN wait_minutes <= 240 THEN '04 | 121-240 min'
        ELSE '05 | Over 240 min'
    END AS wait_band,
    COUNT(*) AS admissions
FROM dbo.HospitalAdmissions
GROUP BY department,
    CASE
        WHEN wait_minutes <= 30 THEN '01 | 0-30 min'
        WHEN wait_minutes <= 60 THEN '02 | 31-60 min'
        WHEN wait_minutes <= 120 THEN '03 | 61-120 min'
        WHEN wait_minutes <= 240 THEN '04 | 121-240 min'
        ELSE '05 | Over 240 min'
    END
ORDER BY department, wait_band;

-- 4. Day-of-week pattern. Separate weekday and weekend demand.
SELECT
    DATENAME(WEEKDAY, admission_date) AS day_name,
    CASE WHEN DATEPART(WEEKDAY, admission_date) IN (1, 7) THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS admissions,
    CAST(AVG(CAST(wait_minutes AS decimal(10,2))) AS decimal(10,1)) AS avg_wait_minutes
FROM dbo.HospitalAdmissions
GROUP BY DATENAME(WEEKDAY, admission_date), DATEPART(WEEKDAY, admission_date),
    CASE WHEN DATEPART(WEEKDAY, admission_date) IN (1, 7) THEN 'Weekend' ELSE 'Weekday' END
ORDER BY MIN(DATEPART(WEEKDAY, admission_date));

-- 5. High pressure periods: departments with long waits and high modeled occupancy.
SELECT
    department,
    COUNT(*) AS admissions,
    CAST(AVG(CAST(wait_minutes AS decimal(10,2))) AS decimal(10,1)) AS avg_wait_minutes,
    CAST(AVG(occupancy_pct) AS decimal(5,1)) AS avg_occupancy_pct,
    CAST(100.0 * AVG(CAST(CASE WHEN wait_minutes > 120 THEN 1 ELSE 0 END AS decimal(5,2))) AS decimal(5,2)) AS waits_over_2h_pct
FROM dbo.HospitalAdmissions
GROUP BY department
ORDER BY avg_wait_minutes DESC;
