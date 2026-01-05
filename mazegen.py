"""
mazegen — Single-file reusable maze generator module (Chapter VI)

This file is intended to be installed via pip and imported from a
future project.

It provides:
- Maze structure (4-bit walls per cell: N/E/S/W; bit=1 means wall is closed)
- Direction enum
- MazeGenerator base class + Prim / Kruskal / DFS generators
- Constraints helpers: place_42(), check_3x3_open(), check_perfect()
- Shortest-path solver: solve_bfs(maze)

Basic example:
    from mazegen import PrimGenerator, solve_bfs

    gen = PrimGenerator(
        width=21,
        height=21,
        entry=(0, 0),
        exit=(20, 20),
        seed=42,
    )
    maze = gen.generate()
    maze.place_42()
    maze.check_3x3_open(max_open_edges=8)
    path = solve_bfs(maze)

    print("Hex rows:", maze.to_hex_lines())
    print("Path length:", len(path))

Custom parameters:
- width, height: maze size
- seed: deterministic generation
- entry, exit: endpoints
- blocked: optional set of blocked cells preserved by generators

Access structure:
- maze.cell_value[(x, y)] -> wall mask (int)
- maze.blocked -> set of blocked cells
- maze.to_hex_lines() -> list[str] (hex per row)

Access a solution:
- solve_bfs(maze) -> list[Direction]
"""
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Deque, Iterable, Optional
import random


Cell = tuple[int, int]


# Exceptions
class MazeError(Exception):
    """Base class for all maze-related exceptions."""


class ConfigError(MazeError):
    """Raised when configuration values are invalid."""


class MazeSizeError(MazeError):
    """Raised when maze size is invalid."""


class MazeBoundsError(MazeError):
    """Raised when coordinates are outside maze bounds."""


class GenerationError(MazeError):
    """Raised when an error occurs during maze generation."""


class TemplatePlacementError(MazeError):
    """Raised when the '42' template cannot be placed."""


class RuleViolationError(MazeError):
    """Raised when maze constraints are violated."""


class SolveError(MazeError):
    """Raised when solving the maze fails."""


# Direction / Encoding
class Direction(str, Enum):
    """Enumeration for maze movement directions."""
    N = "N"
    E = "E"
    S = "S"
    W = "W"


DIRS: dict[Direction, tuple[int, int]] = {
    Direction.N: (0, -1),
    Direction.E: (1, 0),
    Direction.S: (0, 1),
    Direction.W: (-1, 0),
}

OPP: dict[Direction, Direction] = {
    Direction.N: Direction.S,
    Direction.S: Direction.N,
    Direction.E: Direction.W,
    Direction.W: Direction.E,
}

# bit=1 means wall is closed
WALL_MASK: dict[Direction, int] = {
    Direction.N: 1,   # 0001
    Direction.E: 2,   # 0010
    Direction.S: 4,   # 0100
    Direction.W: 8,   # 1000
}

ALL_CLOSED = 0xF  # 1111


