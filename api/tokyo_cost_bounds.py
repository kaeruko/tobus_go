"""Query-local reverse static lower bound for Tokyo comfort-cost search.

Every allowed forward edge and virtual egress is included with its stored
binary64 weight. Integer-scaled Dijkstra avoids summation-order error.
The existing rounding guard makes g+h admissible for forward float sums.
Bounds order the queue only, including infinite priorities for unreachable
nodes. Timetables, frontier dominance and candidate grouping remain owned
by the ordinary search. No graph or run survives the query through a cache."""

from collections import Counter, defaultdict
import heapq
from itertools import count
import math
import time

from tokyo_few_transfers_bounds import CostRoundingGuard


def weight(value):
    if type(value) not in (int, float):
        raise ValueError(f"Unexpected cost type: {value!r}")
    result = float(value)
    if not math.isfinite(result) or result < 0 or result != value:
        raise ValueError(f"Expected a finite, nonnegative binary64 cost: {value!r}")
    return result


class GuardedEstimate:
    __slots__ = ("remaining", "guard")

    def __init__(self, remaining, guard):
        self.remaining = remaining
        self.guard = guard

    def __radd__(self, prefix):
        if not math.isfinite(prefix) or not 0 <= prefix <= self.guard._prefix_upper:
            raise ValueError(f"Cost prefix outside rounding certificate: {prefix!r}")
        return self.guard(prefix, self.remaining)


def build(graph, target, egress, excluded, max_pops, check):
    started = time.perf_counter()
    if not graph.is_directed() or graph.is_multigraph():
        raise ValueError("Expected the forward search's directed simple graph")
    if type(max_pops) is not int or max_pops < 1:
        raise ValueError("Expected a finite positive forward-pop allowance")
    seen = Counter()
    removed = 0
    ratios = []
    scale = 1
    largest = 0.0

    def add(u, v, w, kind):
        nonlocal scale, largest
        numerator, denominator = w.as_integer_ratio()
        ratios.append((u, v, numerator, denominator))
        scale = max(scale, denominator)
        largest = max(largest, w)
        seen[kind] += 1

    for index, (u, v, edge) in enumerate(graph.edges(data=True)):
        if index % 1024 == 0:
            check()
        kind = edge.get("etype")
        # Match the forward core, including explicit abstract graph callers.
        cost = weight(edge.get("w", 0.0))
        if excluded(u, v):
            removed += 1
        else:
            add(u, v, cost, kind)
    for u, (cost, meters) in egress.items():
        if u not in graph:
            raise ValueError(f"Egress source outside the search graph: {u!r}")
        weight(meters)
        add(u, target, weight(cost), "egress")

    incoming = defaultdict(list)
    for index, (u, v, numerator, denominator) in enumerate(ratios):
        if index % 1024 == 0:
            check()
        integer = numerator * (scale // denominator)
        incoming[v].append((u, integer))
    del ratios

    distances = {target: 0}
    order = count()
    queue = [(0, next(order), target)]
    popped = 0
    while queue:
        if popped % 1024 == 0:
            check()
        distance, _, v = heapq.heappop(queue)
        popped += 1
        if distance != distances[v]:
            continue
        for u, edge_cost in incoming[v]:
            candidate = distance + edge_cost
            if u not in distances or candidate < distances[u]:
                distances[u] = candidate
                heapq.heappush(queue, (candidate, next(order), u))
    del incoming
    # Any operational suffix projects to a walk. Cycle erasure shortens this
    # walk without increasing forward float cost. This also certifies suffixes
    # whose operational length alone would exceed the forward pop allowance.
    guard = CostRoundingGuard(largest, max(max_pops, len(distances)), len(distances) + 1)
    if not guard._enabled:
        raise ValueError("Unable to certify roundoff for this graph")
    estimates = {}
    for index, (node, exact) in enumerate(distances.items()):
        if index % 1024 == 0:
            check()
        remaining = exact / scale
        if not math.isfinite(remaining) or remaining > guard._remaining_upper:
            raise ValueError(f"Cost suffix outside rounding certificate: {node!r}")
        estimates[node] = GuardedEstimate(remaining, guard)
    check()

    def heuristic(node):
        if node not in graph and node != target:
            raise ValueError(f"Unexpected label node: {node!r}")
        return estimates.get(node, math.inf)

    return heuristic, {
        "nodes": len(graph), "reachable": len(distances), "by_edge_type": dict(seen),
        "excluded": removed, "virtual": target not in graph, "rounding_margin": guard._error,
        "prefix_upper": guard._prefix_upper, "denominator": scale,
        "seconds": time.perf_counter() - started,
    }
