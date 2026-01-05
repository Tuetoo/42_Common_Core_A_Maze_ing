from dataclasses import dataclass
import time
import sys


# \x1b: (hex: ox1B, decimal: 27, ESC(Escape))
# in terminal: ESC+[+"Chars"=commands  ANSI Escape Sequences
# ESC[H:Cursor Home, ESC[2J: Erase Display(2): clear current screen
# ESC[3J: Erase Display(3): clear scrollback buffer
def clear_screen() -> None:
    """
    Clears the terminal screen by sending ANSI escape sequences.
    This function moves the cursor to the home position and clears the screen,
    as well as the scrollback buffer, in a terminal that supports ANSI escape
    sequences.
    """
    sys.stdout.write("\x1b[H\x1b[2J\x1b[3J")
    sys.stdout.flush()


@dataclass
class FPSTime:
    """
    A class to manage frames per second (FPS) timing.
    Attributes:
        fps (int): The target frames per second (default is 30).
        _last (float): The timestamp of the last frame, used for calculating
        frame rate.
    """
    fps: int = 30
    _last: float = 0.0

    def tick(self) -> None:
        now = time.time()
        if self._last == 0.0:
            self._last = now
            return
        frame = 1.0 / max(1, self.fps)
        dt = now - self._last
        if dt < frame:
            time.sleep(frame - dt)
        self._last = time.time()
