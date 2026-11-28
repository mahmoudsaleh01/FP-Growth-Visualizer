"""Streamlit UI for the FP-Growth Visualizer."""
import pandas as pd
import streamlit as st

from fp_growth import (build_fp_tree, mine_frequent_itemsets, parse_transactions,
                       support_to_count)
from viz import fp_tree_figure, item_color_map

st.set_page_config(page_title="FP-Growth Visualizer", page_icon="🌳", layout="wide")

# ---------- Palette (matches the architecture diagram) ----------
NAVY, BLUE, GREEN, PURPLE = "#14396b", "#1f6fd0", "#1b8a4b", "#7c5cd6"

st.markdown(f"""
<style>
.block-container {{ padding-top: 1.4rem; max-width: 1250px; }}
#MainMenu, footer {{ visibility: hidden; }}

.hero {{
  background: linear-gradient(120deg, {NAVY} 0%, #1d4f95 100%);
  color: white; padding: 22px 28px; border-radius: 16px; margin-bottom: 18px;
  box-shadow: 0 4px 14px rgba(20,57,107,.25);
}}
.hero h1 {{ margin: 0; font-size: 2rem; color: white; }}
.hero p  {{ margin: 4px 0 0; opacity: .85; font-size: 1rem; }}

.kpi {{
  background: white; border-radius: 14px; padding: 16px 18px;
  border: 1px solid #dbe4f0; border-top: 5px solid var(--c);
  box-shadow: 0 2px 8px rgba(20,57,107,.07);
}}
.kpi .v {{ font-size: 2rem; font-weight: 700; color: var(--c); line-height: 1.1; }}
.kpi .l {{ color: #5b6b82; font-size: .9rem; margin-top: 4px; }}

.sec {{
  font-size: 1.15rem; font-weight: 700; color: {NAVY};
  border-left: 6px solid var(--c, {BLUE}); padding-left: 10px; margin: 6px 0 10px;
}}
[data-testid="stSidebar"] {{ border-right: 1px solid #d5deec; }}
[data-testid="stSidebar"] h2 {{ color: {NAVY}; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: white; border-radius: 14px; }}
.stButton > button[kind="primary"] {{
  background: {GREEN}; border: none; font-weight: 700; padding: .6rem 0;
}}
.stButton > button[kind="primary"]:hover {{ background: #146c3a; }}
</style>
""", unsafe_allow_html=True)


def section(title: str, color: str = BLUE):
    st.markdown(f'<div class="sec" style="--c:{color}">{title}</div>', unsafe_allow_html=True)


def kpi(label: str, value, color: str):
    return f'<div class="kpi" style="--c:{color}"><div class="v">{value}</div><div class="l">{label}</div></div>'


st.markdown("""
<div class="hero">
  <h1>🌳 FP-Growth Visualizer</h1>
  <p>Input Transactions → Header Table → FP-Tree → Frequent Itemsets</p>
</div>
""", unsafe_allow_html=True)

SAMPLE = "A, B, C\nA, B\nA, C\nB, C\nA\nB"

# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    text = st.text_area("Transactions (one per line)", SAMPLE, height=190,
                        help="Separate items with commas. Example: milk, bread, eggs")
    up = st.file_uploader("…or upload CSV / TXT", type=["csv", "txt"])
    if up is not None:
        text = up.read().decode("utf-8", errors="ignore")
    st.divider()
    mode = st.radio("Minimum support type", ["Absolute count", "Percent"], horizontal=True)
    if mode == "Percent":
        sup = st.slider("Minimum support (%)", 1, 100, 30)
    else:
        sup = st.number_input("Minimum support (count)", min_value=1, value=2, step=1)
    st.divider()
    run = st.button("▶ Run FP-Growth", type="primary", width="stretch")

if run:
    st.session_state["data"] = (text, sup, mode)

if "data" not in st.session_state:
    st.info("👈 Enter transactions, set the minimum support, then press **Run FP-Growth**.")
    st.stop()

text, sup, mode = st.session_state["data"]
transactions = parse_transactions(text)
if not transactions:
    st.error("No valid transactions found.")
    st.stop()

min_count = support_to_count(sup, len(transactions), mode == "Percent")
tree = build_fp_tree(transactions, min_count)
itemsets = mine_frequent_itemsets(tree, min_count)
colors = item_color_map(tree)

# ---------- KPIs ----------
k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("Transactions", len(transactions), BLUE), unsafe_allow_html=True)
k2.markdown(kpi("Min support (count)", min_count, PURPLE), unsafe_allow_html=True)
k3.markdown(kpi("Frequent items", len(tree.header), NAVY), unsafe_allow_html=True)
k4.markdown(kpi("Frequent patterns found", len(itemsets), GREEN), unsafe_allow_html=True)
st.write("")

if not tree.header:
    st.warning("No item reaches the minimum support. Try lowering it.")
    st.stop()

# ---------- Tabs ----------
tab1, tab2, tab3 = st.tabs(["🌳 Header Table & FP-Tree", "📋 Frequent Itemsets", "🧾 Input Data"])

with tab1:
    left, right = st.columns([1, 2.2], gap="large")
    with left:
        with st.container(border=True):
            section("Header Table", PURPLE)
            header_df = pd.DataFrame([(i, v["count"]) for i, v in tree.header.items()],
                                     columns=["Item", "Count"])
            st.dataframe(
                header_df, hide_index=True, width="stretch",
                column_config={"Count": st.column_config.ProgressColumn(
                    "Count", min_value=0, max_value=int(header_df["Count"].max()), format="%d")},
            )
            st.caption("Items sorted by frequency (descending).")
    with right:
        with st.container(border=True):
            section("FP-Tree", BLUE)
            step = st.slider("Step-by-step: transactions inserted", 0, len(transactions),
                             len(transactions))
            st.plotly_chart(fp_tree_figure(build_fp_tree(transactions, min_count, upto=step), colors),
                            width="stretch")
            st.caption("Each color = one item · ∅ = root · label = item:count")

with tab2:
    rows = sorted(itemsets.items(), key=lambda x: (len(x[0]), -x[1], sorted(map(str, x[0]))))
    df = pd.DataFrame({
        "Itemset": ["{" + ", ".join(sorted(map(str, s))) + "}" for s, _ in rows],
        "Size": [len(s) for s, _ in rows],
        "Support": [c for _, c in rows],
        "Support %": [round(c / len(transactions) * 100, 1) for _, c in rows],
    })
    with st.container(border=True):
        section("Frequent Itemsets", GREEN)
        sizes = [int(x) for x in sorted(df["Size"].unique())]
        picked = st.pills("Filter by itemset size (empty = show all)", sizes,
                          selection_mode="multi", default=sizes,
                          format_func=lambda n: f"Size {n}")
        chosen = [int(x) for x in picked] if picked else sizes
        view = df[df["Size"].isin(chosen)]
        st.caption(f"Showing {len(view)} of {len(df)} patterns")
        st.dataframe(
            view, hide_index=True, width="stretch",
            column_config={
                "Support": st.column_config.ProgressColumn(
                    "Support", min_value=0, max_value=len(transactions), format="%d"),
                "Support %": st.column_config.NumberColumn("Support %", format="%.1f%%"),
            },
        )
        st.download_button("⬇ Download CSV", view.to_csv(index=False),
                           "frequent_itemsets.csv", "text/csv")

with tab3:
    with st.container(border=True):
        section("Transactions", NAVY)
        st.dataframe(pd.DataFrame({"#": range(1, len(transactions) + 1),
                                   "Items": [", ".join(t) for t in transactions]}),
                     hide_index=True, width="stretch")