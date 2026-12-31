"""Graph representations and algorithms implemented without graph libraries."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from heapq import heappop, heappush
from math import inf, isfinite


@dataclass(frozen=True)
class Route:
    cost: float
    path: tuple[str, ...]


class Graph:
    """A graph on string IDs. Parallel edges retain the minimum weight."""

    def __init__(self, *, directed: bool = True, weighted: bool = True) -> None:
        self.directed = directed
        self.weighted = weighted
        self.adj: dict[str, dict[str, float]] = {}

    def add_vertex(self, vertex: str) -> None:
        if not isinstance(vertex, str) or not vertex.strip():
            raise ValueError("vertex must be a nonempty string")
        self.adj.setdefault(vertex, {})

    def add_edge(self, u: str, v: str, weight: float = 1) -> None:
        if not isfinite(weight):
            raise ValueError("edge weight must be finite")
        self.add_vertex(u)
        self.add_vertex(v)
        weight = weight if self.weighted else 1
        self.adj[u][v] = min(weight, self.adj[u].get(v, inf))
        if not self.directed:
            self.adj[v][u] = min(weight, self.adj[v].get(u, inf))

    def edges(self):
        for u, neighbors in self.adj.items():
            for v, weight in neighbors.items():
                yield u, v, weight

    def matrix(self) -> tuple[list[str], list[list[float | None]]]:
        """None means no edge, including diagonal unless self-loop exists."""
        vertices = list(self.adj)
        idx = {v: i for i, v in enumerate(vertices)}
        matrix: list[list[float | None]] = [[None] * len(vertices) for _ in vertices]
        for u, v, w in self.edges():
            matrix[idx[u]][idx[v]] = w
        return vertices, matrix

    @classmethod
    def from_matrix(
        cls,
        vertices: list[str],
        matrix: list[list[float | None]],
        *,
        directed: bool = True,
        weighted: bool = True,
    ) -> Graph:
        if (
            len(set(vertices)) != len(vertices)
            or len(matrix) != len(vertices)
            or any(len(row) != len(vertices) for row in matrix)
        ):
            raise ValueError("invalid matrix dimensions or duplicate vertices")
        if not directed and any(
            matrix[i][j] != matrix[j][i] for i in range(len(vertices)) for j in range(i)
        ):
            raise ValueError("undirected matrix must be symmetric")
        graph = cls(directed=directed, weighted=weighted)
        for v in vertices:
            graph.add_vertex(v)
        for i, row in enumerate(matrix):
            for j, weight in enumerate(row):
                if weight is not None:
                    graph.add_edge(vertices[i], vertices[j], weight)
        return graph

    def require(self, *vertices: str) -> None:
        missing = [v for v in vertices if v not in self.adj]
        if missing:
            raise KeyError(f"unknown vertices: {missing}")

    def reverse(self) -> Graph:
        g = Graph(directed=self.directed, weighted=self.weighted)
        for v in self.adj:
            g.add_vertex(v)
        for u, v, w in self.edges():
            g.add_edge(v, u, w)
        return g

    def undirected(self) -> Graph:
        g = Graph(directed=False, weighted=self.weighted)
        for v in self.adj:
            g.add_vertex(v)
        for u, v, w in self.edges():
            g.add_edge(u, v, w)
        return g

    def without(self, blocked: Iterable[str]) -> Graph:
        blocked = set(blocked)
        self.require(*blocked)
        g = Graph(directed=self.directed, weighted=self.weighted)
        for v in self.adj:
            if v not in blocked:
                g.add_vertex(v)
        for u, v, w in self.edges():
            if u not in blocked and v not in blocked:
                g.add_edge(u, v, w)
        return g


def bfs(g: Graph, start: str) -> dict[str, str | None]:
    g.require(start)
    parent: dict[str, str | None] = {start: None}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in g.adj[u]:
            if v not in parent:
                parent[v] = u
                queue.append(v)
    return parent


def dfs(g: Graph, start: str) -> list[str]:
    g.require(start)
    visited: set[str] = set()
    order = []
    stack = [start]
    while stack:
        u = stack.pop()
        if u in visited:
            continue
        visited.add(u)
        order.append(u)
        stack.extend(reversed(g.adj[u]))
    return order


def path_from(parent: dict[str, str | None], target: str) -> tuple[str, ...]:
    if target not in parent:
        return ()
    path = []
    current: str | None = target
    while current is not None:
        path.append(current)
        current = parent[current]
    return tuple(reversed(path))


def fewest_hops(g: Graph, start: str, target: str) -> Route:
    g.require(target)
    path = path_from(bfs(g, start), target)
    return Route(len(path) - 1 if path else inf, path)


def dijkstra(g: Graph, start: str, target: str, *, naive: bool = False) -> Route:
    """Same shortest path query, with either linear minimum scan or heap."""
    g.require(start, target)
    if any(w < 0 for _, _, w in g.edges()):
        raise ValueError("Dijkstra requires nonnegative weights")
    dist = {v: inf for v in g.adj}
    parent: dict[str, str | None] = {start: None}
    dist[start] = 0
    if naive:
        remaining = set(g.adj)
        while remaining:
            u = min(remaining, key=lambda v: (dist[v], v))
            if dist[u] == inf:
                break
            remaining.remove(u)
            if u == target:
                break
            for v, weight in g.adj[u].items():
                alt = dist[u] + weight
                if v in remaining and alt < dist[v]:
                    dist[v], parent[v] = alt, u
    else:
        heap = [(0.0, start)]
        while heap:
            cost, u = heappop(heap)
            if cost != dist[u]:
                continue
            if u == target:
                break
            for v, weight in g.adj[u].items():
                alt = cost + weight
                if alt < dist[v]:
                    dist[v], parent[v] = alt, u
                    heappush(heap, (alt, v))
    return Route(dist[target], path_from(parent, target))


def components(g: Graph) -> list[set[str]]:
    """Weakly connected components, also valid on undirected graphs."""
    g = g.undirected()
    seen: set[str] = set()
    groups = []
    for v in g.adj:
        if v not in seen:
            group = set(dfs(g, v))
            groups.append(group)
            seen.update(group)
    return groups


def _finish_order(g: Graph) -> list[str]:
    seen = set()
    finish = []
    for root in g.adj:
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(g.adj[root]))]
        while stack:
            v, neighbors = stack[-1]
            child = next(neighbors, None)
            if child is None:
                finish.append(v)
                stack.pop()
            elif child not in seen:
                seen.add(child)
                stack.append((child, iter(g.adj[child])))
    return finish


def kosaraju(g: Graph) -> list[set[str]]:
    reverse = g.reverse()
    seen = set()
    result = []
    for root in reversed(_finish_order(g)):
        if root in seen:
            continue
        group = {root}
        seen.add(root)
        stack = [root]
        while stack:
            for v in reverse.adj[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    group.add(v)
                    stack.append(v)
        result.append(group)
    return result


def tarjan(g: Graph) -> list[set[str]]:
    """Recursive reference implementation for small/medium graphs."""
    indexes: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    result = []

    def visit(v: str) -> None:
        indexes[v] = low[v] = len(indexes)
        stack.append(v)
        on_stack.add(v)
        for w in g.adj[v]:
            if w not in indexes:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], indexes[w])
        if low[v] == indexes[v]:
            group = set()
            while True:
                w = stack.pop()
                on_stack.remove(w)
                group.add(w)
                if w == v:
                    break
            result.append(group)

    for v in g.adj:
        if v not in indexes:
            visit(v)
    return result


def topological_kahn(g: Graph) -> list[str]:
    if not g.directed:
        raise ValueError("topological sorting requires directed graph")
    indegree = dict.fromkeys(g.adj, 0)
    for _, v, _ in g.edges():
        indegree[v] += 1
    queue = deque(v for v in indegree if indegree[v] == 0)
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in g.adj[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)
    if len(order) != len(g.adj):
        raise ValueError("directed cycle")
    return order


def topological_dfs(g: Graph) -> list[str]:
    if not g.directed:
        raise ValueError("topological sorting requires directed graph")
    color = dict.fromkeys(g.adj, 0)
    order = []
    for root in g.adj:
        if color[root]:
            continue
        color[root] = 1
        stack = [(root, iter(g.adj[root]))]
        while stack:
            u, children = stack[-1]
            v = next(children, None)
            if v is None:
                color[u] = 2
                order.append(u)
                stack.pop()
            elif color[v] == 1:
                raise ValueError("directed cycle")
            elif color[v] == 0:
                color[v] = 1
                stack.append((v, iter(g.adj[v])))
    return list(reversed(order))


def has_cycle(g: Graph) -> bool:
    if g.directed:
        try:
            topological_dfs(g)
            return False
        except ValueError:
            return True
    seen = set()
    for root in g.adj:
        if root in seen:
            continue
        seen.add(root)
        stack: list[tuple[str, str | None]] = [(root, None)]
        while stack:
            u, parent = stack.pop()
            for v in g.adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append((v, u))
                elif v != parent:
                    return True
    return False


def is_bipartite(g: Graph) -> bool:
    g = g.undirected()
    color = {}
    for root in g.adj:
        if root in color:
            continue
        color[root] = 0
        queue = deque([root])
        while queue:
            u = queue.popleft()
            for v in g.adj[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    queue.append(v)
                elif color[v] == color[u]:
                    return False
    return True


def bellman_ford(g: Graph, start: str) -> dict[str, float]:
    g.require(start)
    dist = dict.fromkeys(g.adj, inf)
    dist[start] = 0
    edges = list(g.edges())
    for _ in range(len(g.adj) - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                changed = True
        if not changed:
            break
    if any(dist[u] + w < dist[v] for u, v, w in edges):
        raise ValueError("reachable negative cycle")
    return dist


def floyd_warshall(g: Graph) -> dict[str, dict[str, float]]:
    dist = {u: {v: 0 if u == v else inf for v in g.adj} for u in g.adj}
    for u, v, w in g.edges():
        dist[u][v] = min(dist[u][v], w)
    for k in g.adj:
        for u in g.adj:
            for v in g.adj:
                dist[u][v] = min(dist[u][v], dist[u][k] + dist[k][v])
    if any(dist[v][v] < 0 for v in g.adj):
        raise ValueError("negative cycle")
    return dist
