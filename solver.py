from dataclasses import dataclass
from collections import deque
from mazegen import Maze, Direction, SolveError

Cell = tuple[int, int]


@dataclass
class MazeSolver:
    """
    Solver for computing the shortest path in a maze.
    """

    def solve_bfs(self, maze: Maze) -> list[Direction]:
        """
        Find the shortest path from entry to exit using BFS.

        Args:
            maze: Maze to solve.

        Returns:
            List of directions representing the shortest path.

        Raises:
            SolveError: If no valid path exists.
        """

        start = maze.entry
        goal = maze.exit
        if maze.is_blocked(start) or maze.is_blocked(goal):
            raise SolveError("ENTRY/EXIT cannot be blocked")

        q: deque[Cell] = deque([start])
        prev: dict[Cell, tuple[Cell, Direction]] = {}
        seen: set[Cell] = {start}

        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for d, next in maze.neighbors(cur):
                if next in seen or maze.is_blocked(next):
                    continue
                if maze.is_wall_closed(cur, d):
                    continue
                seen.add(next)
                prev[next] = (cur, d)
                q.append(next)

        if goal not in seen:
            raise SolveError("No path found from Entry to Exit")

        path: list[Direction] = []
        cur = goal
        while cur != start:
            p, d = prev[cur]
            path.append(d)
            cur = p
        path.reverse()
        return path
