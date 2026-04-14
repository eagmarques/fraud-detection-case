# Technical Case — Risk Analyst I | CloudWalk

> Analysis of hypothetical transactional data to identify suspicious behaviors
> and propose an anti-fraud solution in a card-not-present (CNP) environment.

---

## Repository Structure

```
case-cloudwalk-da/
├── data/
│   └── transactional-sample.csv      # Original dataset (3,199 transactions)
├── src/
│   ├── eda_transactional.py           # Exploratory data analysis
│   ├── velocity_analysis.py           # Velocity and suspicious pattern analysis
│   └── fraud_triangle.py              # Fraud triangle investigation
├── outputs/                           # Exported charts and tables
├── README.md
└── report/
    └── case_risk_analyst.pdf          # Final deliverable
```

---

## Dataset Overview

| Attribute | Value |
|---|---|
| Total transactions | 3,199 |
| Period | Nov 1 – Dec 1, 2019 |
| Environment | CNP (card-not-present) |
| Transactions with chargeback (`has_cbk=TRUE`) | 391 (12.22%) |
| Unique users | 2,704 |
| Unique merchants | 1,756 |
| Unique devices | 1,996 |
| Unique cards | 2,925 |
| Transactions without `device_id` | 830 (25.95%) |
| Overall average ticket | R$ 767.81 |
| Average ticket — fraudulent transactions | R$ 1,453.57 |
| Average ticket — legitimate transactions | R$ 672.32 |

> **Note:** A chargeback rate of 12.22% is anomalously high.
> Industry benchmark for acquirers sits below 1%.
> This indicates the dataset represents a high-risk segment
> or a synthetic scenario designed for analytical purposes.

---

## Part 1 — Transactional Data Analysis

### Key Findings

#### 1. Fraud ticket average is 2.2× higher than legitimate transactions

Chargeback transactions show a mean of **R$ 1,453.57** (std: R$ 1,169.49),
versus **R$ 672.32** for legitimate ones (std: R$ 797.46). The high standard
deviation in fraudulent transactions suggests two distinct profiles: low-value
transactions for card validation (*card testing*), followed by high-value
transactions once the card is confirmed as active. This pattern is consistent
with compromised card fraud in CNP environments.

---

#### 2. Multi-card users: the strongest signal in the dataset

| Profile | Users | CBK Rate |
|---|---|---|
| Single card | 2,590 | 5.8% |
| Multiple cards | 114 | **53.3%** |

The **9.2× difference** in chargeback rate between the two groups is the most
significant indicator found in the EDA. Distribution of cards per user among
the 114 multi-card users:

| Cards | Users |
|---|---|
| 2 | 77 |
| 3 | 15 |
| 4 | 8 |
| 5 | 5 |
| 6 | 3 |
| 7 | 1 |
| 10 | 2 |
| 15 | 1 |
| 22 | 1 |
| 31 | 1 |

A user with **31 distinct cards** over a 31-day period represents an extreme
case — consistent with bulk use of stolen cards or a compromised account
operating as a financial mule.

---

#### 3. Merchants with extreme fraud concentration

| merchant_id | Total txn | CBK count | CBK rate |
|---|---|---|---|
| 1308 | 15 | 15 | **100.0%** |
| 44927 | 11 | 11 | **100.0%** |
| 73271 | 10 | 10 | **100.0%** |
| 4705 | 22 | 19 | 86.4% |
| 77130 | 15 | 13 | 86.7% |
| 91972 | 14 | 11 | 78.6% |

Merchants with a 100% chargeback rate point to two possible scenarios:
**(a)** a ghost merchant created to monetize stolen cards (*merchant fraud*),
or **(b)** a legitimate merchant whose credentials were compromised and are
being used exclusively by fraudulent actors.

---

#### 4. Devices with 100% CBK rate

| device_id | Total txn | CBK count | CBK rate |
|---|---|---|---|
| 357277 | 6 | 6 | 100.0% |
| 960729 | 6 | 6 | 100.0% |
| 597308 | 5 | 5 | 100.0% |
| 174844 | 5 | 5 | 100.0% |
| 547440 | 13 | 12 | 92.3% |
| 438940 | 14 | 13 | 92.9% |

Devices that never generated a single legitimate transaction in the period
represent **hardware dedicated to fraud** — likely emulators, spoofed device
identities, or physical devices acquired exclusively for fraudulent operations.

---

#### 5. Missing device_id — a counter-intuitive result

| Group | Transactions | CBK rate |
|---|---|---|
| With `device_id` | 2,369 | **13.7%** |
| Without `device_id` | 830 | 8.1% |

Contrary to initial intuition, missing `device_id` correlates with a *lower*
chargeback rate. The explanation: devices registered in the dataset include
highly compromised ones (CBK rate 85–100%), which inflate the average for the
"with device" group. The absence of a device fingerprint likely reflects
browsers without adequate metadata collection — not malicious automation.

---

#### 6. Velocity — high-frequency transactions within a 1-hour window

| Metric | Value |
|---|---|
| Windows with 3+ transactions in 1h | 49 |
| Unique users in those windows | 29 |
| % of windows with 100% CBK | **71.4%** |

Over 7 in 10 high-frequency windows resulted in chargebacks across all
transactions — confirming that elevated velocity over short timeframes is a
strong fraud predictor in this dataset.

**Emblematic case — user_id 75710:**
7 transactions in under 9 minutes, same merchant, same card, all `has_cbk=TRUE`,
totaling R$ 2,829.78. This is not card testing — the card was already validated.
The pattern is consistent with **rapid-fire usage before the cardholder notices
and triggers a block**: the fraudster operated with awareness of a shrinking window.

**Card testing case — user_id 67519:**
4 distinct cards within 1 hour at the same merchant, partial CBK. Classic pattern
of sweeping a stolen card batch to identify which ones pass authorization before
escalating transaction amounts.

**Relevant false positive — user_id 49106:**
4 transactions, R$ 16,020, zero CBK. Any velocity rule must account for
high-value legitimate users with an established spending history.

---

#### 7. Cards shared across distinct user IDs

31 cards were used by more than one distinct `user_id` in the dataset.
In legitimate operations, this is structurally impossible — a card credential
belongs to a single cardholder. The 8 cards with 100% CBK and multiple users
point to two scenarios: stolen cards being operated by different mule accounts,
or a single fraudulent actor creating multiple `user_id`s on the platform to
distribute risk signals.

---

#### 8. Fraud triangle — user 91637 × merchant 4705 × device 563499

The cross-referencing of previous findings revealed a structured, data-confirmed
operation:

| Attribute | Value |
|---|---|
| Operation period | Nov 21 – Nov 29, 2019 (8 days) |
| Distinct cards used | 22 |
| Merchant | Single (4705) |
| Device | Single (563499) |
| Total volume | R$ 17,335.51 |
| CBK rate | 86.4% |

The actor operated in **recurring overnight bursts**: sessions of 2–4 hours
between 11 PM and 3 AM, burning through 2–6 cards per night at the same
merchant and device. This is **systematic monetization of a stolen card batch**
— not an isolated incident. The consistent use of a single device across 8 days
indicates no advanced evasion techniques (no device rotation), suggesting a
mid-sophistication threat actor.

Card `496045******1160`, part of user 91637's batch, was found across 3 other
distinct `user_id`s (34289, 75487, 38392), all without CBK and with high ticket
values (R$ 1,082–R$ 2,174). This suggests credential sharing within a fraud
network, or a legitimate cardholder whose card was leveraged across multiple
accounts before being blocked.

**On device sharing:** no device appeared linked to more than one `user_id` in
the dataset — which may indicate dynamic device identity generation (*device
spoofing*) or a metadata collection gap in the data pipeline.

