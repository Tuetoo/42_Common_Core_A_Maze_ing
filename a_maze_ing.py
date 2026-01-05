import sys
import time

from mazegen import MazeError, ConfigError
from pipeline import MazeManager, RoundResult
from view_ascii import AsciiApp
from utils import clear_screen

Cell = tuple[int, int]


def _parse_bool(v: str) -> bool:
    """
    Convert a string to a boolean.
    Args:
        v: Input string.
    Returns:
        True or False.
    Raises:
        ConfigError: If the string cannot be parsed as boolean.
    """
    s = v.strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    raise ConfigError(f"Invalid boolean: {v}")


def _parse_cell(v: str) -> Cell:
    """
    Parse a coordinate string "x,y" into a tuple.
    Args:
        v: Coordinate string.
    Returns:
        Tuple of integers (x, y).
    Raises:
        ConfigError: If the format is invalid.
    """
    parts = [p.strip() for p in v.split(",")]
    if len(parts) != 2:
        raise ConfigError(f"Invalid coordinate: {v}")
    return int(parts[0]), int(parts[1])


def load_config(path: str) -> dict[str, str]:
    """
    Load key=value pairs from a config file.
    Args:
        path: Path to the configuration file.
    Returns:
        Dictionary mapping keys to values.
    Raises:
        ConfigError: If a line is malformed.
    """
    data: dict[str, str] = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ConfigError(f"Bad config line (missing '='): {line}")
            k, v = line.split("=", 1)
            data[k.strip().upper()] = v.strip()
    return data


def validate_config(cfg: dict[str, str]) -> tuple[int, int, Cell, Cell, str,
                                                  bool, int, list[int]]:
    """
    Validate the configuration dictionary and extract parameters.
    Args:
        cfg: Dictionary of config keys and values.
    Returns:
        width, height, entry, exit, output_file, perfect, seed, rounds.
    Raises:
        ConfigError: If required keys are missing or invalid.
    """
    required_keys = ("WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE",
                     "PERFECT")
    for key in required_keys:
        if key not in cfg:
            raise ConfigError(f"Missing mandatory key: {key}")

    width = int(cfg["WIDTH"])
    height = int(cfg["HEIGHT"])
    entry = _parse_cell(cfg["ENTRY"])
    exit = _parse_cell(cfg["EXIT"])
    output_file = cfg["OUTPUT_FILE"]
    perfect = _parse_bool(cfg["PERFECT"])
    if not perfect:
        raise ConfigError("This algorithm can only generate perfect mazes."
                          "'PERFECT' must be True.")

    seed = int(cfg.get("SEED", str(int(time.time()))))

    round_v = cfg.get("ROUND", "ALL").upper()
    if round_v == "ALL":
        rounds = [1, 2, 3]
    elif round_v in ("1", "2", "3"):
        rounds = [int(round_v)]
    else:
        raise ConfigError("ROUND must be ALL/1/2/3")

    return width, height, entry, exit, output_file, perfect, seed, rounds


def draw_maze(r: RoundResult, seed: int, app: AsciiApp) -> None:
    """
    Render a maze round in the terminal.
    Args:
        r: RoundResult object.
        seed: Random seed used.
        app: AsciiApp instance for rendering.
    """
    clear_screen()
    sys.stdout.write(f"Round {r.round_id} | {r.generator} | seed={seed}\n\n")

    if r.last_error:
        sys.stdout.write(f"[WARN] {r.last_error}\n")

    if r.maze is None:
        sys.stdout.write("Maze generation failed.\n")
        if r.last_error:
            sys.stdout.write(f"Last error: {r.last_error}\n")
    else:
        sys.stdout.write(app.render(r.maze, r.path))

    sys.stdout.write("\n\nCommands: [n] next round [p] path solver [c] color "
                     "[q] quit\n")

    if app.show_path:
        sys.stdout.write("\n" + app.show_banner(r.round_id) + "\n")

    sys.stdout.flush()


def main() -> int:
    """
    Main program execution.
    Loads the config, generates mazes, and starts the ASCII interface.
    Returns:
        Exit code: 0 if success, 1 if error.
    """
    if len(sys.argv) != 2:
        print("Usage: python3 a_maze_ing.py config.txt", file=sys.stderr)
        return 1

    try:
        cfg = load_config(sys.argv[1])
        (width, height, entry, exit, output_file, perfect, seed,
         rounds) = validate_config(cfg)

        manager = MazeManager(width, height, entry, exit, seed)
        results = manager.run_pipeline(output_file=output_file,
                                       perfect=perfect, rounds=rounds)

        app = AsciiApp()
        idx = 0
        draw_maze(results[idx], seed, app)

        while True:
            cmd = input("> ").strip().lower()
            if cmd == "q":
                clear_screen()
                sys.exit(0)

            if cmd in ("n", ""):
                idx = (idx + 1) % len(results)
                app.reset_path()
                draw_maze(results[idx], seed, app)
                continue

            if cmd == "p":
                was_showing = app.show_path
                app.toggle_path()
                draw_maze(results[idx], seed, app)
                r = results[idx]
                just_turned_on = (not was_showing) and app.show_path
                if just_turned_on and r.round_id == 3:
                    time.sleep(1)
                    app.celebrate_last_round(seed=seed)
                    draw_maze(r, seed, app)
                continue

            if cmd == "c":
                app.next_color()
                draw_maze(results[idx], seed, app)
                continue

        return 0

    except MazeError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    except ConfigError as err:
        print(f"Config Error: {err}", file=sys.stderr)
        return 1
    except Exception as err:
        print(f"Unexpected error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