# Maze
@dataclass
class Maze:
    """
    Represents a maze with specified width, height, entry, and exit.

    Attributes:
        width: Maze width in cells.
        height: Maze height in cells.
        entry: Entry cell (x, y).
        exit: Exit cell (x, y).
        blocked: Set of blocked cells.
        cell_value: Dict mapping Cell -> 4-bit wall mask (bit=1 closed).
    """
    width: int
    height: int
    entry: Cell
    exit: Cell

    def __post_init__(self) -> None:
        """
        Initialize maze storage and validate basic constraints.

        Raises:
            MazeSizeError: If width/height are smaller than 2.
            MazeBoundsError: If entry/exit out of bounds.
            ConfigError: If entry equals exit.
        """
        if self.width < 2 or self.height < 2:
            raise MazeSizeError("width/height must be >= 2")
        if self.entry == self.exit:
            raise ConfigError("ENTRY and EXIT cannot be the same")
        if not self.in_bounds(self.entry) or not self.in_bounds(self.exit):
            raise MazeBoundsError("ENTRY/EXIT is out of bounds")

        self.blocked: set[Cell] = set()
        self.cell_value: dict[Cell, int] = {
            (x, y): ALL_CLOSED
            for y in range(self.height)
            for x in range(self.width)
        }

    def in_bounds(self, c: Cell) -> bool:
        """Return True if a cell is within maze bounds."""
        x, y = c
        return 0 <= x < self.width and 0 <= y < self.height

    def neighbors(self, c: Cell) -> Iterable[tuple[Direction, Cell]]:
        """Yield neighbors of a given cell with their direction."""
        x, y = c
        for d, (dx, dy) in DIRS.items():
            n: Cell = (x + dx, y + dy)
            if self.in_bounds(n):
                yield d, n

    def is_blocked(self, c: Cell) -> bool:
        """Return True if the cell is blocked."""
        return c in self.blocked

    def is_wall_closed(self, c: Cell, d: Direction) -> bool:
        """Return True if the wall of c in direction d is closed."""
        return (self.cell_value[c] & WALL_MASK[d]) != 0

    def _set_wall_one_side(self, c: Cell, d: Direction, closed: bool) -> None:
        """Set wall status (open/closed) for one side of a cell."""
        mask = WALL_MASK[d]
        if closed:
            self.cell_value[c] |= mask
        else:
            self.cell_value[c] &= ~mask

    def _set_wall_pair(self, a: Cell, d: Direction, closed: bool) -> None:
        """
        Set wall status for cell a and its neighbor consistently.

        Raises:
            MazeBoundsError: If a is out of bounds.
        """
        if not self.in_bounds(a):
            raise MazeBoundsError("Wall update out of bounds")

        ax, ay = a
        dx, dy = DIRS[d]
        b = (ax + dx, ay + dy)

        self._set_wall_one_side(a, d, closed)
        if self.in_bounds(b):
            self._set_wall_one_side(b, OPP[d], closed)

    def carve(self, a: Cell, b: Cell) -> None:
        """
        Carve a passage between two adjacent cells.

        Raises:
            MazeBoundsError: If either cell out of bounds.
            GenerationError: If carving through blocked or non-adjacent cells.
        """
        if not self.in_bounds(a) or not self.in_bounds(b):
            raise MazeBoundsError("carve out of bounds")
        if self.is_blocked(a) or self.is_blocked(b):
            raise GenerationError("carve touches blocked cell")

        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay

        d_ab: Optional[Direction] = None
        for d, (ddx, ddy) in DIRS.items():
            if (dx, dy) == (ddx, ddy):
                d_ab = d
                break
        if d_ab is None:
            raise GenerationError("carve requires adjacent cells")

        self._set_wall_pair(a, d_ab, closed=False)

    def close_cell_fully(self, c: Cell) -> None:
        """
        Fully block a cell and close all neighbor-facing walls.

        Raises:
            MazeBoundsError: If c out of bounds.
        """
        if not self.in_bounds(c):
            raise MazeBoundsError(f"blocked cell out of bounds: {c}")
        self.blocked.add(c)
        self.cell_value[c] = ALL_CLOSED
        for d, n in self.neighbors(c):
            self._set_wall_one_side(n, OPP[d], True)

    # helpers / constraints
    def place_42(self) -> None:
        """
        Place the '42' pattern in the maze as blocked cells.

        Raises:
            TemplatePlacementError: If maze too small or overlaps ENTRY/EXIT.
        """
        place_42_helper(self)

    def check_3x3_open(self, max_open_edges: int = 8) -> None:
        """
        Enforce rule: no 3x3 region is too open.

        Raises:
            RuleViolationError: If rule is violated.
        """
        check_3x3_open_helper(self, max_open_edges=max_open_edges)

    def check_perfect(self) -> None:
        """
        Validate maze is perfect (tree property on reachable component).

        Raises:
            RuleViolationError: If not perfect.
        """
        check_perfect_helper(self)

    def to_hex_lines(self) -> list[str]:
        """Convert maze wall states to a list of hex-encoded row strings."""
        lines: list[str] = []
        for y in range(self.height):
            row: list[str] = []
            for x in range(self.width):
                v = self.cell_value[(x, y)] & 0xF
                row.append(format(v, "X"))
            lines.append("".join(row))
        return lines


