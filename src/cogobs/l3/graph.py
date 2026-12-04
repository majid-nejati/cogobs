from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping


def adjacency(edges: Iterable[Mapping[str, object]]) -> dict[str, list[str]]:
    graph: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        source, target = edge.get("source"), edge.get("target")
        if not isinstance(source, str) or not isinstance(target, str):
            raise TypeError("Every graph edge needs string source and target IDs")
        graph[source].add(target)
        graph[target].add(source)
    return {node: sorted(neighbors) for node, neighbors in sorted(graph.items())}
