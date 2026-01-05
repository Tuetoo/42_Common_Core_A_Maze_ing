"""
Maze package initialization.
This module exposes the main classes, exceptions, and generators
used for maze creation, manipulation, and solving.
Available symbols:
- Maze-related classes: Maze, Cell, Direction
- Exceptions: MazeError, ConfigError, MazeSizeError, MazeBoundsError,
  GenerationError, TemplatePlacementError, RuleViolationError, SolveError
- Maze generators: MazeGenerator, DFSGenerator, PrimGenerator, KruskalGenerator
"""
from .maze import (Maze, Cell, Direction, MazeError, ConfigError,
                   MazeSizeError, MazeBoundsError, GenerationError,
                   TemplatePlacementError, RuleViolationError, SolveError)
from .generators import (MazeGenerator, DFSGenerator, PrimGenerator,
                         KruskalGenerator)


__all__ = [
    "Maze", "Cell", "Direction", "MazeError", "ConfigError", "MazeSizeError",
    "MazeBoundsError", "GenerationError", "TemplatePlacementError",
    "RuleViolationError", "SolveError", "MazeGenerator", "DFSGenerator",
    "PrimGenerator", "KruskalGenerator"
]
