"""FP-Growth algorithm (pure Python, no UI dependencies)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Hashable, Iterable, List, Optional, Tuple

Item = Hashable
Transaction = List[Item]


@dataclass
class FPNode:
    item: Optional[Item]
    count: int = 0
    parent: Optional["FPNode"] = None
    children: Dict[Item, "FPNode"] = field(default_factory=dict)
    link: Optional["FPNode"] = None  # node-link in the header table


@dataclass
class FPTree:
    root: FPNode
    header: Dict[Item, dict]  # item -> {"count": int, "head": FPNode}


def count_items(transactions: Iterable[Transaction]) -> Dict[Item, int]:
    """Step 1: frequency of every item (each item counted once per transaction)."""
    counts: Dict[Item, int] = defaultdict(int)
    for t in transactions:
        for item in set(t):
            counts[item] += 1
    return dict(counts)


def _insert(tree: FPTree, items: List[Item], count: int, tails: Dict[Item, FPNode]) -> None:
    node = tree.root
    for item in items:
        child = node.children.get(item)
        if child is None:
            child = FPNode(item, 0, node)
            node.children[item] = child
            if tree.header[item]["head"] is None:
                tree.header[item]["head"] = child
            else:
                tails[item].link = child
            tails[item] = child
        child.count += count
        node = child


def build_fp_tree(
    transactions: List[Transaction],
    min_count: int,
    upto: Optional[int] = None,
    weights: Optional[List[int]] = None,
) -> FPTree:
    """Steps 2-3: build the Header Table and the FP-Tree.

    `upto` limits how many transactions are inserted (for step-by-step views).
    """
    counts = count_items(transactions) if weights is None else _weighted_counts(transactions, weights)
    frequent = {i: c for i, c in counts.items() if c >= min_count}
    # order: support desc, then name asc (deterministic)
    order = {i: r for r, (i, _) in enumerate(sorted(frequent.items(), key=lambda x: (-x[1], str(x[0]))))}

    header = {i: {"count": frequent[i], "head": None} for i in order}
    tree = FPTree(FPNode(None), header)
    tails: Dict[Item, FPNode] = {}

    limit = len(transactions) if upto is None else upto
    for idx, t in enumerate(transactions[:limit]):
        w = 1 if weights is None else weights[idx]
        items = sorted({i for i in t if i in order}, key=order.get)
        if items:
            _insert(tree, items, w, tails)
    return tree


def _weighted_counts(transactions, weights):
    counts: Dict[Item, int] = defaultdict(int)
    for t, w in zip(transactions, weights):
        for item in set(t):
            counts[item] += w
    return dict(counts)


def _prefix_paths(tree: FPTree, item: Item) -> Tuple[List[Transaction], List[int]]:
    paths, weights = [], []
    node = tree.header[item]["head"]
    while node is not None:
        path, p = [], node.parent
        while p is not None and p.item is not None:
            path.append(p.item)
            p = p.parent
        if path:
            paths.append(path[::-1])
            weights.append(node.count)
        node = node.link
    return paths, weights


def _mine(tree: FPTree, min_count: int, suffix: Tuple, out: Dict[frozenset, int]) -> None:
    # process least frequent first
    for item, info in sorted(tree.header.items(), key=lambda x: (x[1]["count"], str(x[0]))):
        new_set = (item,) + suffix
        out[frozenset(new_set)] = info["count"]
        paths, weights = _prefix_paths(tree, item)
        if not paths:
            continue
        cond = build_fp_tree(paths, min_count, weights=weights)
        if cond.header:
            _mine(cond, min_count, new_set, out)


def mine_frequent_itemsets(tree: FPTree, min_count: int) -> Dict[frozenset, int]:
    """Step 4: recursively extract frequent itemsets (no candidate generation)."""
    out: Dict[frozenset, int] = {}
    _mine(tree, min_count, (), out)
    return out


def fp_growth(transactions: List[Transaction], min_count: int):
    """Run the whole pipeline. Returns (tree, itemsets)."""
    tree = build_fp_tree(transactions, min_count)
    return tree, mine_frequent_itemsets(tree, min_count)


def support_to_count(min_support: float, n_transactions: int, is_percent: bool) -> int:
    """Convert a user-entered support (percent or absolute) to an absolute count."""
    import math
    if is_percent:
        return max(1, math.ceil(min_support / 100 * n_transactions))
    return max(1, int(min_support))


def parse_transactions(text: str) -> List[Transaction]:
    """One transaction per line, items separated by comma/space/semicolon."""
    result = []
    for line in text.strip().splitlines():
        items = [x.strip() for x in line.replace(";", ",").replace("،", ",").split(",")]
        if len(items) == 1:
            items = line.split()
        items = [x for x in items if x]
        if items:
            result.append(items)
    return result
