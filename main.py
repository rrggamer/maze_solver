#!/usr/bin/env python3
"""Entry point: rat-in-a-maze simulation.

Physical spec (all configurable via flags):
  - maze grid:       --grid-size      (default 30 x 30 blocks)
  - corridor width:  --cell-size-cm   (default 16cm)
  - rat diameter:    --mouse-size-cm  (default 12cm, must be <= cell size)
Gameplay:
  - exactly one start and one exit (cheese), guaranteed solvable in >= 5 moves
  - rat has a 3-minute real-time wall clock to reach the cheese
  - rat "senses" straight-line distance to the cheese (A* heuristic)
  - algorithm is swappable at runtime: 1=A* 2=Dijkstra 3=BFS 4=DFS
"""

import argparse

from game import Game
from solver import ALGO_ORDER


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--grid-size", type=int, default=30, help="maze grid size in blocks (grid-size x grid-size)")
    p.add_argument("--cell-size-cm", type=float, default=16.0, help="corridor/cell width in cm")
    p.add_argument("--mouse-size-cm", type=float, default=12.0, help="rat diameter in cm (<= cell-size-cm)")
    p.add_argument("--seed", type=int, default=None, help="maze RNG seed for reproducibility")
    p.add_argument("--algorithm", choices=ALGO_ORDER, default="astar", help="pathfinding algorithm to start with")
    return p.parse_args()


def main():
    args = parse_args()
    game = Game(
        grid_size=args.grid_size,
        cell_size_cm=args.cell_size_cm,
        mouse_size_cm=args.mouse_size_cm,
        seed=args.seed,
        algorithm=args.algorithm,
    )
    game.run()


if __name__ == "__main__":
    main()
