from typing import Sequence
from mazegen import Maze, Direction, MazeError


def path_to_string(path: Sequence[Direction]) -> str:
    """
    Convert a path of directions into a string.

    Args:
        path: Sequence of directions.

    Returns:
        String representation using N/E/S/W letters.
    """

    return "".join(d.value for d in path)


def write_output_file(filename: str, maze: Maze,
                      path: Sequence[Direction]) -> None:
    """
    Write the maze and solution path to the output file.

    Args:
        filename: Output file path.
        maze: Maze to serialize.
        path: Shortest path from entry to exit.

    Raises:
        MazeError: If the file cannot be written.
    """

    try:
        with open(filename, "w", encoding="utf-8") as f:
            for line in maze.to_hex_lines():
                f.write(line + "\n")
            f.write("\n")
            f.write(f"{maze.entry[0]},{maze.entry[1]}\n")
            f.write(f"{maze.exit[0]},{maze.exit[1]}\n")
            f.write(path_to_string(path) + "\n")
    except OSError as err:
        raise MazeError(f"Connot write output file: {filename}") from err
