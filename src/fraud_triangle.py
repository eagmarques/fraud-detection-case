"""
fraud_triangle.py
Confirmation cross-reference of users 91637 × merchant 4705 × device 563499
"""
import pandas as pd

df = pd.read_csv("data/transactional-sample.csv", parse_dates=["transaction_date"])

# ── Confirm the triangle ─────────────────────────────────────────────────────
print("=" * 60)
print("TRIANGLE: user 91637 × merchant 4705 × device 563499")
print("=" * 60)
triangle = df[df["user_id"] == 91637][
    ["transaction_date","merchant_id","device_id","card_number",
     "transaction_amount","has_cbk"]
].sort_values("transaction_date")
print(triangle.to_string(index=False))
print()
print(f"Unique merchants : {triangle['merchant_id'].nunique()}")
print(f"Unique devices   : {triangle['device_id'].nunique()}")
print(f"Unique cards     : {triangle['card_number'].nunique()}")
print(f"Total            : R$ {triangle['transaction_amount'].sum():.2f}")
print(f"CBK rate         : {triangle['has_cbk'].mean()*100:.1f}%")
print()

# ── Shared cards — other users who used them ─────────────────────────────────
print("=" * 60)
print("USER 91637 CARDS — other users who used them")
print("=" * 60)
cards_91637 = set(df[df["user_id"] == 91637]["card_number"])
shared = df[
    df["card_number"].isin(cards_91637) & (df["user_id"] != 91637)
][["user_id","card_number","transaction_date","transaction_amount","has_cbk"]]
print(f"Other users using the same cards: {shared['user_id'].nunique()}")
print(shared.sort_values("card_number").to_string(index=False))