"""Pygame front-end: rat vs. maze vs. clock.

Controls
--------
SPACE       start / restart the current run (resets the 3-minute clock)
1 2 3 4     pick algorithm: A*, Dijkstra, BFS, DFS
R           generate a brand new random maze (same size settings)
ESC / close quit
"""

import sys
import time

import pygame

from maze import Maze
from solver import ALGO_ORDER, ALGORITHMS, solve

TIME_LIMIT_SECONDS = 3 * 60
MOVE_SECONDS = 0.35  # real time the rat takes to cross one 16cm cell

ALGO_LABELS = {"astar": "A*", "dijkstra": "Dijkstra", "bfs": "BFS", "dfs": "DFS"}

BG = (24, 26, 31)
GRID_BG = (34, 37, 44)
WALL_COLOR = (210, 213, 220)
START_COLOR = (86, 182, 106)
EXIT_COLOR = (240, 196, 60)
PATH_COLOR = (70, 110, 160)
MOUSE_COLOR = (223, 90, 90)
TEXT_COLOR = (235, 235, 240)
DIM_TEXT = (150, 154, 163)
TIME_WARN = (230, 90, 70)

HUD_H = 100
MARGIN = 24
CELL_PX_MAX = 90


class Game:
    def __init__(self, grid_size, cell_size_cm, mouse_size_cm, seed, algorithm):
        pygame.init()
        pygame.display.set_caption("Rat & Maze")

        self.grid_size = grid_size
        self.cell_size_cm = cell_size_cm
        self.mouse_size_cm = mouse_size_cm
        self.seed = seed
        self.algorithm = algorithm

        self.maze = Maze(grid_size, cell_size_cm, mouse_size_cm, seed=seed)

        n = self.maze.grid_size
        self.cell_px = min(CELL_PX_MAX, max(14, 900 // n))
        win_w = n * self.cell_px + 2 * MARGIN
        win_h = n * self.cell_px + 2 * MARGIN + HUD_H
        self.screen = pygame.display.set_mode((win_w, win_h))
        self.font = pygame.font.SysFont("consolas,menlo,monospace", 18)
        self.font_big = pygame.font.SysFont("consolas,menlo,monospace", 26, bold=True)
        self.clock = pygame.time.Clock()

        self.result = None       # SolveResult, computed lazily per algorithm
        self.state = "idle"      # idle -> running -> finished
        self.move_index = 0
        self.run_start_real = None
        self.last_move_real = None
        self.finish_message = ""

        self._resolve()

    # -- solving -----------------------------------------------------
    def _resolve(self):
        self.result = solve(self.maze, self.maze.start, self.maze.exit, self.algorithm)

    def _new_maze(self):
        self.seed = None
        self.maze = Maze(self.grid_size, self.cell_size_cm, self.mouse_size_cm, seed=self.seed)
        self._resolve()
        self._reset_run()

    def _reset_run(self):
        self.state = "idle"
        self.move_index = 0
        self.run_start_real = None
        self.last_move_real = None
        self.finish_message = ""

    def _start_run(self):
        self.state = "running"
        self.move_index = 0
        now = time.perf_counter()
        self.run_start_real = now
        self.last_move_real = now
        self.finish_message = ""

    # -- input ---------------------------------------------------------
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if event.key == pygame.K_SPACE:
                self._start_run()
            elif event.key == pygame.K_r:
                self._new_maze()
            else:
                for i, name in enumerate(ALGO_ORDER, start=1):
                    if event.key == getattr(pygame, f"K_{i}"):
                        self.algorithm = name
                        self._resolve()
                        self._reset_run()
        return True

    # -- update ----------------------------------------------------------
    def update(self):
        if self.state != "running":
            return
        elapsed_real = time.perf_counter() - self.run_start_real
        if elapsed_real >= TIME_LIMIT_SECONDS and self.move_index < len(self.result.path) - 1:
            self.state = "finished"
            self.finish_message = "TIME'S UP -- the rat never reached the cheese."
            return
        now = time.perf_counter()
        while (
            self.move_index < len(self.result.path) - 1
            and now - self.last_move_real >= MOVE_SECONDS
        ):
            self.move_index += 1
            self.last_move_real += MOVE_SECONDS
        if self.move_index >= len(self.result.path) - 1:
            self.state = "finished"
            total = time.perf_counter() - self.run_start_real
            self.finish_message = (
                f"Cheese reached in {len(self.result.path) - 1} moves, "
                f"{total:.1f}s real time (limit {TIME_LIMIT_SECONDS}s)."
            )

    # -- drawing -----------------------------------------------------
    def _cell_center_px(self, cell):
        x, y = cell
        cx = MARGIN + x * self.cell_px + self.cell_px // 2
        cy = HUD_H + MARGIN + y * self.cell_px + self.cell_px // 2
        return cx, cy

    def draw_maze(self):
        n = self.maze.grid_size
        gx0, gy0 = MARGIN, HUD_H + MARGIN
        pygame.draw.rect(
            self.screen, GRID_BG,
            (gx0, gy0, n * self.cell_px, n * self.cell_px),
        )

        # path taken so far (subtle highlight)
        if self.result and self.result.found:
            end = max(self.move_index, 0)
            for cell in self.result.path[: end + 1]:
                cx, cy = self._cell_center_px(cell)
                r = self.cell_px // 2 - 6
                pygame.draw.rect(self.screen, PATH_COLOR, (cx - r, cy - r, 2 * r, 2 * r), border_radius=6)

        thickness = max(2, self.cell_px // 16)
        for y in range(n):
            for x in range(n):
                open_dirs = self.maze.walls[(x, y)]
                px = gx0 + x * self.cell_px
                py = gy0 + y * self.cell_px
                if "N" not in open_dirs:
                    pygame.draw.line(self.screen, WALL_COLOR, (px, py), (px + self.cell_px, py), thickness)
                if "W" not in open_dirs:
                    pygame.draw.line(self.screen, WALL_COLOR, (px, py), (px, py + self.cell_px), thickness)
                if x == n - 1 and "E" not in open_dirs:
                    pygame.draw.line(self.screen, WALL_COLOR, (px + self.cell_px, py), (px + self.cell_px, py + self.cell_px), thickness)
                if y == n - 1 and "S" not in open_dirs:
                    pygame.draw.line(self.screen, WALL_COLOR, (px, py + self.cell_px), (px + self.cell_px, py + self.cell_px), thickness)

        # start marker
        sx, sy = self._cell_center_px(self.maze.start)
        r = self.cell_px // 5
        pygame.draw.rect(self.screen, START_COLOR, (sx - r, sy - r, 2 * r, 2 * r), border_radius=4)

        # cheese at exit
        ex, ey = self._cell_center_px(self.maze.exit)
        r = self.cell_px // 4
        pygame.draw.circle(self.screen, EXIT_COLOR, (ex, ey), r)

        self._draw_mouse()

    def _mouse_position_px(self):
        path = self.result.path
        i = self.move_index
        cur = self._cell_center_px(path[i])
        if self.state == "running" and i < len(path) - 1:
            frac = min(1.0, (time.perf_counter() - self.last_move_real) / MOVE_SECONDS)
            nxt = self._cell_center_px(path[i + 1])
            return (
                cur[0] + (nxt[0] - cur[0]) * frac,
                cur[1] + (nxt[1] - cur[1]) * frac,
            )
        return cur

    def _draw_mouse(self):
        if not self.result or not self.result.found:
            return
        mx, my = self._mouse_position_px()
        radius_px = int(self.cell_px * (self.mouse_size_cm / self.cell_size_cm) / 2)
        pygame.draw.circle(self.screen, MOUSE_COLOR, (int(mx), int(my)), max(4, radius_px))

    def draw_hud(self):
        pygame.draw.rect(self.screen, BG, (0, 0, self.screen.get_width(), HUD_H))

        algo_label = ALGO_LABELS[self.algorithm]
        r = self.result
        line1 = f"Algorithm: {algo_label}   (1=A* 2=Dijkstra 3=BFS 4=DFS)"
        line2 = (
            f"Nodes expanded: {r.nodes_expanded}   "
            f"Compute time: {r.time_seconds * 1000:.3f} ms   "
            f"Path length: {max(0, len(r.path) - 1)} moves"
        )
        self.screen.blit(self.font.render(line1, True, TEXT_COLOR), (MARGIN, 8))
        self.screen.blit(self.font.render(line2, True, DIM_TEXT), (MARGIN, 30))

        if self.state == "running":
            remaining = max(0.0, TIME_LIMIT_SECONDS - (time.perf_counter() - self.run_start_real))
        elif self.state == "idle":
            remaining = TIME_LIMIT_SECONDS
        else:
            remaining = max(0.0, TIME_LIMIT_SECONDS - (time.perf_counter() - self.run_start_real)) if self.run_start_real else 0.0
        mm, ss = divmod(int(remaining), 60)
        timer_color = TIME_WARN if remaining <= 30 else TEXT_COLOR
        timer_text = self.font_big.render(f"{mm:01d}:{ss:02d}", True, timer_color)
        self.screen.blit(timer_text, (self.screen.get_width() - MARGIN - timer_text.get_width(), 6))

        if self.state == "idle":
            msg = "Press SPACE to release the rat.  R = new maze."
            self.screen.blit(self.font.render(msg, True, DIM_TEXT), (MARGIN, 60))
        else:
            self.screen.blit(self.font.render(self.finish_message, True, TEXT_COLOR), (MARGIN, 60))

    def draw(self):
        self.screen.fill(BG)
        self.draw_hud()
        self.draw_maze()
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                running = self.handle_event(event)
                if not running:
                    break
            self.update()
            self.draw()
            self.clock.tick(60)
        pygame.quit()
