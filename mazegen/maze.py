from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional


Cell = tuple[int, int]


class MazeError(Exception):
    """Base class for all maze-related exceptions."""
    pass


class ConfigError(MazeError):
    """Raised when there is a configuration error."""
    pass


class MazeSizeError(MazeError):
    """Raised when maze size is invalid."""
    pass


class MazeBoundsError(MazeError):
    """Raised when maze bounds are violated."""
    pass


class GenerationError(MazeError):
    """Raised when an error occurs during maze generation."""
    pass


class TemplatePlacementError(MazeError):
    """Raised when template placement fails."""
    pass


class RuleViolationError(MazeError):
    """Raised when a rule violation occurs."""
    pass


class SolveError(MazeError):
    """Raised when solving the maze fails."""
    pass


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
    Direction.W: (-1, 0)
}

OPP: dict[Direction, Direction] = {
    Direction.N: Direction.S,
    Direction.S: Direction.N,
    Direction.E: Direction.W,
    Direction.W: Direction.E
}

# wall closed for each direction
WALL_MASK: dict[Direction, int] = {
    Direction.N: 1,   # 0001
    Direction.E: 2,   # 0010
    Direction.S: 4,   # 0100
    Direction.W: 8,   # 1000
}

ALL_CLOSED = 0xF   # 1111 = N/E/S/W closed


@dataclass
class Maze:
    """Represents a maze with specified width, height, entry, and exit."""
    width: int
    height: int
    entry: Cell
    exit: Cell

    def __post_init__(self) -> None:
        """
        Initializes the maze, ensuring valid size and bounds.
        Raises:
            MazeSizeError: If width or height is less than 2.
            MazeBoundsError: If entry or exit is out of bounds.
            ConfigError: If entry and exit are the same.
        """
        if self.width < 2 or self.height < 2:
            raise MazeSizeError("width/height must be >= 2")
        if not self.in_bounds(self.entry) or not self.in_bounds(self.exit):
            raise MazeBoundsError("ENTRY/EXIT is out of bounds")
        if self.entry == self.exit:
            raise ConfigError("ENTRY and EXIT cannot be the same")

        self.blocked: set[Cell] = set()

        # init: all walls closed (0xF)
        self.cell_value: dict[Cell, int] = {
            (x, y): ALL_CLOSED
            for y in range(self.height)
            for x in range(self.width)
        }

    def in_bounds(self, c: Cell) -> bool:
        """Checks if a cell is within maze bounds."""
        x, y = c
        return 0 <= x < self.width and 0 <= y < self.height

    def neighbors(self, c: Cell) -> Iterable[tuple[Direction, Cell]]:
        """Yields neighbors of a given cell with their direction."""
        x, y = c
        for d, (dx, dy) in DIRS.items():
            n: Cell = (x + dx, y + dy)
            if self.in_bounds(n):
                yield d, n

    def is_blocked(self, c: Cell) -> bool:
        """Returns True if the cell is blocked."""
        return c in self.blocked

    # check one direction in one cell is closed, using bitwise operation(&)
    def is_wall_closed(self, c: Cell, d: Direction) -> bool:
        """Checks if a specific wall of a cell is closed."""
        return (self.cell_value[c] & WALL_MASK[d]) != 0

    def _set_wall_one_side(self, c: Cell, d: Direction, closed: bool) -> None:
        """Sets the wall status (open/closed) for one side of a cell."""
        mask = WALL_MASK[d]
        if closed:
            self.cell_value[c] |= mask
        else:
            self.cell_value[c] &= ~mask

    def _set_wall_pair(self, a: Cell, d: Direction, closed: bool) -> None:
        """
        Sets the wall status for both cells (a and its neighbor) in a given
        direction.
        Raises:
            MazeBoundsError: If the cell is out of bounds.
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
        Carves a passage between two adjacent cells.
        Raises:
            MazeBoundsError: If either cell is out of bounds.
            GenerationError: If trying to carve through a blocked cell.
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

    def is_open(self, a: Cell, b: Cell) -> bool:
        """
        Checks if a passage exists between two adjacent cells.
        Returns:
            True if the passage exists, False otherwise.
        """
        if not self.in_bounds(a) or not self.in_bounds(b):
            return False
        if self.is_blocked(a) or self.is_blocked(b):
            return False

        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        for d, (ddx, ddy) in DIRS.items():
            if (dx, dy) == (ddx, ddy):
                return self.is_wall_closed(a, d) is False
        return False

    def place_42(self) -> None:
        """Places the special cell 42 in the maze."""
        from .utils import place_42_helper
        place_42_helper(self)

    def check_3x3_open(self, max_open_edges: int = 8) -> None:
        """Checks if the maze has sufficient open 3x3 regions."""
        from .utils import check_3x3_open_helper
        check_3x3_open_helper(self, max_open_edges=max_open_edges)

    def check_perfect(self) -> None:
        """Checks if the maze is perfect (i.e., no loops)."""
        from .utils import check_perfect_helper
        check_perfect_helper(self)

    def close_cell_fully(self, c: Cell) -> None:
        """
        Fully blocks a cell and updates all neighboring walls.
        Raises:
            MazeBoundsError: If the cell is out of bounds.
        """
        if not self.in_bounds(c):
            raise MazeBoundsError(f"blocked cell out of bounds: {c}")
        self.blocked.add(c)
        self.cell_value[c] = ALL_CLOSED
        for d, n in self.neighbors(c):
            self._set_wall_one_side(n, OPP[d], True)

    def to_hex_lines(self) -> list[str]:
        """Converts the maze's wall states to hexadecimal representation."""
        lines: list[str] = []
        for y in range(self.height):
            row: list[str] = []
            for x in range(self.width):
                v = self.cell_value[x, y] & 0xF
                row.append(format(v, "X"))
            lines.append("".join(row))
        return lines