---

#### 9. Entity graph analysis — distributed fraud ecosystem

To validate and visualize the network structure implied by the previous findings,
all high-risk entities (users with CBK rate ≥ 50% and ≥ 5 transactions) were
modeled as a graph where nodes represent users, cards, merchants, and devices,
and edges represent transactions — colored red for confirmed chargebacks and grey
for legitimate transactions.

**Full network metrics:**

| Metric | Value |
|---|---|
| Total nodes | 220 |
| Total edges | 208 |
| Connected components | **17** |
| Network density | 0.0086 |

**Top 10 nodes by degree (systemic risk ranking):**

| Node | Degree | Type |
|---|---|---|
| user_11750 | 37 | User |
| user_91637 | 24 | User |
| user_79054 | 20 | User |
| user_96025 | 14 | User |
| user_78262 | 14 | User |
| user_99396 | 9 | User |
| user_17929 | 9 | User |
| user_7695 | 9 | User |
| user_67519 | 8 | User |
| user_27657 | 8 | User |

The **17 connected components** are a critical structural finding: the fraud
observed in this dataset is not the work of a single centralized actor, but
rather a **distributed ecosystem of independent fraud clusters** operating
simultaneously. Each component represents a separate operation — distinct
actors, cards, and merchants — with no direct connection to the others.

This has two important implications for fraud prevention: **(a)** blocking one
cluster does not disrupt the others, meaning reactive measures must be applied
across all identified components simultaneously; **(b)** the absence of a single
hub connecting all clusters suggests these are not coordinated by a single
organization, but rather multiple independent actors exploiting the same
platform vulnerabilities — which points to a systemic onboarding or
authentication weakness rather than a targeted attack. It is important to
note that this interpretation is an inference drawn from network structure
alone — the dataset does not contain onboarding or authentication data to
directly confirm this hypothesis. Validating it would require cross-referencing
with merchant registration records and user authentication logs.

> **Analytical note:** the interpretation of a systemic platform vulnerability
> is a data-supported hypothesis, not a proven fact. The dataset does not contain
> onboarding timestamps, authentication logs, or KYC records that would be
> required to confirm this conclusion. It is presented as the most parsimonious
> explanation given the evidence, and should be validated against those data
> sources before informing policy decisions.

The focused subgraph of user 91637 (34 nodes, 33 edges) confirms the visual
structure of the fraud triangle: a single high-degree user at the center,
radiating fraudulent edges to 22 cards and 1 merchant, with peripheral
connections to 3 additional users via shared card `496045******1160`.

---

### Recommended Actions

#### Immediate actions (block / investigate)

| Target | Criterion | Action |
|---|---|---|
| Merchants 1308, 44927, 73271 | CBK rate = 100% with ≥10 transactions | Immediate suspension + KYC review |
| Devices 357277, 960729, 597308, 174844 | CBK rate = 100% | Permanent blacklist |
| User 91637 | 22 cards · 86.4% CBK · 8-day operation | Account block + network investigation |
| User 11750 | 31 cards · 80.6% CBK | Account block + full transaction audit |

#### Proposed prevention rules

**R1 — Card velocity per user:**
Trigger review when a `user_id` uses ≥3 distinct cards within a 7-day window.
Threshold derived from the finding that multi-card users show a 53.3% CBK rate
vs. 5.8% in the control group — a 9.2× differential.

**R2 — Transaction velocity per hour:**
Trigger automated review for users with ≥3 transactions within a 60-minute
window. 71.4% of such windows resulted in 100% CBK in this dataset.

**R3 — Device blacklist enforcement:**
Reject transactions from devices with a historical CBK rate ≥ 80% and ≥5
transactions. Immediately applicable to the 10 devices identified in this dataset.

**R4 — Merchant watch-list:**
Real-time monitoring of merchants with cumulative CBK rate > 50% and > 10
transactions. Escalate to manual review upon reaching 70%.

**R5 — Card shared across user IDs:**
Any card identified across more than one active `user_id` must be flagged for
immediate review. This pattern has no legitimate explanation.

---

### Additional Data for Enhanced Detection

The dataset provides a solid foundation for behavioral analysis, but several
critical data gaps limited early detection of the patterns identified. The
following data sources are ranked by their estimated impact on detecting fraud
earlier — specifically anchored to the most significant case found: user 91637's
8-day stolen card monetization operation.

---

#### 1. BIN Table (Bank Identification Number) — highest impact

The first six digits of a card number identify the issuing bank, country of
issuance, card brand, and card type (credit, debit, prepaid). This data is
available through BIN lookup APIs and is absent from the current dataset.

Its impact on the user 91637 case would have been decisive: of the 22 cards used
in the operation, at least 8 share the BIN prefixes `530033` and `530034` —
meaning they originate from the same issuing bank and were likely extracted from
the same compromised source (a data breach, a skimming device, or a hacked
e-commerce database). Stolen cards are sold in **dumps** — batches from a single
origin — which is precisely why BIN concentration appears within a single user's
session.

A real-time rule checking for ≥2 distinct cards from the same BIN range within
a single session would have flagged this operation on the **second transaction of
the first night**, before any chargeback was recorded. This is the most powerful
early-detection signal missing from the current data.

---

#### 2. Full Device Fingerprint & Session Metadata

The dataset captures only a `device_id`, with no metadata about the device itself
or the session context. A complete device fingerprint would include IP address,
geolocation, operating system, browser/app user-agent, screen resolution, and
behavioral biometrics (typing cadence, touch pressure, time between field inputs).

Two specific gaps this would close: **(a)** geolocation mismatch — if the device
is geolocated in Brazil but the card BIN indicates a foreign-issued card, that
is an immediate risk signal on the first transaction; **(b)** session anomaly
detection — the time elapsed between consecutive transactions within the same
session (user 91637's intra-night intervals of 15–45 minutes are consistent with
automated or semi-automated tooling, not human behavior).

Additionally, 830 transactions (25.95% of the dataset) have no `device_id` at
all, representing a structural blind spot in the current data collection pipeline.
Mandatory device fingerprinting for all CNP transactions should be treated as a
baseline infrastructure requirement, not an enhancement.

---

#### 3. Full Transaction History (6–12 months per user)

The dataset covers only 31 days, which prevents any baseline behavioral profiling.
In production fraud detection, the most reliable signals are deviations from
an established pattern: a user who always transacts between R$ 200–500 suddenly
submitting a R$ 1,400 transaction at 2 AM with a new card is anomalous precisely
because of the contrast with their history.

For the current dataset, this limitation means it is impossible to distinguish
between a new user making their first legitimate high-value purchase and a
fraudulent actor operating a fresh account. A minimum 6-month history per
`user_id` would enable velocity baselines, typical transaction hour profiles,
and expected ticket ranges — all of which are standard features in production
risk scoring models.

---

#### 4. 3DS Authentication Data (3D Secure)

In CNP transactions, 3D Secure is the protocol that redirects the cardholder to
their bank for additional authentication (OTP, biometric, or password). Whether
a transaction passed, failed, or bypassed 3DS authentication is a critical signal:
fraudsters using stolen card credentials typically cannot complete issuer
authentication challenges, leading them to target merchants that do not enforce
3DS or to exploit fallback flows.

The absence of 3DS data in this dataset means it is impossible to determine
whether the chargebacks were concentrated in non-authenticated transactions —
a pattern that would directly inform both risk scoring and merchant-level policy.

---

#### 5. Merchant Onboarding & MCC Data

Merchant Category Code (MCC) classifies merchants by business type. Combined
with onboarding date and expected transaction volume (declared at registration),
this data enables merchant behavioral baselines. Merchants 1308, 44927, and 73271
showed 100% chargeback rates — but the dataset provides no context on whether
these are recently onboarded merchants, whether their transaction volume exceeds
declared expectations, or whether their MCC is consistent with the transaction
amounts observed.

