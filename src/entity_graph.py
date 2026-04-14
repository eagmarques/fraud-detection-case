"""
entity_graph.py
Fraud network visualization using entity graph analysis.
Nodes: user_id, card_number, device_id, merchant_id
Edges: transactions connecting entities, weighted by amount and colored by CBK
"""

import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

# ── PATHS — relative to this file, works from any working directory ──────────
BASE_DIR   = Path(__file__).resolve().parent.parent  # project root
DATA_PATH  = BASE_DIR / "data" / "transactional-sample.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── LOAD DATA ────────────────────────────────────────────────────────────────
df = pd.read_csv(DATA_PATH, parse_dates=["transaction_date"])

# ── 1. FULL NETWORK — top suspicious entities ────────────────────────────────
def build_fraud_network(df: pd.DataFrame, min_cbk_rate: float = 0.5,
                         min_txn: int = 5) -> nx.Graph:
    """
    Build a graph connecting users, cards, devices and merchants.
    Only includes entities above the minimum CBK rate and transaction threshold.
    """
    G = nx.Graph()

    # identify high-risk users to focus the graph
    user_stats = df.groupby("user_id").agg(
        total=("transaction_id", "count"),
        cbk=("has_cbk", "sum")
    )
    user_stats["cbk_rate"] = user_stats["cbk"] / user_stats["total"]
    risky_users = user_stats[
        (user_stats["cbk_rate"] >= min_cbk_rate) &
        (user_stats["total"] >= min_txn)
    ].index.tolist()

    subset = df[df["user_id"].isin(risky_users)].copy()

    for _, row in subset.iterrows():
        u_node  = f"user_{row['user_id']}"
        c_node  = f"card_{row['card_number']}"
        m_node  = f"merchant_{row['merchant_id']}"

        # add nodes with type and cbk attributes
        G.add_node(u_node,  kind="user",     cbk=row["has_cbk"])
        G.add_node(c_node,  kind="card",     cbk=row["has_cbk"])
        G.add_node(m_node,  kind="merchant", cbk=row["has_cbk"])

        # add edges weighted by transaction amount
        G.add_edge(u_node, c_node,  amount=row["transaction_amount"],
                   cbk=row["has_cbk"])
        G.add_edge(u_node, m_node,  amount=row["transaction_amount"],
                   cbk=row["has_cbk"])

        # add device node only if available
        if pd.notna(row["device_id"]):
            d_node = f"device_{int(row['device_id'])}"
            G.add_node(d_node, kind="device", cbk=row["has_cbk"])
            G.add_edge(u_node, d_node, amount=row["transaction_amount"],
                       cbk=row["has_cbk"])

    return G, subset


# ── 2. FOCUSED GRAPH — fraud triangle user 91637 + shared card network ───────
def build_triangle_network(df: pd.DataFrame) -> nx.Graph:
    """
    Focused subgraph: user 91637's full operation +
    all other users connected via shared cards.
    """
    # cards used by user 91637
    cards_91637 = set(df[df["user_id"] == 91637]["card_number"])

    # all users connected to those cards
    connected_users = df[df["card_number"].isin(cards_91637)]["user_id"].unique()

    subset = df[df["user_id"].isin(connected_users)].copy()

    G = nx.Graph()

    for _, row in subset.iterrows():
        u_node = f"user_{row['user_id']}"
        c_node = f"card_{row['card_number']}"
        m_node = f"merchant_{row['merchant_id']}"

        is_cbk = row["has_cbk"]
        is_focal = row["user_id"] == 91637

        G.add_node(u_node,  kind="user",     cbk=is_cbk, focal=is_focal)
        G.add_node(c_node,  kind="card",     cbk=is_cbk, focal=is_focal)
        G.add_node(m_node,  kind="merchant", cbk=is_cbk, focal=is_focal)
        G.add_edge(u_node, c_node, cbk=is_cbk)
        G.add_edge(u_node, m_node, cbk=is_cbk)

        if pd.notna(row["device_id"]):
            d_node = f"device_{int(row['device_id'])}"
            G.add_node(d_node, kind="device", cbk=is_cbk, focal=is_focal)
            G.add_edge(u_node, d_node, cbk=is_cbk)

    return G, subset


# ── 3. PLOTTING HELPERS ──────────────────────────────────────────────────────
KIND_COLORS = {
    "user":     "#e74c3c",   # red
    "card":     "#3498db",   # blue
    "merchant": "#2ecc71",   # green
    "device":   "#f39c12",   # orange
}

def get_node_attributes(G: nx.Graph):
    """Return color and size lists for all nodes based on type and CBK."""
    colors, sizes = [], []
    for node, data in G.nodes(data=True):
        kind  = data.get("kind", "user")
        colors.append(KIND_COLORS.get(kind, "#95a5a6"))
        # highlight focal node (user 91637) with larger size
        sizes.append(900 if data.get("focal") else 400)
    return colors, sizes