# '42' template and helpers
def _make_42_cell(width: int, height: int) -> set[Cell]:
    """
    Generate the set of cells that draws a '42' pattern.

    Raises:
        TemplatePlacementError: If maze too small.
    """
    tpl_w, tpl_h = 7, 7
    if width < tpl_w + 2 or height < tpl_h + 2:
        raise TemplatePlacementError("Maze too small for a "
                                     "visible '42' pattern")

    ox = (width - tpl_w) // 2
    oy = (height - tpl_h) // 2
    cells: set[Cell] = set()

    # "4"
    for xx in range(ox + 1, ox + 3):
        cells.add((xx, oy + 0))
    for yy in range(oy + 1, oy + 4):
        cells.add((ox + 0, yy))
    for xx in range(ox + 1, ox + 4):
        cells.add((xx, oy + 3))
    for yy in range(oy + 1, oy + tpl_h):
        cells.add((ox + 2, yy))

    # "2"
    sx = ox + 4
    for xx in range(sx, sx + 3):
        cells.add((xx, oy + 0))
    for yy in range(oy + 1, oy + 3):
        cells.add((sx + 2, yy))
    for xx in range(sx, sx + 3):
        cells.add((xx, oy + 3))
    for yy in range(oy + 4, oy + 6):
        cells.add((sx, yy))
    for xx in range(sx - 1, sx + 3):
        cells.add((xx, oy + 6))

    return cells


def place_42_helper(maze: Maze) -> None:
    """
    Place the '42' template in a maze.

    Raises:
        TemplatePlacementError: If overlaps ENTRY/EXIT.
    """
    cells = _make_42_cell(maze.width, maze.height)
    if maze.entry in cells or maze.exit in cells:
        raise TemplatePlacementError("42 template overlaps ENTRY/EXIT")
    for c in cells:
        maze.close_cell_fully(c)


def check_3x3_open_helper(maze: Maze, max_open_edges: int = 8) -> None:
    """
    Check whether any 3x3 area has too many open internal edges.

    Raises:
        RuleViolationError: If any window violates the rule.
    """
    if maze.width < 3 or maze.height < 3:
        return

    for y0 in range(maze.height - 2):
        for x0 in range(maze.width - 2):
            open_edges = 0

            # horizontal internal edges
            for yy in range(y0, y0 + 3):
                for xx in range(x0, x0 + 2):
                    cell = (xx, yy)
                    if cell in maze.blocked or (xx + 1, yy) in maze.blocked:
                        continue
                    if not maze.is_wall_closed(cell, Direction.E):
                        open_edges += 1

            # vertical internal edges
            for xx in range(x0, x0 + 3):
                for yy in range(y0, y0 + 2):
                    cell = (xx, yy)
                    if cell in maze.blocked or (xx, yy + 1) in maze.blocked:
                        continue
                    if not maze.is_wall_closed(cell, Direction.S):
                        open_edges += 1

            if open_edges > max_open_edges:
                raise RuleViolationError(
                    f"3x3 open_area violation at top-left=({x0},{y0}) "
                    f"open_edges={open_edges}"
                )


def check_perfect_helper(maze: Maze) -> None:
    """
    Check that reachable component from ENTRY is a tree (no cycles) and
    includes EXIT.

    Raises:
        RuleViolationError: If perfect condition fails.
    """
    if maze.is_blocked(maze.entry) or maze.is_blocked(maze.exit):
        raise RuleViolationError("Perfect check failed: ENTRY/EXIT blocked")

    q = deque([maze.entry])
    seen: set[Cell] = {maze.entry}

    while q:
        cur = q.popleft()
        for d, nxt in maze.neighbors(cur):
            if nxt in seen or maze.is_blocked(nxt):
                continue
            if maze.is_wall_closed(cur, d):
                continue
            seen.add(nxt)
            q.append(nxt)

    if maze.exit not in seen:
        raise RuleViolationError("Perfect check failed: "
                                 "no path from ENTRY to EXIT")

    # count edges inside reachable component (undirected: count E and S)
    edges = 0
    for x, y in seen:
        c = (x, y)
        east = (x + 1, y)
        if east in seen and not maze.is_wall_closed(c, Direction.E):
            edges += 1
        south = (x, y + 1)
        if south in seen and not maze.is_wall_closed(c, Direction.S):
            edges += 1

    if edges != len(seen) - 1:
        raise RuleViolationError(
            "Perfect check failed: cycles detected "
            f"(reachable_nodes={len(seen)}, edges={edges})"
        )


# Solver
def solve_bfs(maze: Maze) -> list[Direction]:
    """
    Find the shortest path from entry to exit using BFS.

    Args:
        maze: Maze to solve.

    Returns:
        List of directions representing the shortest path.

    Raises:
        SolveError: If ENTRY/EXIT blocked or no valid path exists.
    """
    start = maze.entry
    goal = maze.exit

    if maze.is_blocked(start) or maze.is_blocked(goal):
        raise SolveError("ENTRY/EXIT cannot be blocked")

    q: Deque[Cell] = deque([start])
    prev: dict[Cell, tuple[Cell, Direction]] = {}
    seen: set[Cell] = {start}

    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for d, nxt in maze.neighbors(cur):
            if nxt in seen or maze.is_blocked(nxt):
                continue
            if maze.is_wall_closed(cur, d):
                continue
            seen.add(nxt)
            prev[nxt] = (cur, d)
            q.append(nxt)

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