Ghost merchant fraud — where fraudulent actors register fake businesses to
process stolen card transactions — is one of the most financially damaging fraud
vectors for acquirers. Onboarding data and MCC anomaly detection are the primary
defenses against it.

---

### Financial Impact — Quantifying the Identified Risk

Before diving into the model, it is worth grounding the analysis in business
terms. The following figures quantify the financial exposure associated with
each suspicious group identified in this analysis.

**Dataset-level exposure:**

| Metric | Value |
|---|---|
| Total transaction volume | R$ 2,456,233.48 |
| Total chargeback volume | R$ 568,346.62 |
| CBK share of total volume | **23.1%** |
| Total CBK transactions | 391 |

**Financial exposure by suspicious group:**

| Group | Criterion | Transactions | CBK txns | CBK volume | CBK rate |
|---|---|---|---|---|---|
| Multi-card users | ≥2 cards per user | 435 | 232 | R$ 337,192.44 | 53.3% |
| High-risk merchants | CBK rate ≥ 70%, ≥5 txns | 256 | 223 | R$ 313,324.52 | 87.1% |
| Blacklisted devices | CBK rate = 100%, ≥5 txns | 27 | 27 | R$ 44,600.17 | 100.0% |
| Top 5 fraud actors | Highest card count users | 97 | 84 | R$ 125,960.20 | 86.6% |

**Consolidated impact (unique transactions across all groups):**

| Metric | Value |
|---|---|
| Unique suspicious transactions | 514 out of 3,199 (16.1%) |
| Unique CBK transactions identified | 303 out of 391 (77.5%) |
| Total suspicious volume | R$ 613,549.59 |
| Total CBK volume within suspicious groups | R$ 433,437.35 |
| **% of total CBK volume covered** | **76.3%** |
| % of total dataset volume | 25.0% |

**76.3% of the total fraud volume in this dataset is concentrated within groups
identifiable through behavioral rules alone** — no external data, no ML model
required. The 5 deterministic rules proposed (R1–R5) applied to 25% of
transactions would have intercepted more than three-quarters of all financial
losses to fraud.

This is the core business case for the 3-layer architecture: Layer 1 (rules)
alone recovers the majority of fraud exposure at near-zero computational cost
and latency. Layers 2 and 3 exist to capture the remaining 23.7% — the harder,
lower-signal cases that rules cannot reach.

---

### Model Results — XGBoost Fraud Detection

The model was trained on 9 engineered features derived entirely from the
available transactional dataset. Results on the held-out test set (20% split,
stratified):

| Metric | Value |
|---|---|
| ROC-AUC (test set) | **0.9975** |
| ROC-AUC (5-fold cross-validation) | **0.9977 ± 0.0013** |
| Precision — Fraud class | 0.89 |
| Recall — Fraud class | **1.00** |
| F1-score — Fraud class | 0.94 |
| Overall accuracy | 0.98 |
| False negatives (missed fraud) | **0** |
| False positives (legit flagged as fraud) | 10 |

The model achieved perfect recall on the fraud class — zero confirmed frauds
escaped detection in the test set. The 10 false positives represent a 1.8%
false alarm rate on legitimate transactions, an operationally acceptable cost
given the financial impact of undetected fraud.

**Feature importance — what actually drives the model:**

| Feature | Importance | Source finding |
|---|---|---|
| `merchant_cbk_rate` | **0.807** | Finding #3 — merchant concentration |
| `device_cbk_rate` | 0.050 | Finding #4 — device blacklist |
| `has_device` | 0.033 | Finding #5 — device null |
| `txn_velocity_1h` | 0.021 | Finding #6 — velocity |
| `bin_concentration_24h` | 0.020 | Additional data #1 — BIN range |
| `hour_of_day` | 0.019 | Fraud triangle — overnight pattern |
| `transaction_amount` | 0.016 | Finding #1 — ticket size |
| `cards_7d` | 0.014 | Finding #2 — multi-card |
| `amount_vs_user_avg` | 0.012 | Finding #1 — ticket deviation |
| `is_new_card` | 0.007 | Finding #7 — shared cards |

The dominant importance of `merchant_cbk_rate` (0.807) validates the core
finding of the EDA: merchant identity is the single strongest predictor of
fraud in this dataset. Transactions at merchants with high historical CBK
rates are overwhelmingly likely to be fraudulent.

**Critical caveat — data leakage on top two features:**
`merchant_cbk_rate` and `device_cbk_rate` were computed using the full dataset,
including future transactions relative to each training sample. This constitutes
**data leakage**: in a production environment, these features must be computed
exclusively from historical data available at the moment of each transaction
(e.g., rolling windows). The near-perfect AUC of 0.997 is therefore partially
inflated by this leakage and should not be interpreted as a production-ready
benchmark. The cross-validation score of 0.9977 ± 0.0013 carries the same
caveat. A leak-free implementation using rolling aggregations would produce
lower but more honest performance estimates — and is the correct approach
for any real deployment.

This limitation is declared explicitly because responsible model design requires
distinguishing between what the data can prove and what the model architecture
assumes. The feature engineering logic and the 3-layer architecture remain valid
for production; the specific AUC figures require recalculation with proper
temporal feature computation.

---

### Anti-Fraud Solution Proposal

The patterns identified in this dataset — velocity bursts, multi-card users,
compromised devices, BIN concentration, and inter-entity networks — cannot be
addressed by a single detection mechanism. Each pattern has a different temporal
profile and requires a different detection approach. The proposed solution is
therefore a **three-layer architecture**, where each layer handles what the
others cannot.

The overall design follows the logic of a **closed-loop control system**: every
incoming transaction is a signal to be evaluated, the scoring engine acts as the
controller, the decision (approve / review / block) is the actuation, and
confirmed chargebacks feed back into the system to continuously recalibrate
thresholds and retrain models. This feedback loop is what separates a static
rule engine from an adaptive fraud detection system.

---

#### Layer 1 — Deterministic Rules Engine (real-time, < 50ms)

The first layer applies hard rules derived directly from the patterns confirmed
in this analysis. These rules require no model inference and execute at
authorization time, before any scoring occurs.

| Rule | Condition | Action |
|---|---|---|
| R1 — Card velocity | ≥3 distinct cards per `user_id` in 7 days | Block + manual review |
| R2 — Transaction velocity | ≥3 transactions per `user_id` in 60 minutes | Block + manual review |
| R3 — Device blacklist | Device with historical CBK rate ≥ 80% and ≥5 transactions | Hard block |
| R4 — Merchant watch-list | Merchant CBK rate > 70% and > 10 transactions | Block + KYC escalation |
| R5 — Shared card identity | Card linked to more than one active `user_id` | Flag + manual review |
| R6 — BIN concentration | ≥2 cards from same BIN range in single session | Flag + friction |

Rules R1–R5 are immediately deployable from current data. R6 requires BIN
enrichment but represents the highest-impact addition given the card batch
monetization pattern identified.

**Important design consideration:** rules must include exception handling for
established users. User 49106 — 4 transactions, R$ 16,020, zero CBK — would
trigger R2 but is demonstrably legitimate. Rules should apply reduced friction
(step-up authentication rather than hard block) for users with a clean
transaction history above a defined threshold.

---

#### Layer 2 — Supervised Risk Scoring Model

The second layer assigns a continuous fraud probability score (0 to 1) to each
transaction, enabling graduated responses rather than binary block/approve
decisions. The recommended algorithm is **Gradient Boosting (XGBoost/LightGBM)**,
chosen for its performance on tabular data with mixed feature types and its
native handling of missing values — relevant given the 25.95% missing `device_id`
rate in this dataset.

