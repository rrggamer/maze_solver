"""Maze generation.

Grid is defined directly in blocks (matching the micromouse-style spec):
    grid_size     -- maze is grid_size x grid_size blocks (e.g. 30 x 30)
    cell_size_cm  -- width of each corridor/block, in cm (e.g. 16cm)
    mouse_size_cm -- diameter of the rat, in cm, must be <= cell_size_cm

The overall physical footprint is simply grid_size * cell_size_cm per side.

The maze itself is a "perfect maze" (a spanning tree carved with a randomized
depth-first backtracker): there are no loops, so there is exactly one path
between the start and the exit. Generation retries with new start/exit
corners until that unique path requires at least MIN_SOLUTION_MOVES moves,
per the "cannot be solved in under 5 moves" requirement.
"""

import random
from collections import deque

NORTH, SOUTH, EAST, WEST = "N", "S", "E", "W"
OPPOSITE = {NORTH: SOUTH, SOUTH: NORTH, EAST: WEST, WEST: EAST}
DELTA = {NORTH: (0, -1), SOUTH: (0, 1), EAST: (1, 0), WEST: (-1, 0)}

MIN_SOLUTION_MOVES = 5


class Maze:
    def __init__(self, grid_size=30, cell_size_cm=16.0, mouse_size_cm=12.0, seed=None):
        if mouse_size_cm > cell_size_cm:
            raise ValueError(
                f"mouse_size_cm ({mouse_size_cm}) must not exceed cell_size_cm ({cell_size_cm})"
            )
        self.grid_size = max(2, int(grid_size))
        self.cell_size_cm = cell_size_cm
        self.mouse_size_cm = mouse_size_cm
        self.maze_size_cm = self.grid_size * cell_size_cm
        self.rng = random.Random(seed)

        self.walls = {}  # (x, y) -> set of open directions
        self.start = (0, 0)
        self.exit = (self.grid_size - 1, self.grid_size - 1)
        self._generate_until_valid()

    def in_bounds(self, x, y):
        return 0 <= x < self.grid_size and 0 <= y < self.grid_size

    def neighbors_open(self, cell):
        """Cells reachable from `cell` through an open (non-wall) side."""
        x, y = cell
        for d, (dx, dy) in DELTA.items():
            if d in self.walls[cell]:
                yield (x + dx, y + dy)

    def _carve(self):
        n = self.grid_size
        self.walls = {(x, y): set() for x in range(n) for y in range(n)}
        visited = {(0, 0)}
        stack = [(0, 0)]
        while stack:
            cx, cy = stack[-1]
            dirs = list(DELTA.items())
            self.rng.shuffle(dirs)
            carved = False
            for d, (dx, dy) in dirs:
                nx, ny = cx + dx, cy + dy
                if self.in_bounds(nx, ny) and (nx, ny) not in visited:
                    self.walls[(cx, cy)].add(d)
                    self.walls[(nx, ny)].add(OPPOSITE[d])
                    visited.add((nx, ny))
                    stack.append((nx, ny))
                    carved = True
                    break
            if not carved:
                stack.pop()

    def shortest_path_len(self, start, goal):
        q = deque([start])
        dist = {start: 0}
        while q:
            cur = q.popleft()
            if cur == goal:
                return dist[cur]
            for nxt in self.neighbors_open(cur):
                if nxt not in dist:
                    dist[nxt] = dist[cur] + 1
                    q.append(nxt)
        return None

    def _generate_until_valid(self):
        n = self.grid_size
        corners = [(0, 0), (n - 1, 0), (0, n - 1), (n - 1, n - 1)]
        attempts = 0
        while True:
            attempts += 1
            self._carve()
            self.rng.shuffle(corners)
            self.start, self.exit = corners[0], corners[1]
            dist = self.shortest_path_len(self.start, self.exit)
            if dist is not None and dist >= MIN_SOLUTION_MOVES:
                return
            if attempts > 500:
                # Extremely unlikely for grid_size >= 3, but fail loudly
                # rather than loop forever on a pathological config.
                raise RuntimeError(
                    "Could not generate a maze whose solution needs "
                    f">= {MIN_SOLUTION_MOVES} moves after {attempts} attempts; "
                    "try a larger grid_size."
                )
