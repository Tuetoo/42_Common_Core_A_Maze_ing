from dataclasses import dataclass
from typing import Sequence, Type
from mazegen import (Maze, MazeError, GenerationError, RuleViolationError,
                     TemplatePlacementError, MazeGenerator, KruskalGenerator,
                     PrimGenerator, DFSGenerator, Direction)
from solver import MazeSolver
from io_format import write_output_file

Cell = tuple[int, int]


@dataclass
class RoundResult:
    """
    A class to store the result of a round in the maze generation process.
    Attributes:
        round_id (int): The identifier for the round.
        generator (str): The name of the generator used for this round.
        maze (Maze | None): The generated maze, or None if generation failed.
        path (list[Direction]): The path solved in the maze.
        last_error (str | None): The last error message encountered during
        generation, or None if successful.
    """
    round_id: int
    generator: str
    maze: Maze | None
    path: list[Direction]
    last_error: str | None


class MazeManager:
    """
    A class to manage the maze generation process, including generating and
    solving mazes.
    Attributes:
        width (int): The width of the maze.
        height (int): The height of the maze.
        entry (Cell): The entry point of the maze.
        exit (Cell): The exit point of the maze.
        seed (int): The seed for random number generation.
        solver (MazeSolver): The solver used to find paths through the maze.
        results (list[RoundResult]): The results of the maze generation rounds.
    """

    def __init__(self, width: int, height: int, entry: Cell, exit: Cell,
                 seed: int):
        """
        Initializes the MazeManager instance.
        Args:
            width (int): The width of the maze.
            height (int): The height of the maze.
            entry (Cell): The entry point of the maze.
            exit (Cell): The exit point of the maze.
            seed (int): The seed for random number generation.
        """
        self.width: int = width
        self.height: int = height
        self.entry: Cell = entry
        self.exit: Cell = exit
        self.seed: int = seed
        self.solver = MazeSolver()
        self.results: list[RoundResult] = []

    def _gen_class_for_round(self, round_id: int) -> Type[MazeGenerator]:
        """
        Returns the appropriate maze generator class based on the round ID.
        Args:
            round_id (int): The ID of the current round.
        Returns:
            Type[MazeGenerator]: The generator class for the round.
        """
        if round_id == 1:
            return KruskalGenerator
        if round_id == 2:
            return PrimGenerator
        return DFSGenerator

    def run_pipeline(self, *, output_file: str, perfect: bool,
                     rounds: Sequence[int] = (1, 2, 3)) -> list[RoundResult]:
        """
        Run the maze generation pipeline for the specified rounds.
        Args:
            output_file: Output file to write the maze and path.
            perfect: Whether to enforce the perfect-maze constraint.
            rounds: Rounds to run (default: 1, 2, 3).
        Returns:
            A list of RoundResult objects, one per round.
        Raises:
            MazeError: If a fatal maze error occurs.
        """
        self.results.clear()

        for r in rounds:
            Gen = self._gen_class_for_round(r)
            last_err: str | None = None
            maze: Maze | None = None
            path: list[Direction] = []

            try:
                # Base maze for placing the 42 pattern
                temp = Maze(self.width, self.height, self.entry, self.exit)
                try:
                    temp.place_42()
                except TemplatePlacementError as e:
                    last_err = f"Round {r}: {e}"

                blocked = set(temp.blocked)
                gen = Gen(self.width, self.height, self.entry, self.exit,
                          self.seed, blocked=blocked)
                maze = gen.generate()

                for c in blocked:
                    maze.close_cell_fully(c)

                maze.check_3x3_open(max_open_edges=8)

                if perfect:
                    maze.check_perfect()

                path = self.solver.solve_bfs(maze)
                write_output_file(output_file, maze, path)

            except (RuleViolationError, GenerationError) as e:
                last_err = str(e)
                maze = None
                path = []

            except MazeError:
                # Fatal error: re-raise
                raise

            self.results.append(
                RoundResult(round_id=r, generator=Gen.__name__, maze=maze,
                            path=path, last_error=last_err)
            )

        return self.results
