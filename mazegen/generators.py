from typing import Optional
from abc import ABC, abstractmethod
import random
from .maze import Cell, Maze, GenerationError


class MazeGenerator(ABC):
    """
    Abstract base class for maze generators.
    Defines the common interface and properties for all generator algorithms.
    """
    def __init__(self, width: int, height: int, entry: Cell, exit: Cell,
                 seed: int, blocked: Optional[set[Cell]] = None) -> None:
        """
        Initializes the maze generator.
        Args:
            width (int): The width of the maze.
            height (int): The height of the maze.
            entry (Cell): The entry point of the maze.
            exit (Cell): The exit point of the maze.
            seed (int): The random seed for the generator.
            blocked (Optional[set[Cell]]): A set of blocked cells in the maze.
        """
        self.width: int = width
        self.height: int = height
        self.entry: Cell = entry
        self.exit: Cell = exit
        self.seed: int = seed
        self.rng = random.Random(seed)
        self.blocked = blocked or set()

    @abstractmethod
    def generate(self) -> Maze:
        """
        Abstract method to generate a maze.
        Returns:
            Maze: The generated maze.
        """
        pass


# Disjoint Set Union (DSU): 1. check whether two elements already connected
# 2. merge two disconnected sets into one 3. prevent forming cycles
class _DSU:
    """
    Disjoint Set Union (DSU) data structure for efficient union-find
    operations.
    Used to check whether two cells are in the same set and to merge sets
    while avoiding cycles.
    """
    def __init__(self, n: int) -> None:
        """
        Initializes the DSU structure.
        Args:
            n (int): The number of elements (cells) to manage.
        """
        self.parent = list(range(n))
        # self.rank = [0,0,0,0,0]
        self.rank = [0] * n

    def find(self, x: int) -> int:
        """
        Find the representative (root) of the set containing x.
        Args:
            x (int): The index of the element.
        Returns:
            int: The root of the set containing x.
        """
        while self.parent[x] != x:
            # path compression from x->parent->grandparent->root to x->root
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """
        Unites the sets containing a and b.
        Args:
            a (int): The first element.
            b (int): The second element.
        Returns:
            bool: True if the sets were merged, False if they were already
            in the same set.
        """
        ra = self.find(a)
        rb = self.find(b)
        if ra == rb:
            return False
        # union by rank
        if self.rank[ra] < self.rank[rb]:
            self.parent[ra] = rb
        else:
            self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


class KruskalGenerator(MazeGenerator):
    """
    Maze generator using Kruskal's algorithm.
    This algorithm generates a maze by connecting adjacent cells in a random
    order, ensuring that no cycles are formed using the DSU structure.
    """
    def generate(self) -> Maze:
        """
        Generates a maze using Kruskal's algorithm.
        Returns:
            Maze: The generated maze.
        """
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        # index the 2D cell(x, y) to 1D interger
        def idx(c: Cell) -> int:
            x, y = c
            return y * maze.width + x

        # all the walls between two adjacent cells in maze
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
    """
    Maze generator using Prim's algorithm.
    This algorithm generates a maze by starting from an initial cell and
    adding neighboring cells to a frontier, carving passages between them
    until all cells are visited.
    """
    def generate(self) -> Maze:
        """
        Generates a maze using Prim's algorithm.
        Returns:
            Maze: The generated maze.
        """
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        start = self._pick_start(maze)
        visited: set[Cell] = {start}
        # wall between two adjacent cells
        frontier: list[tuple[Cell, Cell]] = []

        def add_frontier(c: Cell) -> None:
            """Adds neighboring cells to the frontier."""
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
        """
        Picks a starting cell for the maze generation.
        Args:
            maze (Maze): The maze to generate the start point.
        Returns:
            Cell: The start cell.
        Raises:
            GenerationError: If no valid start cell is found (all cells are
            blocked).
        """
        if not maze.is_blocked(maze.entry):
            return maze.entry
        for y in range(maze.height):
            for x in range(maze.width):
                c = (x, y)
                if not maze.is_blocked(c):
                    return c
        raise GenerationError("All cells blocked")


class DFSGenerator(MazeGenerator):
    """
    Maze generator using Depth-First Search (DFS) algorithm.
    This algorithm generates a maze by starting from an initial cell and
    exploring the maze by backtracking when there are no more unvisited
    neighbors.
    """
    def generate(self) -> Maze:
        """
        Generates a maze using Depth-First Search (DFS) algorithm.
        Returns:
            Maze: The generated maze.
        """
        maze = Maze(self.width, self.height, self.entry, self.exit)
        for c in self.blocked:
            maze.close_cell_fully(c)

        start = self._pick_start(maze)
        # LIFO for stack, so it is list
        stack: list[Cell] = [start]
        visited: set[Cell] = {start}
        while stack:
            # stack[-1]:top element of the slack, the last entry element
            cur = stack[-1]
            candidates: list[Cell] = []
            for _, n in maze.neighbors(cur):
                if n in visited or maze.is_blocked(n):
                    continue
                candidates.append(n)
            if not candidates:
                stack.pop()
                continue
            next = self.rng.choice(candidates)
            maze.carve(cur, next)
            visited.add(next)
            stack.append(next)
        return maze

    def _pick_start(self, maze: Maze) -> Cell:
        """
        Picks a starting cell for the maze generation.
        Args:
            maze (Maze): The maze to generate the start point.
        Returns:
            Cell: The start cell.
        Raises:
            GenerationError: If no valid start cell is found (all cells are
            blocked).
        """
        if not maze.is_blocked(maze.entry):
            return maze.entry
        for y in range(maze.height):
            for x in range(maze.width):
                c = (x, y)
                if not maze.is_blocked(c):
                    return c
        raise GenerationError("All cells blocked")
