"""
eda_transactional.py
Exploratory Data Analysis — transactional fraud dataset (Nov–Dec 2019)
Case: Risk Analyst I
"""
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR  = Path(__file__).resolve().parent.parent  # project root
DATA_PATH = BASE_DIR / "data" / "transactional-sample.csv"

# ── 1. LOADING ───────────────────────────────────────────────────────────────
df = pd.read_csv(DATA_PATH, parse_dates=["transaction_date"])
df = df.sort_values("transaction_date").reset_index(drop=True)

print("=" * 60)
print("1. SHAPE AND TYPES")
print("=" * 60)
print(df.shape)
print(df.dtypes)
print()

# ── 2. MISSING VALUES ────────────────────────────────────────────────────────
print("=" * 60)
print("2. MISSING VALUES")
print("=" * 60)
missing = df.isnull().sum()
missing_pct = (missing / len(df) * 100).round(2)
print(pd.DataFrame({"missing": missing, "%": missing_pct}))
print()

# ── 3. CBK DISTRIBUTION ──────────────────────────────────────────────────────
print("=" * 60)
print("3. CHARGEBACK DISTRIBUTION")
print("=" * 60)
cbk = df["has_cbk"].value_counts()
cbk_pct = (cbk / len(df) * 100).round(2)
print(pd.DataFrame({"count": cbk, "%": cbk_pct}))
print()

# ── 4. AMOUNT STATISTICS ─────────────────────────────────────────────────────
print("=" * 60)
print("4. TRANSACTION_AMOUNT — GENERAL STATISTICS")
print("=" * 60)
print(df["transaction_amount"].describe().round(2))
print()

print("By CBK group:")
print(df.groupby("has_cbk")["transaction_amount"].describe().round(2))
print()

# ── 5. CARDINALITY OF KEY ENTITIES ───────────────────────────────────────────
print("=" * 60)
print("5. CARDINALITY")
print("=" * 60)
for col in ["user_id", "merchant_id", "card_number", "device_id"]:
    uniq = df[col].nunique()
    print(f"  {col}: {uniq} unique")
print()

# ── 6. TIME WINDOW ───────────────────────────────────────────────────────────
print("=" * 60)
print("6. TIME WINDOW")
print("=" * 60)
print(f"  Start  : {df['transaction_date'].min()}")
print(f"  End    : {df['transaction_date'].max()}")
print()

# daily volume
daily = df.set_index("transaction_date").resample("D").agg(
    total=("transaction_id", "count"),
    cbk=("has_cbk", "sum"),
    volume=("transaction_amount", "sum")
)
daily["cbk_rate"] = (daily["cbk"] / daily["total"] * 100).round(2)
print("Daily volume (first 10 days):")
print(daily.head(10).to_string())
print()

# ── 7. MISSING DEVICE_ID × CBK ───────────────────────────────────────────────
print("=" * 60)
print("7. MISSING DEVICE_ID × CHARGEBACK")
print("=" * 60)
df["no_device"] = df["device_id"].isnull()
cross = pd.crosstab(df["no_device"], df["has_cbk"], margins=True)
cross.index = ["with_device", "no_device", "Total"]
print(cross)
print()
# CBK rate by device presence
for grp, label in [(True, "no device"), (False, "with device")]:
    sub = df[df["no_device"] == grp]
    rate = sub["has_cbk"].mean() * 100
    print(f"  CBK rate {label}: {rate:.1f}%")
print()

# ── 8. MULTIPLE CARDS PER USER ───────────────────────────────────────────────
print("=" * 60)
print("8. USERS WITH MULTIPLE CARDS")
print("=" * 60)
cards_per_user = df.groupby("user_id")["card_number"].nunique()
multi_card = cards_per_user[cards_per_user > 1]
print(f"  Users with >1 card: {len(multi_card)}")
print(f"  Distribution:")
print(multi_card.value_counts().sort_index().to_string())
print()

# CBK rate for multi-card users vs. normal
multi_users = set(multi_card.index)
df["multi_card_user"] = df["user_id"].isin(multi_users)
for grp, label in [(True, "multi-card"), (False, "single card")]:
    sub = df[df["multi_card_user"] == grp]
    rate = sub["has_cbk"].mean() * 100
    print(f"  CBK rate {label} users: {rate:.1f}%")
print()

# ── 9. TOP CONCENTRATIONS ───────────────────────────────────────────────────
print("=" * 60)
print("9. TOP 10 — MERCHANTS BY CBK VOLUME")
print("=" * 60)
merch = df.groupby("merchant_id").agg(
    total=("transaction_id", "count"),
    cbk_count=("has_cbk", "sum"),
    volume=("transaction_amount", "sum")
).assign(cbk_rate=lambda x: (x["cbk_count"] / x["total"] * 100).round(1))
print(merch.sort_values("cbk_count", ascending=False).head(10).to_string())
print()

print("=" * 60)
print("10. TOP 10 — DEVICES BY CBK VOLUME (excl. NaN)")
print("=" * 60)
dev = df.dropna(subset=["device_id"]).groupby("device_id").agg(
    total=("transaction_id", "count"),
    cbk_count=("has_cbk", "sum"),
    volume=("transaction_amount", "sum")
).assign(cbk_rate=lambda x: (x["cbk_count"] / x["total"] * 100).round(1))
print(dev.sort_values("cbk_count", ascending=False).head(10).to_string())