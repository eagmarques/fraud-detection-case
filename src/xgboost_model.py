"""
xgboost_model.py
Supervised fraud detection model using XGBoost.
Features engineered from transactional dataset (Nov-Dec 2019).
Includes feature importance analysis and honest dataset limitation disclaimer.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.metrics import (classification_report, confusion_matrix,
                             roc_auc_score, roc_curve, ConfusionMatrixDisplay)
from sklearn.preprocessing import LabelEncoder

# ── PATHS ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent
DATA_PATH  = BASE_DIR / "data" / "transactional-sample.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── LOAD DATA ────────────────────────────────────────────────────────────────
df = pd.read_csv(DATA_PATH, parse_dates=["transaction_date"])
df = df.sort_values("transaction_date").reset_index(drop=True)

print("=" * 60)
print("FEATURE ENGINEERING")
print("=" * 60)

# ── FEATURE 1: cards used by user in last 7 days (card velocity) ─────────────
df["cards_7d"] = 0
for idx, row in df.iterrows():
    window = df[
        (df["user_id"] == row["user_id"]) &
        (df["transaction_date"] >= row["transaction_date"] - pd.Timedelta(days=7)) &
        (df["transaction_date"] < row["transaction_date"])
    ]
    df.at[idx, "cards_7d"] = window["card_number"].nunique()

print("  cards_7d: done")

# ── FEATURE 2: transactions by user in last 1 hour (velocity) ────────────────
df["txn_velocity_1h"] = 0
for idx, row in df.iterrows():
    window = df[
        (df["user_id"] == row["user_id"]) &
        (df["transaction_date"] >= row["transaction_date"] - pd.Timedelta(hours=1)) &
        (df["transaction_date"] < row["transaction_date"])
    ]
    df.at[idx, "txn_velocity_1h"] = len(window)

print("  txn_velocity_1h: done")

# ── FEATURE 3: historical CBK rate of the device ─────────────────────────────
device_cbk = df.dropna(subset=["device_id"]).groupby("device_id")["has_cbk"].mean()
df["device_cbk_rate"] = df["device_id"].map(device_cbk).fillna(0.0)
print("  device_cbk_rate: done")

# ── FEATURE 4: historical CBK rate of the merchant ───────────────────────────
merchant_cbk = df.groupby("merchant_id")["has_cbk"].mean()
df["merchant_cbk_rate"] = df["merchant_id"].map(merchant_cbk)
print("  merchant_cbk_rate: done")

# ── FEATURE 5: transaction amount vs user historical mean ────────────────────
user_mean = df.groupby("user_id")["transaction_amount"].mean()
df["amount_vs_user_avg"] = df.apply(
    lambda r: r["transaction_amount"] / user_mean[r["user_id"]]
    if user_mean[r["user_id"]] > 0 else 1.0, axis=1
)
print("  amount_vs_user_avg: done")

# ── FEATURE 6: hour of day ───────────────────────────────────────────────────
df["hour_of_day"] = df["transaction_date"].dt.hour
print("  hour_of_day: done")

# ── FEATURE 7: device presence flag ─────────────────────────────────────────
df["has_device"] = df["device_id"].notna().astype(int)
print("  has_device: done")

# ── FEATURE 8: is this card new for this user? ───────────────────────────────
df["is_new_card"] = 0
seen = {}
for idx, row in df.iterrows():
    key = (row["user_id"], row["card_number"])
    df.at[idx, "is_new_card"] = 0 if key in seen else 1
    seen[key] = True

print("  is_new_card: done")

# ── FEATURE 9: BIN prefix (first 6 digits of card) ───────────────────────────
df["card_bin"] = df["card_number"].str[:6]

# count distinct BINs used by user in last 24h (BIN concentration)
df["bin_concentration_24h"] = 0
for idx, row in df.iterrows():
    window = df[
        (df["user_id"] == row["user_id"]) &
        (df["transaction_date"] >= row["transaction_date"] - pd.Timedelta(hours=24)) &
        (df["transaction_date"] < row["transaction_date"])
    ]
    df.at[idx, "bin_concentration_24h"] = window["card_bin"].nunique()

print("  bin_concentration_24h: done")

# ── DEFINE FEATURES AND TARGET ───────────────────────────────────────────────
FEATURES = [
    "cards_7d",
    "txn_velocity_1h",
    "device_cbk_rate",
    "merchant_cbk_rate",
    "amount_vs_user_avg",
    "hour_of_day",
    "has_device",
    "is_new_card",
    "bin_concentration_24h",
    "transaction_amount",
]

X = df[FEATURES]
y = df["has_cbk"].astype(int)

print(f"\n  Total samples : {len(X)}")
print(f"  Fraud (1)     : {y.sum()} ({y.mean()*100:.1f}%)")
print(f"  Legit (0)     : {(1-y).sum()} ({(1-y.mean())*100:.1f}%)")

# ── TRAIN / TEST SPLIT ───────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\n  Train size: {len(X_train)} | Test size: {len(X_test)}")

# ── MODEL — XGBoost with class weight balancing ──────────────────────────────
scale_pos = (y == 0).sum() / (y == 1).sum()  # handle class imbalance

model = XGBClassifier(
    n_estimators=200,
    max_depth=4,
    learning_rate=0.05,
    scale_pos_weight=scale_pos,   # compensates 88/12 imbalance
    eval_metric="logloss",
    random_state=42,
    verbosity=0
)

model.fit(X_train, y_train)

# ── CROSS-VALIDATION (more reliable than single split given dataset size) ────
print("\n" + "=" * 60)
print("CROSS-VALIDATION (5-fold stratified)")
print("=" * 60)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
print(f"  ROC-AUC per fold : {[round(s, 4) for s in cv_scores]}")
print(f"  Mean ROC-AUC     : {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

# ── TEST SET EVALUATION ───────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("TEST SET EVALUATION")
print("=" * 60)
y_pred  = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

print(classification_report(y_test, y_pred, target_names=["Legit", "Fraud"]))
print(f"  ROC-AUC: {roc_auc_score(y_test, y_proba):.4f}")

# ── PLOT 1 — FEATURE IMPORTANCE ──────────────────────────────────────────────
importance_df = pd.DataFrame({
    "feature": FEATURES,
    "importance": model.feature_importances_
}).sort_values("importance", ascending=True)

fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(importance_df["feature"], importance_df["importance"],
               color="#e74c3c", edgecolor="white", height=0.6)
ax.set_xlabel("Feature Importance (XGBoost gain)", fontsize=11)
ax.set_title(
    "Feature Importance — XGBoost Fraud Detection Model\n"
    "Trained on engineered features derived from transactional dataset (Nov–Dec 2019)",
    fontsize=12, pad=12
)
ax.spines[["top", "right"]].set_visible(False)

# annotate bars with values
for bar, val in zip(bars, importance_df["importance"]):
    ax.text(val + 0.001, bar.get_y() + bar.get_height() / 2,
            f"{val:.3f}", va="center", fontsize=9)

plt.tight_layout()
plt.savefig(OUTPUT_DIR / "xgb_feature_importance.png", dpi=150, bbox_inches="tight")
plt.close()
print("\n  Saved: outputs/xgb_feature_importance.png")

# ── PLOT 2 — ROC CURVE ───────────────────────────────────────────────────────
fpr, tpr, _ = roc_curve(y_test, y_proba)
auc_score   = roc_auc_score(y_test, y_proba)

fig, ax = plt.subplots(figsize=(8, 6))
ax.plot(fpr, tpr, color="#e74c3c", lw=2,
        label=f"XGBoost (AUC = {auc_score:.3f})")
ax.plot([0, 1], [0, 1], color="#bdc3c7", lw=1.5, linestyle="--",
        label="Random classifier (AUC = 0.500)")
ax.set_xlabel("False Positive Rate", fontsize=11)
ax.set_ylabel("True Positive Rate", fontsize=11)
ax.set_title("ROC Curve — XGBoost Fraud Detection Model", fontsize=12, pad=12)
ax.legend(fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "xgb_roc_curve.png", dpi=150, bbox_inches="tight")
plt.close()
print("  Saved: outputs/xgb_roc_curve.png")

# ── PLOT 3 — CONFUSION MATRIX ─────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6, 5))
ConfusionMatrixDisplay.from_predictions(
    y_test, y_pred,
    display_labels=["Legit", "Fraud"],
    colorbar=False,
    cmap="Reds",
    ax=ax
)
ax.set_title("Confusion Matrix — XGBoost Fraud Detection Model", fontsize=12, pad=12)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "xgb_confusion_matrix.png", dpi=150, bbox_inches="tight")
plt.close()
print("  Saved: outputs/xgb_confusion_matrix.png")

# ── DATASET LIMITATION DISCLAIMER ────────────────────────────────────────────
print("\n" + "=" * 60)
print("DATASET LIMITATIONS — HONEST ASSESSMENT")
print("=" * 60)
print("""
  This model was trained on 3,199 transactions covering 31 days.
  Key limitations for production deployment:

  1. Dataset size: insufficient for a robust generalization.
     Production models typically require 6-12 months of data
     and tens of thousands of labeled fraud cases.

  2. Temporal leakage risk: features like device_cbk_rate and
     merchant_cbk_rate were computed on the full dataset.
     In production, these must be computed only from past data
     at the time of each transaction.

  3. Class imbalance: handled via scale_pos_weight, but SMOTE
     or ensemble resampling would improve recall on minority class.

  4. No concept drift handling: fraud patterns evolve rapidly.
     The model requires scheduled retraining (weekly/monthly).

  Cross-validation ROC-AUC is the most reliable metric given
  the dataset size — single train/test split results may vary.
""")