# Generators
class MazeGenerator(ABC):
    """
    Abstract base class for maze generators.

    Subclasses implement generate() and use a deterministic RNG (seed).
    """

    def __init__(
        self,
        width: int,
        height: int,
        entry: Cell,
        exit: Cell,
        seed: int,
        blocked: Optional[set[Cell]] = None,
    ) -> None:
        """
        Initialize the generator.

        Args:
            width: Maze width.
            height: Maze height.
            entry: Entry cell.
            exit: Exit cell.
            seed: Random seed.
            blocked: Optional blocked cells that must remain closed.
        """
        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit
        self.seed = seed
        self.rng = random.Random(seed)
        self.blocked = blocked or set()

    @abstractmethod
    def generate(self) -> Maze:
        """Generate a maze and return it."""
        raise NotImplementedError


class _DSU:
    """Disjoint Set Union structure for Kruskal generation."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            self.parent[ra] = rb
        else:
            self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


class KruskalGenerator(MazeGenerator):
    """Maze generator using Kruskal's algorithm."""

    def generate(self) -> Maze:
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        def idx(c: Cell) -> int:
            x, y = c
            return y * maze.width + x

        edges: list[tuple[Cell, Cell]] = []
        for y in range(maze.height):
            for x in range(maze.width):
                c = (x, y)
                if maze.is_blocked(c):
                    continue
                if x + 1 < maze.width and not maze.is_blocked((x + 1, y)):
                    edges.append((c, (x + 1, y)))
                if y + 1 < maze.height and not maze.is_blocked((x, y + 1)):
                    edges.append((c, (x, y + 1)))

        self.rng.shuffle(edges)
        dsu = _DSU(maze.width * maze.height)

        for a, b in edges:
            if dsu.union(idx(a), idx(b)):
                maze.carve(a, b)

        return maze


class PrimGenerator(MazeGenerator):
    """Maze generator using Prim's algorithm."""

    def generate(self) -> Maze:
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        start = self._pick_start(maze)
        visited: set[Cell] = {start}
        frontier: list[tuple[Cell, Cell]] = []

        def add_frontier(c: Cell) -> None:
            for _, n in maze.neighbors(c):
                if n in visited or maze.is_blocked(n):
                    continue
                frontier.append((c, n))

        add_frontier(start)

        while frontier:
            a, b = self.rng.choice(frontier)
            frontier.remove((a, b))
            if b in visited or maze.is_blocked(b):
                continue
            maze.carve(a, b)
            visited.add(b)
            add_frontier(b)

        return maze

    def _pick_start(self, maze: Maze) -> Cell:
        if not maze.is_blocked(maze.entry):
            return maze.entry
        for y in range(maze.height):
            for x in range(maze.width):
                c = (x, y)
                if not maze.is_blocked(c):
                    return c
        raise GenerationError("All cells blocked")


class DFSGenerator(MazeGenerator):
    """Maze generator using Depth-First Search (DFS) backtracking."""

    def generate(self) -> Maze:
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        start = self._pick_start(maze)
        stack: list[Cell] = [start]
        visited: set[Cell] = {start}

        while stack:
            cur = stack[-1]
            candidates: list[Cell] = []
            for _, n in maze.neighbors(cur):
                if n in visited or maze.is_blocked(n):
                    continue
                candidates.append(n)

            if not candidates:
                stack.pop()
                continue

            nxt = self.rng.choice(candidates)
            maze.carve(cur, nxt)
            visited.add(nxt)
            stack.append(nxt)

        return maze

    def _pick_start(self, maze: Maze) -> Cell:
        if not maze.is_blocked(maze.entry):
            return maze.entry
        for y in range(maze.height):
            for x in range(maze.width):
                c = (x, y)
                if not maze.is_blocked(c):
                    return c
        raise GenerationError("All cells blocked")


__all__ = [
    "Cell",
    "Direction",
    "Maze",
    "MazeError",
    "ConfigError",
    "MazeSizeError",
    "MazeBoundsError",
    "GenerationError",
    "TemplatePlacementError",
    "RuleViolationError",
    "SolveError",
    "MazeGenerator",
    "PrimGenerator",
    "KruskalGenerator",
    "DFSGenerator",
    "solve_bfs",
]
