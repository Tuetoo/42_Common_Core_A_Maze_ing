from dataclasses import dataclass, field
from typing import Optional, Sequence
from mazegen import Maze, Direction
import math
import random

Cell = tuple[int, int]
ANSI_COLORS = ["37", "36", "33", "35", "32", "31"]


@dataclass
class AsciiApp:
    """
    ASCII-based UI for rendering the maze with neon colors and effects.

    Responsibilities:
    - Rendering walls, entry/exit, blocked cells, and the solution path.
    - Toggling path visibility.
    - Cycling wall colors and applying animated neon effects.
    - Triggering a celebration animation for the final round.
    """

    wall_color_idx: int = 0
    show_path: bool = False
    neon_frame: int = 0
    neon_speed: float = 0.18
    streak_speed: float = 1.6
    streak_prob: float = 0.06
    streaks: list[tuple[float, int, float, int]] = field(default_factory=list)

    RESET = "\033[0m"

    def toggle_path(self) -> None:
        """Toggle whether the solution path is displayed."""
        self.show_path = not self.show_path

    def reset_path(self) -> None:
        """Reset path display state to hidden."""
        self.show_path = False

    def next_color(self) -> None:
        """Cycle to the next wall color palette entry."""
        self.wall_color_idx = (self.wall_color_idx + 1) % len(ANSI_COLORS)

    def _move_cell(self, cell: Cell, direction: Direction) -> Cell:
        """Return a cell moved one step in the given direction."""
        dx, dy = {
            Direction.N: (0, -1),
            Direction.S: (0, 1),
            Direction.E: (1, 0),
            Direction.W: (-1, 0),
        }[direction]
        return (cell[0] + dx, cell[1] + dy)

    def _colorize_char(self, ch: str, h: float, v: float,
                       bold: bool = False) -> str:
        """HSV(Hue, Saturation, Value/Brightness) -> RGB(Red, Green, Blue)
        -> ANSI foreground color"""
        i = int(h * 6.0)
        f = h * 6.0 - i
        s = 1.0
        p = v * (1.0 - s)
        q = v * (1.0 - f * s)
        t = v * (1.0 - (1.0 - f) * s)
        i %= 6
        if i == 0:
            r, g, b = v, t, p
        elif i == 1:
            r, g, b = q, v, p
        elif i == 2:
            r, g, b = p, v, t
        elif i == 3:
            r, g, b = p, q, v
        elif i == 4:
            r, g, b = t, p, v
        else:
            r, g, b = v, p, q
        r, g, b = int(r * 255), int(g * 255), int(b * 255)
        # \033[1m -> bold
        prefix = "\033[1m" if bold else ""
        return f"{prefix}\033[38;2;{r};{g};{b}m{ch}{self.RESET}"

    def _streak_boost(self, x: int, y: int) -> float:
        """Compute brightness boost for a character due to streak"""
        boost = 0.0
        for sx, sy, _vx, _life in self.streaks:
            if y != sy:
                continue
            d = abs(x - sx)
            if d < 6.0:
                core = max(0.0, 1.0 - d / 2.0)
                tail = max(0.0, 1.0 - d / 6.0) * 0.35
                boost = max(boost, core + tail)
        return boost

    def _maybe_spawn_streak(self, width_chars: int) -> None:
        """Randomly spawn a moving highlight streak"""
        if random.random() < self.streak_prob:
            y0 = random.choice([0, 2, 4, 6, 8])
            x0 = random.uniform(0, max(1, width_chars - 1))
            vx = random.uniform(self.streak_speed * 0.7,
                                self.streak_speed * 1.3)
            life = random.randint(10, 22)
            self.streaks.append((x0, y0, vx, life))

    def _advance_streaks(self, width_chars: int) -> None:
        """Update streak positions and lifetimes"""
        new_list: list[tuple[float, int, float, int]] = []
        for x0, y0, vx, life in self.streaks:
            x0 += vx
            life -= 1
            if life > 0 and x0 < width_chars + 6:
                new_list.append((x0, y0, vx, life))
        self.streaks = new_list

    def _neonize_multiline(self, text: str) -> str:
        """Apply neon gradient effect to multi-line ASCII text"""
        lines = text.strip("\n").splitlines()
        out: list[str] = []
        t = self.neon_frame * 0.03
        for i, line in enumerate(lines):
            h = (t + i * 0.10) % 1.0
            out.append(self._colorize_char(line, h, 1.0, bold=True))
        return "\n".join(out)

    def _neonize_line(self, line: str, y: int) -> str:
        """Apply animated neon coloring to single line of maze ASCII output"""
        t = self.neon_frame * self.neon_speed
        out_chars: list[str] = []
        for x, ch in enumerate(line):
            if ch in "+─│":
                h = (0.015 * x + 0.045 * y + t) % 1.0
                shimmer = 0.20 * (1.0 + math.sin(0.18 * x + 0.9 * t + 0.4 * y))
                v = min(1.0, 0.70 + shimmer + 0.85 * self._streak_boost(x, y))
                out_chars.append(self._colorize_char(ch, h, v))
            else:
                out_chars.append(ch)
        return "".join(out_chars)

    def _render_cell_row(self, maze: Maze, y: int, path_cells:
                         set[Cell]) -> tuple[str, str]:
        """
        Render a maze row (row1: vertical, row2: horizontal) as strings.
        Returns (row1_str, row2_str)
        """
        row1 = ["│"]
        row2 = ["+"]
        for x in range(maze.width):
            c = (x, y)
            if maze.is_blocked(c):
                ch = "><"
            elif c == maze.entry:
                ch = "EN"
            elif c == maze.exit:
                ch = "EX"
            elif c in path_cells:
                ch = "42"
            else:
                ch = "  "
            row1.append(ch)
            row1.append("│" if x < maze.width - 1 and maze.is_wall_closed(
                c, Direction.E) else " ")
            row2.append("──" if maze.is_wall_closed(c, Direction.S) else "  ")
            row2.append("+")
        row1.append("│")
        return "".join(row1), "".join(row2)

    def render(self, maze: Maze, path: Optional[Sequence[Direction]]
               = None) -> str:
        """Render the maze as a colored ASCII representation"""
        self.neon_frame += 1

        path_cells = set()
        if self.show_path and path:
            cur = maze.entry
            path_cells.add(cur)
            for d in path:
                cur = self._move_cell(cur, d)
                path_cells.add(cur)

        out: list[str] = ["+" + "──+" * maze.width]
        for y in range(maze.height):
            row1, row2 = self._render_cell_row(maze, y, path_cells)
            out.append(row1)
            out.append(row2)

        width_chars = max(len(line) for line in out) if out else 0
        self._maybe_spawn_streak(width_chars)
        self._advance_streaks(width_chars)

        return "\n".join(self._neonize_line(line, yi) for yi, line
                         in enumerate(out))

    def show_banner(self, round_id: int) -> str:
        """Build and return a round-completion banner with neon styling"""
        if round_id == 3:
            banner = r"""
        ╔══════════════════════════════════════╗
        ║    Congrats! You PASS This Round!    ║
        ║     A-Maze-ing, Welcome to 2026      ║
        ╚══════════════════════════════════════╝
    """
        else:
            banner = r"""
        ╔══════════════════════════════════════╗
        ║   Congrats! You PASS This Round!     ║
        ╚══════════════════════════════════════╝
    """
        return self._neonize_multiline(banner)

    def celebrate_last_round(self, seed: int | None = None) -> None:
        """Display a firework animation for the final round"""
        from fireworks_ascii import play_fireworks
        play_fireworks(seed=seed, width=80, height=45,
                       rockets=10, fps=30, seconds=2.5)
