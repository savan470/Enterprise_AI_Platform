# Exploratory analysis · Public snapshots

Seed 42. Counts exclude the isolated demo customer and ticket. The source populations are independent. See [snapshot metadata](sources.json).

| Source | Input rows | Retained | Use |
|---|---:|---:|---|
| telco.csv | 7,043 | 7,043 | Historical customers |
| retail.xlsx | 541,909 | 397,880 | Positive identified gross invoice lines |
| hr.csv | 1,470 | 1,470 | Synthetic staffing sample |
| bitext.csv | 26,872 | 24,274 | Synthetic support requests |

## Reconciliation

Inner join retained 397,880 of 397,880 lines. Gross sales before and after were GBP 8,911,407.90 and GBP 8,911,407.90. The left join retained 4,372 retail customers, including 34 with zero qualifying activity. Their totals sum to GBP 8,911,407.90.

Outer join of the demo assignment with HR found 1 matched, 0 orphan tickets and 1,469 unassigned staff. Mock task status was fresh. It has no analytical use.

## Cleaning

Rule counts overlap. Quarantine uses source ordinals. Repeated invoice lines are flagged and retained. Cancelled, incomplete and nonpositive lines are excluded from gross. Invoice dates stay local. Prices use the database penny scale. Missing Telco predictors remain missing for fold-local processing.

| Rule | Rows |
|---|---:|
| telco.invalid tenure | 0 |
| telco.invalid monthly | 0 |
| telco.invalid total | 0 |
| telco.missing key or label | 0 |
| telco.exact duplicate | 0 |
| telco.conflicting key | 0 |
| hr.missing key or label | 0 |
| hr.exact duplicate | 0 |
| hr.conflicting key | 0 |
| bitext.missing key or label | 0 |
| bitext.exact duplicate | 2,598 |
| bitext.conflicting key | 0 |
| retail.missing customer | 135,080 |
| retail.invalid date or fields | 0 |
| retail.cancelled | 9,288 |
| retail.invalid or nonpositive quantity | 10,624 |
| retail.invalid or nonpositive price | 2,517 |
| retail.positive price below penny precision | 4 |
| retail.excluded total | 144,029 |
| retail.identical line retained | 10,005 |

## Distributions

Telco summaries use 5,634 development customers. The stratified holdout is excluded. Retail trend and distribution statistics stop before November 2011. Reconciliation uses the entire import.

| Variable | Sum | Median | Missing |
|---|---:|---:|---:|
| Tenure (months) | 183,021.00 | 29.00 | 0.00% |
| Monthly charge | 365,815.40 | 70.50 | 0.00% |
| Total charge | 12,954,451.60 | 1,398.12 | 0.14% |
| Units | 4,211,344.00 | 6.00 | 0.00% |
| Line gross (GBP) | 7,231,397.73 | 12.60 | 0.00% |
| Contract | — | — | 0.00% |
| Internet | — | — | 0.00% |

The highest observed development churn rate was 42.7% for Month-to-month contracts. This association cannot establish future risk or causation. The largest support category was ACCOUNT (5,358 requests). Synthetic requests and staffing counts do not measure live workload. Gross excludes returns and cannot be interpreted as net revenue.

![monthly](charts/monthly.png)

![contract](charts/contract.png)

![tenure](charts/tenure.png)

![charges](charts/charges.png)

![categories](charts/categories.png)
