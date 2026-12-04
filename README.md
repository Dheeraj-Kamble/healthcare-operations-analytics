# Healthcare Operations Analytics

A small operations review built around 5,000 synthetic hospital admissions. It looks at demand, waiting time, length of stay, modeled costs, department pressure and 30-day readmission flags. The data covers January 2024 through December 2025 and can be regenerated with Python.

## Project files

- `hospital_admissions.csv` — 5,000 encounter rows for SQL or Power BI.
- `build_project.py` — reproducible data generator and PNG chart builder (seed 41).
- `analysis.sql` — SQL Server queries for monthly trends, department scorecards, wait bands, weekday demand and pressure.
- `power_bi_measures.dax` — starter measures for a Power BI report.
- `visuals/` — three 16:9 dashboard pages, rendered as PNG previews.

## Run it

Requires Python 3.10+ with pandas, numpy and matplotlib:

```bash
python -m pip install pandas numpy matplotlib
python build_project.py
```

To use SQL Server, import `hospital_admissions.csv` into a table named `dbo.HospitalAdmissions`. Set `admission_date` and `discharge_date` to `date`, the costs to `decimal(12,2)`, and the remaining fields to suitable integer or text types. Then run `analysis.sql`.

For Power BI, import the CSV, set the date and numeric data types, and paste measures from `power_bi_measures.dax`. Suggested pages are Operations Overview, Department Detail and Patient Flow. Use admission date, department, admission type and discharge disposition as slicers.

## Reading the results

Start with the overview page to see how admission volume moves with average waiting time. Then compare departments by volume, wait, length of stay and estimated cost. The patient flow page breaks waits into a distribution, compares admission types and shows readmission flags by department. These are descriptive patterns in generated data; they are not evidence of causes or service quality.

## Data notes

This is generated data, not patient data. Patient and admission IDs are fabricated. No real facility, person or billing record is represented. Cost values are modeled estimates in USD for portfolio demonstration, not actual charges or reimbursements. Length of stay is generated as whole days. Readmission is an encounter-level flag and does not link a later admission to the same patient. The generated sample is useful for demonstrating a workflow, not for clinical, staffing or financial decisions.

## Operational questions to explore

1. Which departments combine high admission volume with longer waits?
2. Do urgent and elective arrivals have different wait patterns?
3. When do volume and occupancy rise together?
4. Which department and admission type combinations may merit a closer look at stays over seven days?

A useful next step with real data would be to agree on definitions for admission, wait start/end, readmission window, cost basis and occupancy before comparing performance.
