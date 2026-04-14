"""
velocity_analysis.py
Velocity Analysis — transactional fraud dataset (Nov–Dec 2019)
Case: Risk Analyst I
"""
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR  = Path(__file__).resolve().parent.parent  # project root
DATA_PATH = BASE_DIR / "data" / "transactional-sample.csv"

df = pd.read_csv(DATA_PATH, parse_dates=["transaction_date"])
df = df.sort_values("transaction_date").reset_index(drop=True)

# ── 1. VELOCITY PER USER — 1-hour window ─────────────────────────────────────
print("=" * 60)
print("1. USERS WITH >1 TRANSACTION IN A 1-HOUR WINDOW")
print("=" * 60)

df_sorted = df.sort_values(["user_id", "transaction_date"])

results = []
for user, group in df_sorted.groupby("user_id"):
    group = group.reset_index(drop=True)
    for i, row in group.iterrows():
        window = group[
            (group["transaction_date"] >= row["transaction_date"]) &
            (group["transaction_date"] <= row["transaction_date"] + pd.Timedelta(hours=1))
        ]
        if len(window) > 1:
            results.append({
                "user_id": user,
                "anchor_time": row["transaction_date"],
                "txns_in_1h": len(window),
                "total_amount": window["transaction_amount"].sum().round(2),
                "cbk_count": window["has_cbk"].sum(),
                "all_cbk": window["has_cbk"].all(),
                "merchants": window["merchant_id"].nunique(),
                "cards": window["card_number"].nunique()
            })

vel = pd.DataFrame(results).drop_duplicates(subset=["user_id","anchor_time"])

# summary
high_vel = vel[vel["txns_in_1h"] >= 3]
print(f"  Windows with 3+ transactions in 1h: {len(high_vel)}")
print(f"  Unique users in these windows : {high_vel['user_id'].nunique()}")
print(f"  % of these windows with total CBK : {(high_vel['all_cbk'].sum()/len(high_vel)*100):.1f}%")
print()
print("Top 15 windows by transaction volume:")
print(high_vel.sort_values("txns_in_1h", ascending=False).head(15).to_string(index=False))
print()

# ── 2. SAME DEVICE, MULTIPLE USERS ───────────────────────────────────────────
print("=" * 60)
print("2. DEVICES USED BY MULTIPLE USERS")
print("=" * 60)
dev_users = df.dropna(subset=["device_id"]).groupby("device_id").agg(
    users=("user_id", "nunique"),
    cards=("card_number", "nunique"),
    total_txn=("transaction_id", "count"),
    cbk_count=("has_cbk", "sum")
).assign(cbk_rate=lambda x: (x["cbk_count"]/x["total_txn"]*100).round(1))

multi_user_dev = dev_users[dev_users["users"] > 1].sort_values("cbk_count", ascending=False)
print(f"  Devices with >1 user: {len(multi_user_dev)}")
print()
print("Top 15 by CBK count:")
print(multi_user_dev.head(15).to_string())
print()

# ── 3. SAME CARD, MULTIPLE USERS ─────────────────────────────────────────────
print("=" * 60)
print("3. CARDS USED BY MORE THAN ONE USER")
print("=" * 60)
card_users = df.groupby("card_number").agg(
    users=("user_id", "nunique"),
    total_txn=("transaction_id", "count"),
    cbk_count=("has_cbk", "sum")
).assign(cbk_rate=lambda x: (x["cbk_count"]/x["total_txn"]*100).round(1))

shared_cards = card_users[card_users["users"] > 1].sort_values("cbk_count", ascending=False)
print(f"  Cards shared between users: {len(shared_cards)}")
print(shared_cards.head(10).to_string())
print()

# ── 4. MULTI-CARD USERS — DETAILED PROFILE ───────────────────────────────────
print("=" * 60)
print("4. TOP 10 MULTI-CARD USERS — DETAILED PROFILE")
print("=" * 60)
cards_per_user = df.groupby("user_id")["card_number"].nunique()
top_multi = cards_per_user[cards_per_user > 1].sort_values(ascending=False).head(10).index

profile = df[df["user_id"].isin(top_multi)].groupby("user_id").agg(
    cards=("card_number", "nunique"),
    merchants=("merchant_id", "nunique"),
    devices=("device_id", "nunique"),
    total_txn=("transaction_id", "count"),
    total_amount=("transaction_amount", "sum"),
    cbk_count=("has_cbk", "sum")
).assign(
    cbk_rate=lambda x: (x["cbk_count"]/x["total_txn"]*100).round(1),
    total_amount=lambda x: x["total_amount"].round(2)
).sort_values("cards", ascending=False)

print(profile.to_string())