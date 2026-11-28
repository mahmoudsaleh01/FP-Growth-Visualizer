"""Plotly drawing helpers for the FP-Tree."""
import plotly.graph_objects as go
from fp_growth import FPTree, FPNode

ITEM_COLORS = ["#cfe5ff", "#d3f2dc", "#ffe7c2", "#f9d4e4", "#e1d9ff",
               "#d0f1f1", "#fff3b8", "#ffd9d2", "#dfe8c9", "#e6e6e6"]
ROOT_COLOR = "#7c5cd6"
EDGE_COLOR = "#9aa9bf"
BORDER = "#14396b"


def item_color_map(tree: FPTree) -> dict:
    return {item: ITEM_COLORS[i % len(ITEM_COLORS)] for i, item in enumerate(tree.header)}


def _layout(root: FPNode):
    pos, edges, counter = {}, [], [0]

    def walk(node, depth):
        kids = list(node.children.values())
        if not kids:
            x = counter[0]
            counter[0] += 1
        else:
            xs = [walk(k, depth + 1) for k in kids]
            edges.extend((node, k) for k in kids)
            x = sum(xs) / len(xs)
        pos[id(node)] = (x, -depth)
        return x

    walk(root, 0)
    return pos, edges


def fp_tree_figure(tree: FPTree, colors: dict) -> go.Figure:
    pos, edges = _layout(tree.root)
    ex, ey = [], []
    for a, b in edges:
        (x0, y0), (x1, y1) = pos[id(a)], pos[id(b)]
        ex += [x0, x1, None]
        ey += [y0, y1, None]

    nodes, stack = [], [tree.root]
    while stack:
        n = stack.pop()
        nodes.append(n)
        stack.extend(n.children.values())

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines",
                             line=dict(color=EDGE_COLOR, width=2.5), hoverinfo="none"))
    fig.add_trace(go.Scatter(
        x=[pos[id(n)][0] for n in nodes],
        y=[pos[id(n)][1] for n in nodes],
        mode="markers+text",
        text=["∅" if n.item is None else f"{n.item}:{n.count}" for n in nodes],
        textposition="middle center",
        textfont=dict(size=14, color=["white" if n.item is None else BORDER for n in nodes]),
        marker=dict(size=54,
                    color=[ROOT_COLOR if n.item is None else colors.get(n.item, "#cfe5ff") for n in nodes],
                    line=dict(color=BORDER, width=2)),
        hoverinfo="text",
        hovertext=["Root" if n.item is None else f"Item <b>{n.item}</b><br>Count: {n.count}" for n in nodes],
    ))
    fig.update_layout(
        showlegend=False, height=430, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(visible=False, range=[-0.7, max(p[0] for p in pos.values()) + 0.7]),
        yaxis=dict(visible=False),
        plot_bgcolor="white", paper_bgcolor="white",
    )
    return fig