def get_edge_colors(G: nx.Graph):
    """Color edges red if CBK=True, grey otherwise."""
    return ["#e74c3c" if data.get("cbk") else "#bdc3c7"
            for _, _, data in G.edges(data=True)]


# ── 4. PLOT 1 — FULL SUSPICIOUS NETWORK ──────────────────────────────────────
print("Building full suspicious entity network...")
G_full, subset_full = build_fraud_network(df, min_cbk_rate=0.5, min_txn=5)
print(f"  Nodes: {G_full.number_of_nodes()} | Edges: {G_full.number_of_edges()}")

fig, ax = plt.subplots(figsize=(18, 14))
pos = nx.spring_layout(G_full, seed=42, k=1.8)
node_colors, node_sizes = get_node_attributes(G_full)
edge_colors = get_edge_colors(G_full)

nx.draw_networkx(
    G_full, pos, ax=ax,
    node_color=node_colors,
    node_size=node_sizes,
    edge_color=edge_colors,
    font_size=6,
    font_color="black",
    width=0.8,
    alpha=0.9,
    with_labels=True
)

# legend
legend_handles = [
    mpatches.Patch(color=c, label=k.capitalize())
    for k, c in KIND_COLORS.items()
] + [
    mpatches.Patch(color="#e74c3c", label="Fraudulent edge (CBK=True)"),
    mpatches.Patch(color="#bdc3c7", label="Legitimate edge (CBK=False)"),
]
ax.legend(handles=legend_handles, loc="upper left", fontsize=9,
          framealpha=0.9)
ax.set_title(
    "Fraud Entity Network — High-Risk Users (CBK rate ≥ 50%, ≥5 transactions)\n"
    "Nodes: Users · Cards · Merchants · Devices | Red edges = confirmed chargeback",
    fontsize=13, pad=15
)
ax.axis("off")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "graph_full_network.png", dpi=150, bbox_inches="tight")
plt.close()
print("  Saved: outputs/graph_full_network.png")


# ── 5. PLOT 2 — FRAUD TRIANGLE FOCUSED SUBGRAPH ───────────────────────────────
print("\nBuilding fraud triangle subgraph (user 91637 + shared card network)...")
G_tri, subset_tri = build_triangle_network(df)
print(f"  Nodes: {G_tri.number_of_nodes()} | Edges: {G_tri.number_of_edges()}")

fig, ax = plt.subplots(figsize=(14, 10))
pos = nx.spring_layout(G_tri, seed=7, k=2.2)
node_colors, node_sizes = get_node_attributes(G_tri)
edge_colors = get_edge_colors(G_tri)

nx.draw_networkx(
    G_tri, pos, ax=ax,
    node_color=node_colors,
    node_size=node_sizes,
    edge_color=edge_colors,
    font_size=7,
    font_color="black",
    width=1.2,
    alpha=0.92,
    with_labels=False
)

# draw labels only for key nodes to reduce visual clutter
key_nodes = {n: n for n in G_tri.nodes()
             if G_tri.nodes[n].get("kind") in ["user", "merchant", "device"]}
nx.draw_networkx_labels(G_tri, pos, labels=key_nodes,
                        font_size=7, font_color="black", ax=ax)

legend_handles = [
    mpatches.Patch(color=c, label=k.capitalize())
    for k, c in KIND_COLORS.items()
] + [
    mpatches.Patch(color="#e74c3c", label="Fraudulent edge (CBK=True)"),
    mpatches.Patch(color="#bdc3c7", label="Legitimate edge (CBK=False)"),
]
ax.legend(handles=legend_handles, loc="upper left", fontsize=9,
          framealpha=0.9)
ax.set_title(
    "Fraud Triangle — user_91637 × merchant_4705 × device_563499\n"
    "Connected via shared card to users 34289, 75487, 38392 | Larger node = focal actor",
    fontsize=12, pad=15
)
ax.axis("off")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "graph_triangle.png", dpi=150, bbox_inches="tight")
plt.close()
print("  Saved: outputs/graph_triangle.png")


# ── 6. NETWORK METRICS ────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("NETWORK METRICS — FULL SUSPICIOUS NETWORK")
print("=" * 60)
print(f"  Connected components : {nx.number_connected_components(G_full)}")
print(f"  Network density      : {nx.density(G_full):.4f}")
print()

# top 10 nodes by degree (most connected = highest systemic risk)
degree_df = pd.DataFrame(
    [(n, d, G_full.nodes[n].get("kind","?"))
     for n, d in G_full.degree()],
    columns=["node", "degree", "kind"]
).sort_values("degree", ascending=False)

print("Top 10 most connected nodes (highest systemic risk):")
print(degree_df.head(10).to_string(index=False))