**Features engineered from available data:**

| Feature | Description | Signal source |
|---|---|---|
| `cards_7d` | Distinct cards used by user in last 7 days | Finding #2 (multi-card) |
| `txn_velocity_1h` | Transactions by user in last 60 minutes | Finding #6 (velocity) |
| `device_cbk_rate` | Historical CBK rate of the device | Finding #4 (devices) |
| `merchant_cbk_rate` | Historical CBK rate of the merchant | Finding #3 (merchants) |
| `amount_vs_user_avg` | Ticket deviation from user's historical mean | Finding #1 (ticket) |
| `hour_of_day` | Transaction hour (0–23) | Fraud triangle (overnight) |
| `bin_concentration` | Cards from same BIN range in session | Additional data #1 |
| `has_device` | Binary flag for device_id presence | Finding #5 (device null) |
| `is_new_card` | First time this card appears for this user | Finding #7 (shared cards) |

**Decision thresholds:**

| Score range | Decision | Rationale |
|---|---|---|
| 0.0 – 0.3 | Approve | Low risk |
| 0.3 – 0.6 | Step-up authentication | Uncertain — add friction without blocking |
| 0.6 – 0.8 | Manual review queue | High risk — human analyst evaluates |
| 0.8 – 1.0 | Hard block | Very high risk — deny authorization |

**Dataset limitations and honest caveats:** the current dataset of 3,199
transactions covering 31 days is insufficient to train a production-grade model.
A robust model requires a minimum of 6 months of data, tens of thousands of
labeled fraud cases, and SMOTE or class-weight balancing to handle the 88/12
legitimate-to-fraud ratio. The architecture proposed here is production-ready
in design; the model itself would require a larger training corpus before
deployment. Presenting this caveat explicitly is part of responsible model
design — a model overfit to 31 days of data would degrade rapidly as fraud
patterns evolve.

---

#### Layer 3 — Entity Graph Analysis

The third layer addresses what rules and scoring models fundamentally cannot
detect alone: **coordinated fraud networks**. A fraudster operating across
multiple `user_id`s with shared cards, or a merchant receiving transactions from
a cluster of compromised devices, produces a network signal that is invisible
when each entity is evaluated in isolation.

The approach is to model all entities — users, cards, devices, and merchants —
as nodes in a graph, with transactions as edges connecting them. This dataset
already contains confirmed network structure: user 91637, merchant 4705, device
563499, and the three other users sharing card `496045******1160` form a
connected subgraph where fraud is concentrated.

**Implementation approach using NetworkX (Python):**

```
Nodes: user_id, card_number, device_id, merchant_id
Edges: each transaction connects user → card, user → device, user → merchant
Edge weight: transaction amount
Node attribute: CBK rate, transaction count
```

Graph analysis enables two capabilities unavailable in the previous layers:
**(a) guilt by association** — a previously unseen user linked to a known
fraudulent device or merchant inherits elevated risk before their first
chargeback is recorded; **(b) network disruption** — blocking a single
high-centrality node (a compromised merchant or device) simultaneously
disrupts all connected fraud actors.

This layer is particularly powerful for detecting ghost merchant networks and
multi-mule card operations — the two most structurally damaging fraud types
identified in this dataset.

---

#### Architecture Summary

```
Incoming transaction
        │
        ▼
┌───────────────────┐
│  Layer 1: Rules   │──── Hard block / Flag ──────────────────────────►
│  (< 50ms)         │
└────────┬──────────┘
         │ (passes rules)
         ▼
┌───────────────────┐
│  Layer 2: Score   │──── Block / Review / Step-up / Approve ─────────►
│  (XGBoost)        │
└────────┬──────────┘
         │ (async, post-authorization)
         ▼
┌───────────────────┐
│  Layer 3: Graph   │──── Network alert / Proactive block ────────────►
│  (NetworkX)       │
└────────┬──────────┘
         │
         ▼
  Confirmed CBK feedback loop
  → Retrain model (Layer 2)
  → Update rule thresholds (Layer 1)
  → Expand graph connections (Layer 3)
```

Each layer compensates for the limitations of the others: rules are fast but
brittle against novel patterns; the scoring model generalizes but requires
labeled history; the graph detects networks but operates with latency. Together,
they provide defense in depth across the full spectrum of fraud behaviors
identified in this dataset.

---

## Part 2 — Industry Knowledge

### 1. Money flow, information flow and the role of the main players in payments

A card payment triggers two parallel flows that operate on entirely different
timescales and involve different sets of actors: an **information flow**
(authorization) that completes in milliseconds, and a **money flow**
(settlement and clearing) that unfolds over days. Understanding both — and
the gap between them — is foundational to understanding fraud risk in acquiring.

---

#### The information flow — authorization

When a cardholder initiates a purchase, the following sequence occurs in
near-real-time (typically under 2 seconds end-to-end):

**Step 1 — Capture:** The merchant's payment terminal or e-commerce checkout
captures the card data (PAN, expiry, CVV in CNP environments) and passes it to
the **payment gateway**, which encrypts the data and forwards it to the acquirer.

**Step 2 — Routing:** The **acquirer** receives the authorization request,
applies its own risk checks (including anti-fraud scoring), and routes the
request to the appropriate **card network** (Visa, Mastercard, Elo, Amex) based
on the card BIN.

**Step 3 — Network routing:** The **card network** acts as a messaging
infrastructure: it identifies the issuing bank from the BIN, applies its own
network-level rules (e.g., Visa Advanced Authorization), and forwards the request
to the **issuer**.

**Step 4 — Issuer decision:** The **issuing bank** performs its own risk
assessment — checking available credit limit, card status (active, blocked,
expired), geographic anomalies, and behavioral signals from its own fraud models.
The issuer returns one of three responses: approved, declined, or referred
(requiring additional cardholder verification).

**Step 5 — Response chain:** The approval or decline travels back through the
card network to the acquirer, which forwards it to the merchant's terminal. The
cardholder sees the result in seconds.

The anti-fraud layer — whether operated by the acquirer, a third-party provider,
or embedded at the issuer — can intercept the transaction at multiple points in
this chain. In the acquiring world, the most impactful interception point is
**between Steps 2 and 3**: the acquirer's anti-fraud system evaluates the request
before it reaches the network, enabling the acquirer to block clearly fraudulent
transactions without consuming network authorization capacity or generating
unnecessary dispute exposure.

In 3D Secure (3DS) environments, an additional authentication step is inserted
between Steps 3 and 4: the cardholder is redirected to their issuer for identity
verification (OTP, biometric, or password). Successful 3DS authentication shifts
the liability for unauthorized transaction chargebacks from the acquirer/merchant
to the issuer — a critical risk transfer mechanism in CNP fraud.

---

#### The money flow — clearing and settlement

Unlike the information flow, money does not move in real time. The financial
settlement of a card transaction involves three distinct phases:

**Clearing (D+0 to D+1):** After a transaction is authorized, the merchant's
acquirer submits a "capture" or "clearing" file to the card network containing
the batch of authorized transactions. The network performs multilateral netting:
it calculates the net position of each acquirer and issuer across all
transactions in the batch, minimizing the number of actual fund transfers
required.

**Settlement (D+1 to D+2):** The card network instructs central bank settlement
systems to transfer the net amounts between acquirers and issuers. Issuers pay
acquirers for the transactions their cardholders made — net of **interchange
fees**, which flow from the acquirer to the issuer as compensation for the
credit risk and fraud risk the issuer bears on the cardholder side.

