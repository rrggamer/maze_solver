"""Pluggable pathfinding algorithms for the rat.

Every algorithm shares the same signature so the game can swap between them
at runtime:

    solve(maze, start, goal) -> SolveResult

The rat "knows the distance between itself and the cheese" -- that's modeled
as a straight-line (Euclidean) distance heuristic, which is what A* consumes.
It is an admissible heuristic here since each grid step costs 1 and the
straight-line distance is never more than the remaining grid-step distance.
"""

import heapq
import math
import time
from collections import deque
from dataclasses import dataclass, field


def euclidean(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


@dataclass
class SolveResult:
    algorithm: str
    path: list          # list of (x, y) cells from start to goal, inclusive; [] if unsolved
    nodes_expanded: int
    time_seconds: float
    found: bool = field(init=False)

    def __post_init__(self):
        self.found = len(self.path) > 0


def _reconstruct(came_from, current):
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def solve_bfs(maze, start, goal):
    t0 = time.perf_counter()
    frontier = deque([start])
    came_from = {}
    visited = {start}
    expanded = 0
    while frontier:
        cur = frontier.popleft()
        expanded += 1
        if cur == goal:
            return SolveResult("BFS", _reconstruct(came_from, cur), expanded, time.perf_counter() - t0)
        for nxt in maze.neighbors_open(cur):
            if nxt not in visited:
                visited.add(nxt)
                came_from[nxt] = cur
                frontier.append(nxt)
    return SolveResult("BFS", [], expanded, time.perf_counter() - t0)


def solve_dfs(maze, start, goal):
    t0 = time.perf_counter()
    stack = [start]
    came_from = {}
    visited = {start}
    expanded = 0
    while stack:
        cur = stack.pop()
        expanded += 1
        if cur == goal:
            return SolveResult("DFS", _reconstruct(came_from, cur), expanded, time.perf_counter() - t0)
        for nxt in maze.neighbors_open(cur):
            if nxt not in visited:
                visited.add(nxt)
                came_from[nxt] = cur
                stack.append(nxt)
    return SolveResult("DFS", [], expanded, time.perf_counter() - t0)


def solve_dijkstra(maze, start, goal):
    t0 = time.perf_counter()
    dist = {start: 0}
    came_from = {}
    visited = set()
    pq = [(0, start)]
    expanded = 0
    while pq:
        d, cur = heapq.heappop(pq)
        if cur in visited:
            continue
        visited.add(cur)
        expanded += 1
        if cur == goal:
            return SolveResult("Dijkstra", _reconstruct(came_from, cur), expanded, time.perf_counter() - t0)
        for nxt in maze.neighbors_open(cur):
            nd = d + 1
            if nxt not in dist or nd < dist[nxt]:
                dist[nxt] = nd
                came_from[nxt] = cur
                heapq.heappush(pq, (nd, nxt))
    return SolveResult("Dijkstra", [], expanded, time.perf_counter() - t0)


def solve_astar(maze, start, goal):
    t0 = time.perf_counter()
    g_score = {start: 0}
    came_from = {}
    open_heap = [(euclidean(start, goal), start)]
    closed = set()
    expanded = 0
    while open_heap:
        _, cur = heapq.heappop(open_heap)
        if cur in closed:
            continue
        closed.add(cur)
        expanded += 1
        if cur == goal:
            return SolveResult("A*", _reconstruct(came_from, cur), expanded, time.perf_counter() - t0)
        for nxt in maze.neighbors_open(cur):
            tentative_g = g_score[cur] + 1
            if nxt not in g_score or tentative_g < g_score[nxt]:
                g_score[nxt] = tentative_g
                came_from[nxt] = cur
                f = tentative_g + euclidean(nxt, goal)  # rat's known distance-to-cheese
                heapq.heappush(open_heap, (f, nxt))
    return SolveResult("A*", [], expanded, time.perf_counter() - t0)


ALGORITHMS = {
    "astar": solve_astar,
    "dijkstra": solve_dijkstra,
    "bfs": solve_bfs,
    "dfs": solve_dfs,
}

ALGO_ORDER = ["astar", "dijkstra", "bfs", "dfs"]  # order used when cycling with a key


def solve(maze, start, goal, algorithm="astar"):
    fn = ALGORITHMS[algorithm]
    return fn(maze, start, goal)
