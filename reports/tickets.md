# Support ticket intelligence · tickets-215da96b6aae

## Population and leakage controls

The [Bitext source](sources.json) is a published synthetic support dataset. Phase 1 supplied 24,274 unique cleaned instructions. The isolated demo is excluded. The input is the redacted instruction alone. Category and intent are separate targets. Response, flags, identifiers, other labels and group assignments never enter the feature vectors.

Unicode normalization, case folding, masking of labelled names, placeholders, dates, money and numeric identifiers, and tokenization left 23,610 distinct texts. Exact matches and one-word edits on longer templates (at least six words on the longer side) form 15,231 connected components. Dropping conflicting components removed 2,246 rows. We kept the lowest hashed ID in each eligible component (15,084 groups) before sampling 1,200 stratified by category. This deliberately changes the original mix. Short paraphrases, unlabelled names and more distant similarities may survive.

Seed 42, first of five stratified group folds held out. Three grouped folds on 960 development examples share exactly the same IDs across classifiers. The remaining 240 examples are for final scoring. Split SHA-256 `215da96b6aaeb5ce138532d50d0439640c28a098dca8cd3c747eabd8afa0e7e1`. See [metrics](ticket_metrics.json) for dependencies, source fingerprint and training configuration.

![Category distribution](ticket_charts/support.png)

| Label | Clean | Development | Holdout |
|---|---:|---:|---:|
| ACCOUNT | 5358 | 227 | 57 |
| CANCEL | 941 | 29 | 8 |
| CONTACT | 1966 | 71 | 18 |
| DELIVERY | 1645 | 65 | 16 |
| FEEDBACK | 1990 | 93 | 23 |
| INVOICE | 1801 | 48 | 12 |
| ORDER | 3067 | 116 | 30 |
| PAYMENT | 1986 | 85 | 22 |
| REFUND | 2577 | 114 | 27 |
| SHIPPING | 1951 | 75 | 18 |
| SUBSCRIPTION | 992 | 37 | 9 |

### Intent support

| Label | Clean | Development | Holdout |
|---|---:|---:|---:|
| cancel_order | 436 | 11 | 4 |
| change_order | 856 | 44 | 11 |
| change_shipping_address | 961 | 33 | 8 |
| check_cancellation_fee | 941 | 29 | 8 |
| check_invoice | 913 | 28 | 6 |
| check_payment_methods | 993 | 40 | 10 |
| check_refund_policy | 974 | 40 | 10 |
| complaint | 997 | 40 | 10 |
| contact_customer_service | 987 | 30 | 8 |
| contact_human_agent | 979 | 41 | 10 |
| create_account | 875 | 28 | 6 |
| delete_account | 901 | 23 | 7 |
| delivery_options | 655 | 27 | 6 |
| delivery_period | 990 | 38 | 10 |
| edit_account | 766 | 53 | 12 |
| get_invoice | 888 | 20 | 6 |
| get_refund | 911 | 49 | 12 |
| newsletter_subscription | 992 | 37 | 9 |
| payment_issue | 993 | 45 | 12 |
| place_order | 992 | 47 | 11 |
| recover_password | 988 | 52 | 13 |
| registration_problems | 992 | 56 | 15 |
| review | 993 | 53 | 13 |
| set_up_shipping_address | 990 | 42 | 10 |
| switch_account | 836 | 15 | 4 |
| track_order | 783 | 14 | 4 |
| track_refund | 692 | 25 | 5 |

## Development comparison

Both logistic pipelines fit word unigrams and bigrams with sublinear TF and IDF inside each training fold. C candidates were 1, 5, 20 and 100. Category chose 20 and intent chose 20. The custom PyTorch Dataset and DataLoader densify capped 5,000-feature TF-IDF batches of 16. A 128-unit ReLU layer, dropout 0.2 and linear logits train with cross entropy and Adam at 0.001 for three epochs.

DistilBERT uses cached revision `12040accade4e8a0f71eabdb258fecc2e7e948be`. Each fit starts from fresh base weights with a new category head. Hugging Face Trainer uses dynamic padding up to 96 tokens, AdamW at 2e-5, batch eight and one epoch. We compared linear decay to constant rate with inverse-frequency loss weights learned inside each training fold. The other schedule took 540.65 s including any completed refit. Only the better schedule by mean development macro-F1 went to holdout.

