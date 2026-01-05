import math
import random
import sys
from dataclasses import dataclass
from typing import Iterable

from utils import FPSTime, clear_screen


def _ansi_rgb(r: int, g: int, b: int) -> str:
    """
    Build an ANSI escape sequence for RGB foreground color.

    Args:
        r: Red channel (0-255).
        g: Green channel (0-255).
        b: Blue channel (0-255).

    Returns:
        ANSI escape sequence that sets the foreground color.
    """
    return f"\x1b[38;2;{r};{g};{b}m"


def _ansi_reset() -> str:
    """
    Return the ANSI escape sequence that resets terminal formatting.

    Returns:
        ANSI reset escape sequence.
    """
    return "\x1b[0m"


def _hide_cursor() -> str:
    """
    Return the ANSI escape sequence that hides the terminal cursor.

    Returns:
        ANSI escape sequence to hide the cursor.
    """
    return "\x1b[?25l"


def _show_cursor() -> str:
    """
    Return the ANSI escape sequence that shows the terminal cursor.

    Returns:
        ANSI escape sequence to show the cursor.
    """
    return "\x1b[?25h"


def _home() -> str:
    """
    Return the ANSI escape sequence that moves the cursor to the top-left.

    Returns:
        ANSI escape sequence for cursor home.
    """
    return "\x1b[H"


def _lerp(a: float, b: float, t: float) -> float:
    """
    Linearly interpolate between two values.

    Args:
        a: Start value.
        b: End value.
        t: Interpolation factor (commonly in [0, 1]).

    Returns:
        Interpolated value between a and b.
    """
    return a + (b - a) * t


def _palette(t: float) -> tuple[int, int, int]:
    """
    Compute a cyclic neon-like RGB color for a given phase.

    Args:
        t: Phase parameter (typically treated modulo 1.0).

    Returns:
        RGB tuple (r, g, b) with each channel in [0, 255].
    """
    # neon-ish cyclic palette
    r = int(128 + 127 * math.sin(2 * math.pi * (t + 0.00)))
    g = int(128 + 127 * math.sin(2 * math.pi * (t + 0.33)))
    b = int(128 + 127 * math.sin(2 * math.pi * (t + 0.66)))
    return r, g, b


@dataclass
class Particle:
    """
    Represents a single particle used in the firework animation.
    """
    x: float
    y: float
    vx: float
    vy: float
    life: float
    life0: float
    hue: float


def firework_frames(
    width: int,
    height: int,
    *,
    seed: int | None = None,
    rockets: int = 10,
    fps: int = 30,
    seconds: float = 2.5,
) -> Iterable[str]:
    """
    Generate successive ASCII frames of a firework animation.

    Args:
        width: Frame width.
        height: Frame height.
        seed: Optional random seed.
        rockets: Number of rockets.
        fps: Frames per second.
        seconds: Duration of the animation.

    Returns:
        Iterable of rendered ASCII frames.
    """

    rng = random.Random(seed)

    chars = "·*✦✺✹✸+"
    tail_char = "·"

    total_frames = max(1, int(seconds * fps))

    centers: list[tuple[int, int]] = []
    for _ in range(rockets):
        cx = rng.randint(max(2, width // 4), max(3, (3 * width) // 4))
        cy = rng.randint(max(2, height // 5), max(3, height // 2))
        centers.append((cx, cy))

    rocket_xs = [rng.randint(2, max(3, width - 3)) for _ in range(rockets)]
    rocket_y0 = height - 2

    explode_at = max(3, int(total_frames * 0.30))
    particles: list[Particle] = []

    for f in range(total_frames):
        buf: dict[tuple[int, int], tuple[str, int, int, int]] = {}

        # rockets
        if f < explode_at:
            t = f / max(1, explode_at - 1)
            for i, (cx, cy) in enumerate(centers):
                x0 = rocket_xs[i]
                x = int(_lerp(x0, cx, t))
                y = int(_lerp(rocket_y0, cy, t))

                rr, gg, bb = _palette((i / max(1, rockets)) + 0.1 * t)
                buf[(x, y)] = ("▲", rr, gg, bb)

                for k in range(1, 6):
                    yt = y + k
                    if yt >= height:
                        break
                    fade = 1.0 - k / 6.0
                    buf[(x, yt)] = (tail_char, int(rr * fade),
                                    int(gg * fade), int(bb * fade))

        # spawn explosion
        if f == explode_at:
            for (cx, cy) in centers:
                base_hue = rng.random()

                n = int(rng.randint(60, 90) * 10)
                for j in range(n):
                    ang = (2 * math.pi) * (j / n)
                    speed = rng.uniform(0.8, 2.4)
                    life = rng.uniform(0.9, 1.5)
                    particles.append(
                        Particle(
                            x=float(cx),
                            y=float(cy),
                            vx=math.cos(ang) * speed,
                            vy=math.sin(ang) * speed,
                            life=life,
                            life0=life,
                            hue=(base_hue + j / n) % 1.0,
                        )
                    )

                for _ in range(180):
                    ang = rng.random() * 2 * math.pi
                    speed = rng.uniform(0.4, 1.2)
                    particles.append(
                        Particle(
                            x=float(cx),
                            y=float(cy),
                            vx=math.cos(ang) * speed,
                            vy=math.sin(ang) * speed,
                            life=rng.uniform(0.5, 1.0),
                            life0=1.0,
                            hue=base_hue,
                        )
                    )

        # update + draw particles
        new_particles: list[Particle] = []
        for p in particles:
            p.vy += 0.05
            p.vx *= 0.992
            p.vy *= 0.992

            p.x += p.vx
            p.y += p.vy
            p.life -= 1.0 / fps

            if p.life <= 0:
                continue

            x = int(round(p.x))
            y = int(round(p.y))
            if not (0 <= x < width and 0 <= y < height):
                continue

            age = 1.0 - (p.life / p.life0)
            r, g, b = _palette((p.hue + 0.15 * age) % 1.0)
            fade = max(0.0, 1.0 - age)
            r = int(r * fade)
            g = int(g * fade)
            b = int(b * fade)

            ch = chars[min(len(chars) - 1, int(age * (len(chars) - 1)))]
            buf[(x, y)] = (ch, r, g, b)

            new_particles.append(p)

        particles = new_particles

        # compose frame
        lines: list[str] = []
        for yy in range(height):
            row = []
            for xx in range(width):
                cell = buf.get((xx, yy))
                if cell is None:
                    row.append(" ")
                else:
                    ch, r, g, b = cell
                    row.append(_ansi_rgb(r, g, b) + ch + _ansi_reset())
            lines.append("".join(row))

        yield "\n".join(lines)


def play_fireworks(
    *,
    width: int = 80,
    height: int = 24,
    seed: int | None = None,
    rockets: int = 10,
    fps: int = 30,
    seconds: float = 5,
) -> None:
    """
    Play the firework animation in the terminal.

    Args:
        width: Display width.
        height: Display height.
        seed: Optional random seed.
        rockets: Number of rockets.
        fps: Frames per second.
        seconds: Duration of the animation.
    """

    timer = FPSTime(fps=fps)

    sys.stdout.write(_hide_cursor())
    sys.stdout.flush()
    clear_screen()
    try:
        for frame in firework_frames(width, height, seed=seed, rockets=rockets,
                                     fps=fps, seconds=seconds):
            sys.stdout.write(_home())
            sys.stdout.write(frame)
            sys.stdout.flush()
            timer.tick()
    finally:
        sys.stdout.write(_show_cursor())
        sys.stdout.write(_ansi_reset())
        sys.stdout.flush()
