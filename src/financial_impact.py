"""
financial_impact.py
Quantifies the financial exposure of identified suspicious groups.
"""

import pandas as pd
import numpy as np
from pathlib import Path

# ── PATHS ────────────────────────────────────────────────────────────────────
BASE_DIR  = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "transactional-sample.csv"

df = pd.read_csv(DATA_PATH, parse_dates=["transaction_date"])

print("=" * 60)
print("FINANCIAL IMPACT — CONFIRMED CHARGEBACKS")
print("=" * 60)
total_cbk_amount = df[df["has_cbk"]]["transaction_amount"].sum()
total_cbk_count  = df["has_cbk"].sum()
total_amount     = df["transaction_amount"].sum()
print(f"  Total volume (all transactions)  : R$ {total_amount:,.2f}")
print(f"  Total CBK volume                 : R$ {total_cbk_amount:,.2f}")
print(f"  CBK share of total volume        : {total_cbk_amount/total_amount*100:.1f}%")
print(f"  CBK transactions                 : {total_cbk_count}")
print()

print("=" * 60)
print("FINANCIAL IMPACT — BY SUSPICIOUS GROUP")
print("=" * 60)

# ── GROUP 1: multi-card users ─────────────────────────────────────────────────
cards_per_user = df.groupby("user_id")["card_number"].nunique()
multi_card_users = cards_per_user[cards_per_user > 1].index
g1 = df[df["user_id"].isin(multi_card_users)]
g1_cbk = g1[g1["has_cbk"]]
print("Group 1 — Multi-card users (≥2 cards):")
print(f"  Users         : {g1['user_id'].nunique()}")
print(f"  Transactions  : {len(g1)}")
print(f"  CBK txns      : {g1['has_cbk'].sum()}")
print(f"  CBK volume    : R$ {g1_cbk['transaction_amount'].sum():,.2f}")
print(f"  CBK rate      : {g1['has_cbk'].mean()*100:.1f}%")
print()

# ── GROUP 2: merchants with CBK rate ≥ 70% (min 5 txns) ──────────────────────
merch_stats = df.groupby("merchant_id").agg(
    total=("transaction_id","count"),
    cbk=("has_cbk","sum"),
    volume=("transaction_amount","sum")
)
merch_stats["cbk_rate"] = merch_stats["cbk"] / merch_stats["total"]
risky_merchants = merch_stats[
    (merch_stats["cbk_rate"] >= 0.7) & (merch_stats["total"] >= 5)
].index
g2 = df[df["merchant_id"].isin(risky_merchants)]
g2_cbk = g2[g2["has_cbk"]]
print("Group 2 — High-risk merchants (CBK rate ≥ 70%, ≥5 txns):")
print(f"  Merchants     : {g2['merchant_id'].nunique()}")
print(f"  Transactions  : {len(g2)}")
print(f"  CBK txns      : {g2['has_cbk'].sum()}")
print(f"  CBK volume    : R$ {g2_cbk['transaction_amount'].sum():,.2f}")
print(f"  CBK rate      : {g2['has_cbk'].mean()*100:.1f}%")
print()

# ── GROUP 3: blacklisted devices (CBK rate = 100%, min 5 txns) ───────────────
dev_stats = df.dropna(subset=["device_id"]).groupby("device_id").agg(
    total=("transaction_id","count"),
    cbk=("has_cbk","sum"),
    volume=("transaction_amount","sum")
)
dev_stats["cbk_rate"] = dev_stats["cbk"] / dev_stats["total"]
blacklist_devices = dev_stats[
    (dev_stats["cbk_rate"] == 1.0) & (dev_stats["total"] >= 5)
].index
g3 = df[df["device_id"].isin(blacklist_devices)]
g3_cbk = g3[g3["has_cbk"]]
print("Group 3 — Blacklisted devices (CBK rate = 100%, ≥5 txns):")
print(f"  Devices       : {g3['device_id'].nunique()}")
print(f"  Transactions  : {len(g3)}")
print(f"  CBK txns      : {g3['has_cbk'].sum()}")
print(f"  CBK volume    : R$ {g3_cbk['transaction_amount'].sum():,.2f}")
print(f"  CBK rate      : {g3['has_cbk'].mean()*100:.1f}%")
print()

# ── GROUP 4: fraud triangle actors (top 5 multi-card users) ──────────────────
top5_users = cards_per_user[cards_per_user > 1].sort_values(
    ascending=False).head(5).index
g4 = df[df["user_id"].isin(top5_users)]
g4_cbk = g4[g4["has_cbk"]]
print("Group 4 — Top 5 fraud triangle actors (by card count):")
print(f"  Users         : {g4['user_id'].nunique()}")
print(f"  Transactions  : {len(g4)}")
print(f"  CBK txns      : {g4['has_cbk'].sum()}")
print(f"  CBK volume    : R$ {g4_cbk['transaction_amount'].sum():,.2f}")
print(f"  CBK rate      : {g4['has_cbk'].mean()*100:.1f}%")
print()

# ── CONSOLIDATED IMPACT ───────────────────────────────────────────────────────
print("=" * 60)
print("CONSOLIDATED — UNIQUE TRANSACTIONS ACROSS ALL GROUPS")
print("=" * 60)
all_suspicious = pd.concat([g1, g2, g3, g4]).drop_duplicates(
    subset=["transaction_id"])
all_cbk = all_suspicious[all_suspicious["has_cbk"]]

print(f"  Unique suspicious transactions   : {len(all_suspicious)}")
print(f"  Unique CBK transactions          : {all_cbk['has_cbk'].sum()}")
print(f"  Total suspicious volume          : R$ {all_suspicious['transaction_amount'].sum():,.2f}")
print(f"  Total CBK volume (suspicious)    : R$ {all_cbk['transaction_amount'].sum():,.2f}")
print(f"  % of total CBK volume covered    : {all_cbk['transaction_amount'].sum()/total_cbk_amount*100:.1f}%")
print(f"  % of total dataset volume        : {all_suspicious['transaction_amount'].sum()/total_amount*100:.1f}%")