| Label | Fold 1 | Fold 2 | Fold 3 | Mean | Population SD |
|---|---:|---:|---:|---:|---:|
| TF-IDF logistic | 0.9851 | 0.9946 | 0.9876 | 0.9891 | 0.0040 |
| PyTorch MLP | 0.5900 | 0.5285 | 0.5282 | 0.5489 | 0.0291 |
| DistilBERT (weighted) | 0.8367 | 0.8869 | 0.8262 | 0.8499 | 0.0265 |
| Intent logistic | 0.8884 | 0.9385 | 0.9009 | 0.9093 | 0.0213 |
| Other DistilBERT schedule | 0.1054 | 0.1550 | 0.1086 | 0.1230 | 0.0227 |

![MLP curves](ticket_charts/mlp.png)

![DistilBERT training and fold results](ticket_charts/transformer.png)

### Embedding pilot

On development fold one we trained 32-dimensional vectors locally for ten passes with a two-token window. Word2Vec skip-gram predicts nearby words using five negative samples. GloVe fits weighted log co-occurrence counts aggregated across the training text. Both average known words, use zero for empty vectors and standardize on training data. Of 2752 validation tokens, 101 were out of vocabulary. TF-IDF ignores unseen grams but preserves sparse term and phrase identity. The three logistic heads used the same category C. This fold participated in tuning and is exploratory.

|Representation|Validation macro-F1|
|---|---:|
|TF-IDF|0.9851|
|Word2Vec mean|0.9213|
|GloVe mean|0.7213|

## Final evaluation

**TF-IDF logistic** won on validation. The intent model is a separate task. Precision and recall are macro averages. Seconds cover search or three folds plus refit for the indicated configuration. Latency is mean milliseconds per warm local prediction on the same first 50 holdout texts, excluding HTTP. MiB counts inference files including the tokenizer or vectorizer and excludes resumable training checkpoints.

| Label | Accuracy | Precision | Recall | MacroF1 | WeightedF1 | Seconds | Milliseconds | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF logistic | 0.9917 | 0.9969 | 0.9893 | 0.9929 | 0.9916 | 2.7503 | 1.0838 | 0.1852 |
| PyTorch MLP | 0.9083 | 0.9570 | 0.8084 | 0.8371 | 0.8951 | 6.4938 | 1.0919 | 1.2929 |
| DistilBERT (weighted) | 0.9333 | 0.9462 | 0.9312 | 0.9321 | 0.9294 | 544.3102 | 37.4563 | 256.3586 |
| Intent logistic | 0.9417 | 0.9457 | 0.9247 | 0.9259 | 0.9402 | 4.0769 | 1.1199 | 0.4198 |

DistilBERT minus category TF-IDF was **-0.0608 macro-F1**. The strict improvement target was **missed**. Short formulaic tickets often contain the exact topic word. A single epoch gives the new neural classification head few updates and minority classes have little support. These are possible explanations. This synthetic sample cannot establish production performance.

## Errors

Rows are true classes. Columns are predictions. The most frequent off-diagonal cells are shown for each classifier.

### TF-IDF logistic

SHIPPING → ACCOUNT (1), DELIVERY → ACCOUNT (1)

![Confusion counts](ticket_charts/matrix_category.png)

### PyTorch MLP

CANCEL → ACCOUNT (5), SUBSCRIPTION → ACCOUNT (4), INVOICE → ORDER (3)

![Confusion counts](ticket_charts/matrix_mlp.png)

### DistilBERT (weighted)

FEEDBACK → ACCOUNT (6), FEEDBACK → SUBSCRIPTION (2), SUBSCRIPTION → ACCOUNT (1)

![Confusion counts](ticket_charts/matrix_balanced.png)

### Intent logistic

get_invoice → check_invoice (3), switch_account → delete_account (2), set_up_shipping_address → change_shipping_address (1)

![Confusion counts](ticket_charts/matrix_intent.png)

## Rules and local inference

There are no supervised priority, sentiment or entity labels. Critical outage or fraud overrides urgency, otherwise priority defaults to standard. Sentiment counts positive and negative terms with short negation scope and neutral ties. Labelled person spans are masked. Valid ISO dates and currency amounts retain values per the API contract. Offsets are half-open Unicode character positions. These patterns can miss indirect requests, ambiguous names, irony and obfuscation. No general rule accuracy is claimed.

Examples below are independently written prompts passed to the selected service. They are illustrative and outside the evaluation split.

- I am not happy. There is a service outage. → CONTACT / contact_customer_service / critical / negative
- Please help me get a refund for my order. → REFUND / get_refund / standard / neutral
- Where is my invoice? → INVOICE / get_invoice / standard / neutral
