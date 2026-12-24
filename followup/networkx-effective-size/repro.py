import json, math, sys
from importlib.metadata import distribution
import networkx as nx

G = nx.DiGraph()
G.add_weighted_edges_from([(0, 1, 2.0), (0, 2, 1.0), (1, 2, 3.0), (3, 2, 1.0), (1, 3, 1.0)])
src = json.loads(distribution("networkx").read_text("direct_url.json") or "{}")
out = {"networkx": nx.__version__, "commit": src.get("vcs_info", {}).get("commit_id"),
       "python": sys.version.split()[0], "sink": 2}
for w in (None, "weight"):
    whole = nx.effective_size(G, weight=w)
    per = nx.effective_size(G, nodes=[2], weight=w)
    out[f"weight={w}"] = {"whole_graph": whole[2], "nodes=[2]": per[2], "all_whole": whole,
                          "all_per_node": nx.effective_size(G, nodes=list(G), weight=w)}


def clean(v):
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    return "nan" if isinstance(v, float) and math.isnan(v) else v


print(json.dumps(clean(out), indent=1))