**Merchant funding (D+1 to D+30):** The acquirer credits the merchant's account
with the transaction value, minus the **MDR (Merchant Discount Rate)** — the
fee the merchant pays for accepting cards. The MDR is composed of three
components: interchange (paid to the issuer), scheme fees (paid to the card
network), and the acquirer's margin. The spread between MDR and interchange is
the acquirer's primary revenue from card processing. Larger merchants negotiate
lower MDRs; smaller merchants subsidize the economics of the network through
higher rates.

**The timing gap and its fraud implications:** The 1–30 day lag between
authorization and merchant funding creates a critical exposure window. A
fraudulent actor who successfully passes authorization receives goods or services
immediately. The acquirer advances funds to the merchant — often before the
cardholder notices the unauthorized charge and disputes it. By the time a
chargeback is filed (which can take up to 120 days), the fraudulent merchant may
have already received settlement and become unreachable. This is the fundamental
economic reason why real-time fraud detection at authorization is the only viable
defense: every fraud that passes authorization has already created a financial
exposure that can only be recovered through a costly and uncertain dispute process.

---

#### The main players — roles, incentives, and risk exposure

**Cardholder:** Initiates transactions and holds a bilateral relationship with
the issuer. The cardholder's primary protection is the chargeback right — the
ability to dispute unauthorized or unfulfilled transactions. This right creates
moral hazard (friendly fraud) and is a primary source of chargeback volume for
acquirers.

**Merchant:** Accepts card payments as a sales channel. Contracts with an
acquirer or sub-acquirer, bears responsibility for delivering goods/services,
and is ultimately liable for chargebacks on fraudulent transactions processed
through their channel. High-risk merchants (those with elevated chargeback rates)
face higher MDRs, reserves, or loss of processing privileges.

**Acquirer:** Enables merchants to accept card payments. Contracts merchants,
processes their transactions, advances settlement funds, and assumes the primary
financial risk for fraud and chargeback losses in its merchant portfolio. The
acquirer's business model is built on the spread between MDR revenue and
interchange + operational costs — and this spread is directly eroded by fraud
losses and chargeback penalties. Merchant underwriting, transaction monitoring,
and anti-fraud are therefore not compliance functions for an acquirer — they are
core P&L levers.

**Card network (scheme):** Owns the brand, the rules, and the routing
infrastructure. Visa and Mastercard do not issue cards, do not extend credit, and
do not bear direct fraud losses — but they set the rules that govern how losses
are allocated (interchange, chargeback liability shifts, dispute timelines) and
they sanction acquirers and issuers that violate network standards. Exceeding
chargeback thresholds (1% for Visa, 1.5% for Mastercard by transaction count)
places an acquirer in a monitoring program with escalating fines and, at the
extreme, loss of network license — an existential outcome.

**Issuer:** The cardholder's bank. Extends credit, approves or declines
transactions, and bears the credit risk of the cardholder relationship. The
issuer also bears fraud losses on card-present counterfeit transactions (where
the chip was not verified) but shifts liability to the acquirer/merchant in CNP
environments where 3DS authentication was not performed. Interchange income
compensates issuers for this risk exposure and the cost of the credit product.

**Payment service providers (PSPs) and processors:** Technology intermediaries
that may sit between any combination of the above players, providing connectivity,
data processing, tokenization, and other services without necessarily bearing
financial risk themselves.

---

### 2. Acquirer, sub-acquirer and payment gateway — key differences

The three terms are frequently conflated because they often coexist within the
same payment stack, but their regulatory status, financial risk exposure, and
role in the transaction flow are fundamentally distinct.

---

#### Acquirer

An acquirer — also called a merchant acquirer or acquiring bank — holds a direct
principal membership with one or more card networks (Visa, Mastercard) and
maintains a settlement account at the central bank. This direct membership
grants the acquirer the right to process card transactions and appear in network
settlement records under its own BIN range.

The acquirer contracts merchants directly, conducts KYC and underwriting at
onboarding, and assumes the full financial and regulatory liability for its
merchant portfolio. When a chargeback is filed against a transaction processed
by the acquirer, the acquirer is the entity debited by the card network — and
it is the acquirer's responsibility to recover those funds from the merchant.
If the merchant is insolvent, has disappeared, or disputes the chargeback claim,
the acquirer absorbs the loss.

