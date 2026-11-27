import networkx as nx
import pandas as pd
from typing import List, Tuple, Dict, Any

def build_graph(df: pd.DataFrame, node_id_col: str = None, edge_cols: List[Tuple[str, str]] = None) -> Dict[str, Any]:
    """Build a simple undirected graph from a DataFrame.

    Args:
        df: Input DataFrame.
        node_id_col: Column name to use as a unique node identifier. If None, the row index is used.
        edge_cols: List of column name pairs that define relationships. For each pair (col_a, col_b) an
            edge is created between the nodes where the values match.

    Returns:
        A dictionary with ``nodes`` and ``edges`` suitable for JSON serialization.
    """
    G = nx.Graph()
    # Determine node ids
    if node_id_col and node_id_col in df.columns:
        node_ids = df[node_id_col].astype(str).tolist()
    else:
        node_ids = df.index.astype(str).tolist()
    # Add nodes with attributes (store the whole row as a dict)
    for nid, (_, row) in zip(node_ids, df.iterrows()):
        G.add_node(nid, **row.to_dict())
    # Add edges based on edge_cols
    if edge_cols:
        for col_a, col_b in edge_cols:
            if col_a not in df.columns or col_b not in df.columns:
                continue
            for _, row in df.iterrows():
                a_val = str(row[col_a])
                b_val = str(row[col_b])
                # Find matching nodes
                a_nodes = [nid for nid, data in G.nodes(data=True) if str(data.get(col_a)) == a_val]
                b_nodes = [nid for nid, data in G.nodes(data=True) if str(data.get(col_b)) == b_val]
                for a in a_nodes:
                    for b in b_nodes:
                        if a != b:
                            G.add_edge(a, b)
    # Serialize
    nodes = [{"id": nid, **attrs} for nid, attrs in G.nodes(data=True)]
    edges = [{"source": u, "target": v} for u, v in G.edges()]
    return {"nodes": nodes, "edges": edges}
