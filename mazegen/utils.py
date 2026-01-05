from .maze import (Cell, Maze, TemplatePlacementError, RuleViolationError,
                   Direction)
from collections import deque


def _make_42_cell(width: int, height: int) -> set[Cell]:
    """
    Generates a '42' pattern as a set of cells to place in the maze.
    Args:
        width (int): The width of the maze.
        height (int): The height of the maze.
    Returns:
        set[Cell]: A set of cells representing the '42' pattern.
    Raises:
        TemplatePlacementError: If the maze is too small to place
        the '42' pattern.
    """
    tpl_w, tpl_h = 7, 7
    if width < tpl_w + 2 or height < tpl_h + 2:
        raise TemplatePlacementError("Maze too small for a visible '42' "
                                     "pattern")
    # the start point of template (ox, oy)
    ox = (width - tpl_w) // 2
    oy = (height - tpl_h) // 2
    cells: set[Cell] = set()

    """
        0 1 2 3 4 5 6
    0   . # # . # # #
    1   # . # . . . #
    2   # . # . . . #
    3   # # # # # # #
    4   . . # . # . .
    5   . . # . # . .
    6   . . # # # # # """

    # "4"
    # top horizontal: column 1/2 in row 0
    for xx in range(ox + 1, ox + 3):
        cells.add((xx, oy + 0))
    # left vertial line, from row 0 to row 3
    for yy in range(oy + 1, oy + 4):
        cells.add((ox + 0, yy))
    # middle horizontal: columns 1-3 in row 3
    for xx in range(ox + 1, ox + 4):
        cells.add((xx, oy + 3))
    # right vertical: fill line row 1-6
    for yy in range(oy + 1, oy + tpl_h):
        cells.add((ox + 2, yy))

    # "2"
    sx = ox + 4
    # top horizontal: column 4-6, row 0
    for xx in range(sx, sx + 3):
        cells.add((xx, oy + 0))
    # right vertical line: column 6, row1/2
    for yy in range(oy + 1, oy + 3):
        cells.add((sx + 2, yy))
    # middle horizontal: column 4-6, row 3
    for xx in range(sx, sx + 3):
        cells.add((xx, oy + 3))
    # left vertical line: column 4, row4/5
    for yy in range(oy + 4, oy + 6):
        cells.add((sx, yy))
    # bottom horizontal: column 3-6, row 6
    for xx in range(sx - 1, sx + 3):
        cells.add((xx, oy + 6))
    return cells


def place_42_helper(maze: Maze) -> None:
    """
    Places the '42' pattern in the maze, blocking the necessary cells.
    Args:
        maze (Maze): The maze in which to place the '42' pattern.
    Raises:
        TemplatePlacementError: If the '42' pattern overlaps with the entry or
        exit.
    """
    cells = _make_42_cell(maze.width, maze.height)
    if maze.entry in cells or maze.exit in cells:
        raise TemplatePlacementError("42 template overlaps ENTRY/EXIT")
    for c in cells:
        maze.close_cell_fully(c)


def check_3x3_open_helper(maze: Maze, max_open_edges: int = 8) -> None:
    """
    Checks if any 3x3 area in the maze has more than the allowed number of
    open edges.
    Args:
        maze (Maze): The maze to check.
        max_open_edges (int): The maximum number of allowed open edges in a
        3x3 area.
    Raises:
        RuleViolationError: If any 3x3 area violates the open edge rule.
    """
    if maze.width < 3 or maze.height < 3:
        return
    for y0 in range(maze.height - 2):
        for x0 in range(maze.width - 2):
            open_edges = 0
            # horizonal internal edges
            for yy in range(y0, y0 + 3):
                for xx in range(x0, x0 + 2):
                    cell = (xx, yy)
                    if not maze.is_wall_closed(cell, Direction.E):
                        open_edges += 1
            # vertical internal edges
            for xx in range(x0, x0 + 3):
                for yy in range(y0, y0 + 2):
                    cell = (xx, yy)
                    if not maze.is_wall_closed(cell, Direction.S):
                        open_edges += 1
            if open_edges > max_open_edges:
                raise RuleViolationError("3x3 open_area violation at top-left="
                                         f"({x0},{y0}) open_edges="
                                         f"{open_edges}")


def check_perfect_helper(maze: Maze) -> None:
    """
    Checks if the maze is perfect (i.e., there is exactly one path from entry
    to exit, no cycles).
    Args:
        maze (Maze): The maze to check.
    Raises:
        RuleViolationError: If the maze is not perfect.
    """
    if maze.is_blocked(maze.entry) or maze.is_blocked(maze.exit):
        raise RuleViolationError("Perfect check failed: ENTRY/EXIT blocked")

    # collect reachable cells from entry
    q = deque([maze.entry])
    seen: set[Cell] = {maze.entry}
    while q:
        cur = q.popleft()
        for d, next in maze.neighbors(cur):
            if next in seen or maze.is_blocked(next):
                continue
            if maze.is_wall_closed(cur, d):
                continue
            seen.add(next)
            q.append(next)
    if maze.exit not in seen:
        raise RuleViolationError("Perfect check failed: no path from ENTRY "
                                 "to EXIT")

    # 2) count edges inside this reachable component
    edges = 0
    for (x, y) in seen:
        c = (x, y)
        east = (x + 1, y)
        if east in seen and not maze.is_wall_closed(c, Direction.E):
            edges += 1
        south = (x, y + 1)
        if south in seen and not maze.is_wall_closed(c, Direction.S):
            edges += 1

    # 3) tree check: if edges<nodes-1, not connected, if edges>nodes-1, cycle
    if edges != len(seen) - 1:
        raise RuleViolationError("Perfect check failed: cycles detected "
                                 f"(reachable_nodes={len(seen)}, "
                                 f"edges={edges})")