Acquirers are subject to full prudential regulation by the central bank (Banco
Central do Brasil, in Brazil's case) and must comply with card network operating
regulations, PCI-DSS data security standards, and AML/KYC obligations. The
capital and compliance requirements for a full acquiring license are substantial,
which creates a significant barrier to entry and explains why the market is
concentrated among a small number of large players. In Brazil: Cielo, Rede,
Stone, GetNet.

The acquirer's revenue model is based on the **MDR spread**: the difference
between the MDR charged to merchants and the interchange fees paid to issuers
plus scheme fees paid to networks. Volume and portfolio quality (low fraud, low
chargeback rates) are the two primary drivers of acquirer profitability.

---

#### Sub-acquirer (Payment Facilitator / PayFac)

A sub-acquirer does not hold a direct network membership. Instead, it contracts
with a sponsoring acquirer that provides the underlying network access and
settlement infrastructure. From the card network's perspective, the sub-acquirer
itself is the **merchant of record**: all transactions processed by the
sub-acquirer's merchants are aggregated under the sub-acquirer's own MID
(Merchant Identification Number) in the network's settlement systems.

This aggregation model has profound risk implications. Because all sub-merchants
transact under a single MID, the card network holds the sub-acquirer — not the
individual sub-merchants — responsible for chargeback rates, compliance
violations, and fraud levels. The sub-acquirer must therefore conduct its own
merchant underwriting and transaction monitoring with the same rigor that a full
acquirer applies, despite lacking the direct network relationship and the capital
base of an acquirer.

The sub-acquirer model enables faster merchant onboarding (days instead of weeks),
lower entry requirements for small and micro-merchants, and bundled financial
services (working capital, insurance, software) that full acquirers rarely offer.
This makes sub-acquirers the dominant player in the long tail of Brazilian
commerce. Examples: PagSeguro, Mercado Pago, SumUp, CloudWalk. The trade-off is
concentrated risk: a single high-fraud sub-merchant can disproportionately impact
the sub-acquirer's overall chargeback rate and trigger network monitoring programs.

From a fraud perspective, sub-acquirers face a unique challenge: **ghost merchant
risk**. Because onboarding is faster and requirements are lower, bad actors
specifically target sub-acquirer platforms to register fake businesses, process
fraudulent transactions, and collect settlement before the fraud is detected.
Three of the merchants identified in this dataset with 100% chargeback rates are
consistent with this pattern.

---

#### Payment gateway

A payment gateway is a technology intermediary — not a financial one. Its sole
function is to securely capture, encrypt, and transmit card data between the
merchant's front-end (website, app, POS terminal) and the acquirer's processing
system. A gateway does not hold funds, does not appear in settlement flows, and
does not bear financial liability for fraud or chargebacks.

The gateway's value proposition is connectivity and security: it handles PCI-DSS
compliant card data capture so the merchant does not have to, supports multiple
acquirers and payment methods through a single integration, and provides the
technical infrastructure for tokenization (replacing card numbers with
non-sensitive tokens for storage and recurring billing).

Gateways can be operated by the acquirer itself (vertically integrated), by the
sub-acquirer, or by independent technology providers (e.g., Braintree, Stripe
Payments, EBANX). In vertically integrated models, the distinction between
gateway and acquirer blurs — a single platform handles both the technical routing
and the financial processing.

**Critical fraud note on gateways:** although a gateway bears no financial
liability for fraud, a security compromise at the gateway level (data breach,
skimming malware on the payment page) can expose card data for thousands or
millions of transactions simultaneously, creating a fraud wave that impacts
multiple acquirers and issuers. The gateway's role in fraud is therefore
primarily about **data security** rather than transaction authorization — but
the downstream financial consequences for the payment ecosystem can be severe.

---

#### How the transaction flow changes for each model

In the **direct acquirer model**, the merchant has a bilateral contract with the
acquirer. Settlement flows directly from the acquirer to the merchant. The
acquirer monitors the merchant's transaction behavior and CBK rate individually.
Onboarding is thorough but slow; MDR rates reflect the merchant's individual
risk profile.

In the **sub-acquirer model**, the merchant contracts with the sub-acquirer.
The sub-acquirer aggregates all its merchants under a single MID, receives a
bulk settlement from the sponsoring acquirer, and distributes funds to individual
sub-merchants according to its own schedule (often D+2 to D+30 depending on
risk tier). The sub-acquirer is responsible for its own merchant monitoring,
dispute handling, and fraud prevention — the sponsoring acquirer holds the
sub-acquirer accountable as a single entity, not its individual sub-merchants.

In the **gateway-only model**, the gateway routes the authorization request to
whichever acquirer the merchant has contracted with. The gateway handles data
transmission; the acquirer handles authorization, settlement, and risk. The
merchant may use multiple acquirers through a single gateway integration for
redundancy or cost optimization (a practice called acquirer routing or smart
routing).

---

### 3. Chargebacks — definition, difference from cancellation, and connection to fraud

#### What a chargeback is

A **chargeback** is a forced, unilateral reversal of a completed card transaction,
initiated by the cardholder through their issuing bank, without requiring the
merchant's consent. It is a consumer protection mechanism built into the card
network operating rules that allows cardholders to recover funds for unauthorized
transactions, non-delivered goods, or services that do not match the description
at the point of sale.

The chargeback process follows a structured dispute lifecycle governed by card
network rules:

**Step 1 — Cardholder dispute:** The cardholder contacts their issuer to dispute
a transaction, providing a reason code (e.g., Visa reason code 10.4 —
"Card Absent Environment" for CNP fraud; 13.1 — "Merchandise/Services Not
Received"). The issuer reviews the claim and, if valid, provisionally credits
the cardholder.

**Step 2 — Chargeback filing:** The issuer files a chargeback with the card
network, which debits the acquirer for the transaction amount plus a chargeback
fee (typically USD 15–25 per dispute). The acquirer is notified and has a
defined window (typically 30 days) to respond.

**Step 3 — Representment:** The acquirer may "represent" the transaction —
providing evidence that the transaction was legitimate (delivery confirmation,
signed receipt, 3DS authentication data). If the evidence is accepted, the
chargeback is reversed and the funds return to the acquirer.

**Step 4 — Pre-arbitration and arbitration:** If the issuer rejects the
representment, either party can escalate to pre-arbitration. If unresolved,
the case goes to network arbitration — a formal adjudication process that results
in a binding decision and assigns costs (arbitration fees of USD 250–500) to the
losing party.

**Step 5 — Final resolution:** If the acquirer cannot successfully represent
the transaction, the chargeback stands and the acquirer absorbs the loss. The
acquirer then attempts to debit the merchant's reserve account or future
settlements. If the merchant has insufficient funds or has already been offboarded,
the acquirer bears the full loss.

This entire process can span 90 to 180 days from the original transaction date,
during which the acquirer has already advanced settlement funds to the merchant.

---

#### How a chargeback differs from a cancellation

A **cancellation** (or refund) is a voluntary, bilateral reversal of a
transaction initiated by the merchant with the customer's cooperation. The
merchant agrees to return the funds — typically because the customer returned a
product, the service was not rendered, or the order was cancelled before
fulfillment. No dispute process is involved, no card network rules are triggered,
no chargeback fees are assessed, and no penalty is applied to the merchant's
chargeback rate.

The fundamental difference is **consent and initiation**:

| Dimension | Chargeback | Cancellation |
|---|---|---|
| Initiated by | Cardholder via issuer | Merchant (with customer agreement) |
| Merchant consent | Not required | Required |
| Network involvement | Full dispute process | Simple reversal message |
| Financial penalty | Chargeback fee + CBK rate impact | None |
| Impact on merchant standing | Yes — counts toward CBK threshold | No |
| Timeline | 90–180 days | Hours to days |
| Reversible | Only through representment | Immediate |

A critical operational distinction: merchants who proactively issue refunds for
disputed transactions (before the cardholder files a chargeback) avoid the
chargeback fee, avoid the CBK rate impact, and preserve their merchant standing.
This creates an important strategic incentive for acquirers to build early dispute
resolution tools — catching disputes before they become chargebacks reduces both
direct costs and regulatory exposure.

---

#### The connection to fraud in the acquiring world

In the CNP environment, chargebacks are the primary financial manifestation of
fraud. The causal chain is direct: a fraudster obtains stolen card credentials
(through phishing, data breaches, card skimming, or purchasing dumps on dark web
markets), uses those credentials to make CNP purchases, the legitimate cardholder
notices the unauthorized charge and disputes it, and the issuer files a
chargeback. The acquirer and ultimately the merchant absorb the loss.

This creates three compounding problems for acquirers:

**The timing problem:** Fraud occurs at authorization; the financial loss
materializes weeks or months later. The average dispute window is 60–120 days,
meaning a fraud wave in November may not fully surface in chargeback volume until
January or February. By then, the fraudulent actors have collected settlement,
the stolen card batch has been exhausted, and detection is post-hoc rather than
preventive. The 8-day operation of user 91637 identified in this case — R$
17,335.51 across 22 cards — would not have generated a single confirmed
chargeback for weeks after the last transaction.

**The regulatory problem:** Card networks impose strict chargeback rate thresholds
on acquirers. Visa's Dispute Monitoring Program (VDMP) triggers at 0.9% dispute
rate or 100 disputes per month. Visa's Fraud Monitoring Program (VFMP) triggers
at 0.65% fraud-to-sales ratio. Mastercard's equivalent programs (MACP, MDMP)
apply similar thresholds. Acquirers in monitoring programs face escalating monthly
fines (starting at USD 25,000), mandatory remediation plans, and ultimately
disqualification from network membership. The 12.22% chargeback rate observed
in this dataset is approximately 13× the Visa trigger threshold — which would
place the acquirer in the highest tier of network sanctions within days of program
entry.

**The friendly fraud problem:** Not all chargebacks are the result of third-party
fraud. A meaningful share — estimated at 20–40% of CNP chargebacks in mature
markets — is "friendly fraud": cardholders who authorized a transaction but
subsequently dispute it to obtain a refund without returning goods (also called
first-party fraud or chargeback abuse). Distinguishing genuine unauthorized fraud
from friendly fraud is analytically complex and has different operational
responses: unauthorized fraud requires detection at authorization; friendly fraud
requires post-transaction evidence collection and representment strategy.

---

### 4. Anti-fraud and how an acquirer uses it

#### What anti-fraud is

**Anti-fraud** is the integrated set of systems, rules, models, and operational
processes that an acquirer (or any payment participant) deploys to detect, prevent,
and respond to fraudulent activity across its transaction portfolio. It is not a
single technology or a single decision point — it is a layered defense that
operates across the full transaction lifecycle: before authorization, at
authorization, after settlement, and in response to confirmed losses.

The economic case for anti-fraud investment is straightforward: the cost of a
fraud detected at authorization is the computational cost of the check (a few
milliseconds of processing). The cost of a fraud detected after settlement is
the full transaction amount, plus chargeback fees, plus the operational cost of
the dispute process, plus the regulatory cost of elevated CBK rates, plus the
reputational cost of merchant attrition. The leverage ratio between these two
outcomes — often 10:1 or higher when all costs are included — explains why
sophisticated acquirers invest heavily in detection infrastructure.

---

#### How an acquirer deploys anti-fraud across the transaction lifecycle

**Pre-authorization — merchant underwriting and onboarding controls**

The first line of defense is not a transaction-level check — it is the decision
to onboard a merchant at all. Ghost merchant fraud (registering a fake business
to process stolen card transactions) requires a live merchant account. Rigorous
KYC at onboarding — verifying business registration, beneficial ownership,
expected transaction volume, and MCC classification — prevents bad actors from
gaining processing access in the first place.

For sub-acquirers, this is particularly critical. The faster onboarding model
that makes sub-acquirers commercially competitive also creates a larger attack
surface. Automated KYC with document verification, business address validation,
and sanctions screening, combined with a risk-based review queue for borderline
applications, is the minimum viable onboarding control.

**At authorization — real-time transaction scoring**

Every incoming authorization request is evaluated in real time against a
combination of deterministic rules and probabilistic models, with a decision
returned within the latency budget of the authorization flow (typically < 300ms).

*Deterministic rules* are fast, transparent, and immediately deployable. They
encode known-bad patterns as hard conditions: a device on a blacklist, a user
exceeding a velocity threshold, a card shared across multiple user identities.
Rules have zero false negative rate for the specific patterns they encode —
but they are brittle against novel fraud patterns that differ even slightly from
the rule definition. Rules are the first line of real-time defense and should
encode every confirmed fraud pattern identified through data analysis.

*Probabilistic models* (gradient boosting classifiers, neural networks, logistic
regression) estimate a continuous fraud probability score for each transaction
based on a feature vector that captures behavioral, contextual, and historical
signals. The model generalizes across patterns not explicitly encoded in rules,
handles feature interactions that are invisible to rule-based logic, and adapts
to new fraud patterns through retraining. The output score drives a graduated
decision: automatic approval below a low threshold, step-up authentication in
the middle band, manual review queue at high scores, and hard block at very high
scores. The threshold calibration is a business decision — trading off false
positive rate (legitimate transactions blocked, generating customer friction)
against false negative rate (fraud that passes undetected, generating financial
loss).

*Entity graph analysis* operates as a complementary layer, identifying network
connections between entities (users, cards, devices, merchants) that indicate
coordinated fraud operations invisible to per-transaction scoring. A new user
linked through a shared card to a known fraud network inherits elevated risk
before their first transaction generates any individual signal. This "guilt by
association" logic is particularly powerful against organized fraud rings
operating through multiple accounts — precisely the pattern identified in this
dataset, where 17 independent fraud clusters were mapped across the entity graph.

**Post-authorization — transaction and portfolio monitoring**

After transactions are processed, the acquirer monitors aggregate behavior at
the merchant level and portfolio level for signals that real-time scoring may
have missed. Chargeback rate trends, unusual transaction hour distributions,
volume spikes inconsistent with declared business type, and concentration of
transactions on specific card BIN ranges are all portfolio-level signals that
become visible only in aggregate. Merchants whose CBK rate exceeds a watch-list
threshold are escalated for manual review; those exceeding blocking thresholds
are suspended pending investigation.

This layer is what would have flagged merchants 1308, 44927, and 73271 in this
dataset — each with 100% chargeback rates across 10–15 transactions. No
transaction-level model is necessary to identify these as high-risk: a simple
rolling CBK rate calculation at the merchant level, applied daily, would have
triggered suspension within the first week of operation.

**Post-chargeback — dispute management and recovery**

When chargebacks do occur, the acquirer must manage the dispute lifecycle
efficiently to maximize representment success rate (recovering funds through
evidence submission) and minimize the operational cost of each dispute. Automated
evidence gathering (delivery confirmations, authentication logs, IP records) and
intelligent representment strategies (knowing which reason codes are winnable
vs. not) directly impact the net loss per chargeback event.

---

#### The false positive problem — fraud prevention vs. customer experience

The central tension in anti-fraud strategy is that every block has two possible
outcomes: a correctly blocked fraud (true positive, financial loss avoided) or
a wrongly blocked legitimate transaction (false positive, revenue lost and
customer frustrated). An acquirer that optimizes exclusively for fraud prevention
will generate false positive rates that drive legitimate customers and merchants
to competitors. An acquirer that optimizes exclusively for approval rate will
accumulate fraud losses and chargeback liability.

The optimal operating point is not a fixed threshold — it varies by merchant
segment, transaction type, cardholder risk profile, and the acquirer's own
risk appetite and competitive positioning. A premium merchant serving high-value,
low-frequency transactions (luxury goods, business travel) will tolerate lower
approval rates in exchange for stronger fraud protection. A high-volume, low-ticket
merchant (food delivery, digital goods) requires near-100% approval rates and
accepts a higher fraud tolerance. Anti-fraud systems must be configurable at
the merchant level to reflect these different operating points — a one-size-fits-all
threshold is a competitive disadvantage.

The analysis conducted in Part 1 of this case illustrates this trade-off
concretely: the 5 deterministic rules proposed (R1–R5) would intercept 76.3%
of confirmed fraud volume while generating false positive exposure on 25% of
total transactions. Calibrating these rules with exception logic for established
users (like user 49106, who generated R$ 16,020 in legitimate high-velocity
transactions) reduces the false positive rate without meaningfully reducing
fraud coverage — which is precisely the kind of analytical reasoning that
distinguishes a well-designed anti-fraud system from a blunt blocking tool.

A card payment triggers two parallel flows that are often conflated but operate
on entirely different timescales: an **information flow** that completes in
milliseconds, and a **money flow** that settles over days.

**The information flow — authorization**

When a cardholder initiates a CNP purchase, the transaction data travels through
a chain of intermediaries in near real-time. The merchant's system forwards the
request to the **acquirer** — the financial institution that processes payments
on behalf of merchants. The acquirer routes the request through the **card
network** (Visa, Mastercard), which acts as the rule-setter and message-routing
infrastructure connecting all participants. The network forwards the request to
the **issuing bank** — the institution that issued the cardholder's card — which
performs its own validation: available limit, card status, and behavioral risk
signals. The issuer returns an approval or denial, which travels back through
the same chain in milliseconds. The anti-fraud layer — whether operated by the
acquirer, a third-party provider, or the issuer — can intercept the transaction
at multiple points before final authorization is granted.

**The money flow — settlement**

Unlike the information flow, money does not move in real time. After
authorization, the acquirer advances the transaction value to the merchant —
already net of the **MDR (Merchant Discount Rate)**, the fee charged for
processing services. The card network then performs a multilateral settlement
between acquirers and issuers, typically on a D+1 basis. The issuer
subsequently bills the cardholder according to the credit cycle. The merchant
therefore never receives the full transaction amount: the MDR, interchange fees,
and scheme fees are deducted before funds reach the merchant's account.

**The main players and their roles**

The **cardholder** initiates the transaction and holds a contractual relationship
with the issuer. The **merchant** accepts the payment and holds a contractual
relationship with the acquirer — this relationship is the foundation of the
acquiring business. The **acquirer** is the entity that enables merchants to
accept card payments: it processes transactions, assumes the financial and fraud
risk associated with the merchant portfolio, and is responsible for merchant
onboarding and compliance. The **card network** (Visa, Mastercard, Elo) owns
the rules, the brand, and the routing infrastructure that connects acquirers and
issuers globally — it does not hold funds or issue cards directly. The **issuer**
is the cardholder's bank: it approves or denies transactions, extends credit, and
is responsible for fraud losses on the cardholder side.

A critical asymmetry defines the risk landscape: when a chargeback occurs, the
issuer refunds the cardholder and debits the acquirer — because the acquirer is
the entity that contracted the merchant and advanced the funds. If the merchant
cannot return the funds (e.g., a ghost merchant or an insolvent business), the
acquirer absorbs the loss. This is why merchant underwriting and ongoing
transaction monitoring are existential functions for any acquiring business.

---

### 2. Acquirer, sub-acquirer and payment gateway — key differences

The three terms are frequently confused because they can coexist in a single
payment stack, but their roles, risk profiles, and regulatory obligations are
fundamentally different.

An **acquirer** holds a direct license with the card networks (Visa, Mastercard)
and maintains a settlement account at the central bank. It contracts merchants
directly, assumes full financial and fraud risk for its portfolio, and is subject
to full prudential regulation. Examples in Brazil: Cielo, Rede, Stone. The
acquirer is the entity that appears in the card network's settlement records.

A **sub-acquirer** (also called a payment facilitator or PayFac) does not hold
a direct network license. It contracts with a sponsoring acquirer and
sub-licenses merchants beneath its own umbrella. From the card network's
perspective, the sub-acquirer itself is the merchant of record — all its
sub-merchants transact under the sub-acquirer's MID (Merchant ID). This creates
a critical risk concentration: the sub-acquirer assumes the fraud and chargeback
liability for its entire merchant base, and if that base contains bad actors,
the sponsoring acquirer is exposed. Examples in Brazil: PagSeguro, Mercado Pago,
CloudWalk. Sub-acquirers typically serve smaller merchants who cannot meet the
onboarding requirements of a full acquirer.

A **payment gateway** is a technology layer, not a financial intermediary. It
encrypts and transmits transaction data between the merchant's system and the
acquirer or processor. It does not hold funds, assume financial risk, or appear
in settlement flows. A gateway can be operated by the acquirer itself, by the
sub-acquirer, or by an independent technology provider. The key distinction: a
gateway touches information but never money.

**How the flow changes for each player:**

In a standard acquirer model, the merchant contracts directly with the acquirer,
and settlement flows directly from acquirer to merchant. In a sub-acquirer model,
the merchant contracts with the sub-acquirer, which aggregates all transactions
under its own MID and receives a single settlement from the sponsoring acquirer
— then redistributes funds to individual sub-merchants. In a gateway-only model,
the gateway routes the transaction to whichever acquirer the merchant has
contracted with, and plays no role in the money flow.

The fraud and chargeback implications differ accordingly. An acquirer monitors
its merchant portfolio directly. A sub-acquirer must monitor its sub-merchants
with the same rigor an acquirer applies to merchants — because it has assumed
that liability. A gateway has no financial exposure to fraud, but a compromised
gateway that leaks card data can trigger large-scale fraud across multiple
acquirers simultaneously.

---

### 3. Chargebacks — definition, difference from cancellation, and connection to fraud

A **chargeback** is a forced reversal of a transaction initiated by the
cardholder through the issuing bank, without the merchant's consent. The
cardholder disputes a charge — claiming it was unauthorized, that the goods were
not delivered, or that the transaction was fraudulent — and the issuer refunds
the amount by debiting the acquirer. The acquirer then attempts to recover the
funds from the merchant. If the merchant cannot or does not respond within the
dispute window, the acquirer absorbs the loss.

A **cancellation** (or refund) is a voluntary reversal initiated by the merchant.
The merchant agrees to return the funds, typically because the customer returned
a product or the service was not rendered. No dispute process is involved, no
card network rules are triggered, and no financial penalty is applied beyond the
transaction itself. The key difference is consent: cancellations are bilateral
agreements; chargebacks are unilateral reversals enforced by the card network.

**The connection to fraud in the acquiring world**

In the context of card-not-present fraud, chargebacks are the primary financial
consequence of a successful attack. When a fraudster uses a stolen card to make
a purchase, the legitimate cardholder eventually notices the unauthorized charge
and disputes it with their issuer. The issuer triggers a chargeback, the
acquirer is debited, and the merchant loses both the goods and the payment.

This creates a critical timing problem for acquirers: the fraud occurs at
authorization, but the financial loss materializes weeks or months later when
the chargeback arrives. By then, the fraudulent merchant may have already
received settlement and disappeared, or the fraudulent transactions may have
compounded across hundreds of cards. This lag between fraud event and financial
consequence is precisely why real-time fraud detection at authorization — before
funds are advanced — is the only economically viable defense.

Card networks impose chargeback thresholds on acquirers (typically 1% of
transaction volume for Visa, 1.5% for Mastercard). Acquirers that exceed these
thresholds face fines, increased monitoring programs, and ultimately the risk of
losing their network license. This regulatory structure means that fraud losses
are not only a direct financial cost — they are an existential compliance risk.
The 12.22% chargeback rate observed in this dataset is approximately 12× the
Visa threshold, which would trigger immediate intervention in a production
environment.

---

### 4. Anti-fraud and how an acquirer uses it

**Anti-fraud** is the set of systems, rules, and processes that evaluate
transactions in real time — or near real time — to estimate the probability that
a given transaction is fraudulent, and to take a decision (approve, review, or
block) before financial exposure is created.

The core function of an anti-fraud system is to operate at the authorization
moment: before the acquirer advances funds to the merchant, before the card
network settles, and before the window for low-cost intervention closes. A fraud
caught at authorization costs nothing beyond the computational cost of the
check. A fraud caught after settlement requires a chargeback dispute, legal
recovery effort, and often results in a direct financial loss.

**How an acquirer uses anti-fraud**

An acquirer operates anti-fraud across two dimensions: **transaction-level
scoring** and **portfolio-level monitoring**.

At the transaction level, every incoming authorization request is evaluated
against a combination of deterministic rules (velocity checks, device blacklists,
BIN concentration flags) and probabilistic models (machine learning classifiers
that score the likelihood of fraud based on behavioral features). The output is
a risk score that drives one of three decisions: automatic approval, step-up
authentication (adding friction without blocking), or hard block. The threshold
between these decisions is a business calibration, not a technical one — a lower
fraud threshold reduces losses but increases false positives, which degrades
legitimate customer experience and drives churn.

At the portfolio level, the acquirer monitors merchant behavior over time:
chargeback rate trends, unusual transaction patterns, volume spikes inconsistent
with the merchant's declared business. This is the layer that would flag the
merchants identified in this analysis — three of which showed 100% chargeback
rates across 10–15 transactions, a pattern that warrants immediate suspension
and KYC re-verification regardless of what transaction-level scoring shows.

**The trade-off that defines anti-fraud strategy**

Every anti-fraud decision involves a fundamental trade-off between two types of
error: **false negatives** (fraud that passes undetected, generating financial
loss) and **false positives** (legitimate transactions blocked, generating
customer friction and revenue loss). An acquirer that blocks too aggressively
loses merchants to competitors. An acquirer that is too permissive accumulates
chargeback liability and risks card network sanctions.

The optimal calibration depends on the merchant segment, the transaction profile,
and the acquirer's risk appetite — but the analytical foundation is always the
same: understand where fraud concentrates, build detection that is precise in
those areas, and continuously recalibrate as patterns evolve. This is exactly
what the analysis in Part 1 of this case demonstrates: by identifying the
behavioral signatures of fraud in a 31-day dataset, it becomes possible to
design rules and models that intercept 76.3% of fraud volume while touching
only 16.1% of transactions.

---

## Project Status

| Stage | Status |
|---|---|
| Exploratory data analysis | ✅ Done |
| Velocity analysis | ✅ Done |
| Composite suspicious patterns | ✅ Done |
| Recommended actions | ✅ Done |
| Additional data for detection | ✅ Done |
| Financial impact quantification | ✅ Done |
| XGBoost model + feature importance | ✅ Done |
| Anti-fraud solution proposal | ✅ Done |
| Part 2 — Industry knowledge | ✅ Done |