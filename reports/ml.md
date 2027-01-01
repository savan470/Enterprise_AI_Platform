# Customer models · ml-20270101T065326239936Z

## Population and features

The [Phase 1 inputs](sources.json) provide 7,043 Telco customers and
397,880 qualifying retail lines. The frozen retail split contains 316,045 history,
64,531 November and 17,304 excluded December lines. The isolated demo account
is available for inference only. Customer IDs and invoice IDs identify rows and
groups. They are excluded from the feature matrix.

Each search fits its entire pipeline inside the fold. Numeric medians and
standardization, most-frequent categorical imputation and one-hot encoding
are learned from training rows. Unknown categories encode to zeros. The churn
pipeline adds log1p tenure and tenure times monthly charge to tenure, monthly
and total charge, contract and internet service. No churn reason or target
proxy is supplied. The [metrics file](ml_metrics.json) includes the grids,
per-fold scores, dependency versions and input fingerprints.

## Churn

Three shuffled stratified folds on 5,634 development customers selected **Decision tree** by mean F1 (0.5618) at 0.50. The untouched 1,409 customers included 1,035 stay and 374 leave labels. Grid times include refitting and exclude evaluation. The forest uses 100 trees and XGBoost uses 80. Logistic C was 0.1 or 1. Depth candidates were 4/8 for the tree, 6/12 for the forest and 3/5 for XGBoost.

| Model | Best setting | Fold F1 | Mean F1 | Accuracy | Precision | Recall | Test F1 | AUC | TN / FP / FN / TP | Seconds |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| Logistic regression | C=1 | 0.5530 / 0.5566 / 0.5409 | 0.5502 | 0.7906 | 0.6458 | 0.4679 | 0.5426 | 0.8390 | 939 / 96 / 199 / 175 | 0.238 |
| Decision tree | max_depth=8 | 0.5556 / 0.5670 / 0.5629 | 0.5618 | 0.7807 | 0.5895 | 0.5722 | 0.5807 | 0.8035 | 886 / 149 / 160 / 214 | 0.200 |
| Random forest | max_depth=6 | 0.5219 / 0.5682 / 0.5678 | 0.5526 | 0.7921 | 0.6431 | 0.4866 | 0.5540 | 0.8392 | 934 / 101 / 192 / 182 | 2.069 |
| XGBoost | max_depth=3 | 0.5520 / 0.5698 / 0.5614 | 0.5611 | 0.7871 | 0.6267 | 0.4893 | 0.5495 | 0.8301 | 926 / 109 / 191 / 183 | 0.347 |

The validation F1 lead over XGBoost was 0.00077. The difference is small relative to the fold variation. AUC measures ranking across thresholds. The selection criterion here was F1 at the fixed operating point.

The selected classifier missed 160 churners and flagged 149 customers who stayed. This is a historical association. A risk flag warrants review. Feature weights use different scales and cannot establish causal effects or the benefit of an intervention.

![roc](ml_charts/roc.png)

![confusion](ml_charts/confusion.png)

![importance](ml_charts/importance.png)

## Revenue

A snapshot includes every customer seen strictly before its cutoff. The target is the calendar month starting at the cutoff, including zero purchases. Features use 90-day gross and invoice count, days since the last prior purchase, latest prior country, calendar month, log1p spend and spend times frequency. Negative forecasts are floored at zero consistently. The baseline repeats the previous calendar month. Linear regression tried both intercept settings. Ridge and Lasso each tried alpha 0.1, 1 and 10.

Snapshot sizes from May through November were 2,434, 2,718, 2,960, 3,148, 3,317, 3,616, 3,974. Validation advances from May–June → July to May–July → August and May–August → September. Lowest mean fold MAE selected **Ridge** (£198.57). Refit on 18,193 May–October customer-months and evaluated on 3,974 November customers. Only this November cutoff is served.

| Model | Best setting | Fold MAE (£) | Mean MAE (£) | Test MAE (£) | RMSE (£) | R² | Seconds |
|---|---|---|---:|---:|---:|---:|---:|
| Linear regression | fit_intercept=False | 189.71 / 188.18 / 222.74 | 200.21 | 256.80 | 781.09 | 0.5126 | 0.186 |
| Ridge | alpha=10 | 187.47 / 186.50 / 221.73 | 198.57 | 256.49 | 786.15 | 0.5063 | 0.233 |
| Lasso | alpha=1 | 187.56 / 187.64 / 221.65 | 198.95 | 255.55 | 792.80 | 0.4979 | 0.234 |
| Previous month | — | — | — | 305.17 | 1125.39 | -0.0118 | — |

The selected model reduced November MAE by 16.0% against the baseline. Large individual misses remain. This is gross sales after cleaning, with one holdout month and no basis for assuming performance in other seasons.

Lasso had the lowest November MAE. The choice of Ridge was fixed before inspecting November outcomes.

![revenue](ml_charts/revenue.png)

## Segmentation

At 1 November, 3,974 customers had prior purchases. K-Means used log1p then standardized recency in days, distinct invoice frequency and monetary value in GBP. Ten starts per k, seed 42, same 2,000 customers for each silhouette. Measure the vertical gap below the line between normalized inertia endpoints. Among candidates within 0.05 of the largest gap, maximize silhouette. This chose **k = 4** with silhouette **0.3583**.

| k | Inertia | Gap | Silhouette |
|---:|---:|---:|---:|
| 2 | 6324.73 | 0.0000 | 0.4178 |
| 3 | 4694.90 | 0.2312 | 0.3372 |
| 4 | 3647.03 | 0.3204 | 0.3583 |
| 5 | 3104.42 | 0.2862 | 0.3228 |
| 6 | 2699.44 | 0.2184 | 0.3255 |
| 7 | 2454.11 | 0.1116 | 0.3078 |
| 8 | 2228.46 | 0.0000 | 0.3095 |

Silhouette alone peaks at k = 2 (0.4178). The elbow rule favors finer separation where further clusters begin to yield smaller reductions in within-group dispersion. The scatter plot omits frequency, so some overlap is expected.

Inverse-transformed centroids reflect log-space centers. Arithmetic means are reported separately in the metrics file. Cluster IDs apply only to this version.

| Cluster | Customers | Days | Invoices | GBP | Profile |
|---:|---:|---:|---:|---:|---|
| 0 | 875 | 14.6 | 1.63 | 429.82 | Recent repeat buyers, typical spend |
| 1 | 527 | 10.6 | 11.01 | 4482.44 | Recent frequent buyers, high spend |
| 2 | 1451 | 166.1 | 1.26 | 256.52 | Dormant occasional buyers, typical spend |
| 3 | 1121 | 54.0 | 3.71 | 1350.62 | Cooling repeat buyers, typical spend |

Frequent high spenders are candidates for service reviews. For dormant buyers, check whether occasional purchasing is normal before considering outreach. These are descriptive groups. No response or retention impact has been tested.

![elbow](ml_charts/elbow.png)

![segments](ml_charts/segments.png)
