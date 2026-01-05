*This project has been created as part of the 42 curriculum by yi-yang, jiezhang.*

# A-Maze-ing

## Description

**A-Maze-ing** is a Python project that generates random mazes, validates structural
constraints, solves the maze, and displays the result using an interactive
ASCII-based terminal interface.

The project supports multiple maze generation algorithms, optional validation of
the **perfect maze** property (unique path between entry and exit), automatic
placement of a visible `42` pattern, and a shortest-path solver based on BFS.

In addition to the main program, this repository provides a **reusable maze
generation module** (`mazegen.py`) that can be packaged and installed independently,
as required by **Chapter VI – Code Reusability**.


## Features

* Maze generation algorithms:

  * Prim’s algorithm
  * Kruskal’s algorithm (Union-Find / DSU)
  * Depth-First Search (DFS) backtracking
* Deterministic generation using a random seed
* Optional perfect maze validation
* Automatic placement of a `42` pattern as blocked cells
* Rule validation (e.g. 3×3 open-area constraint)
* BFS shortest-path solver
* Interactive ASCII renderer with:

  * Round switching
  * Path show/hide
  * Color cycling
  * Final celebration animation


## Instructions

### How to Run the Program

### Using the Makefile

```bash
make run
```

### Running directly

```bash
python3 a_maze_ing.py config.txt
```

### Controls in the terminal UI

* `n` or `Enter` — next round
* `p` — toggle solution path display
* `c` — cycle wall colors
* `q` — quit the program


## Configuration File (`config.txt`)

The program is configured using a text file with one `KEY=VALUE` pair per line.
Empty lines and lines starting with `#` are ignored.

### Mandatory keys

```txt
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=output_maze.txt
PERFECT=True
```

### Optional keys

```txt
SEED=42
ROUND=ALL
```

* `SEED` ensures deterministic maze generation
* `ROUND` selects which generation round(s) to execute:

  * `ALL` → run all generators
  * `1` → Prim
  * `2` → Kruskal
  * `3` → DFS


## Output File

The maze is written to `OUTPUT_FILE` using a hexadecimal encoding:
each cell is represented by a single hex digit describing which walls are closed
(North, East, South, West).

After the grid, the file also contains:

1. Entry coordinates
2. Exit coordinates
3. The solution path using directions `N E S W`

The output file is generated at runtime and should not be committed.


## Project Structure

```text
A_MAZE_ING/
├── a_maze_ing.py
├── config.txt
├── Makefile
├── pipeline.py
├── solver.py
├── view_ascii.py
├── fireworks_ascii.py
├── io_format.py
├── utils.py
├── README.md
├── pyproject.toml
├── mazegen.py                  # Chapter VI: reusable module (single file)
├── mazegen/                    # internal package used by main program
│   ├── generators.py
│   ├── maze.py
│   ├── utils.py
│   └── __init__.py 
└── (build/runtime artifacts not committed)
```


## Code Reusability

### Reusable Module

The reusable maze generator is provided as a **single Python file**:

```text
mazegen.py
```

This module is independent from the main program and exposes the maze generation
logic in a form suitable for reuse in future projects.

It provides:

* `Maze`
* `Direction`
* `MazeGenerator` (abstract base class)
* `PrimGenerator`
* `KruskalGenerator`
* `DFSGenerator`
* `solve_bfs(maze)` — shortest-path solver


### Basic Usage Example

```python
from mazegen import PrimGenerator, solve_bfs

gen = PrimGenerator(
    width=21,
    height=21,
    entry=(0, 0),
    exit=(20, 20),
    seed=42,
)

maze = gen.generate()
path = solve_bfs(maze)

print("Maze (hex rows):", maze.to_hex_lines())
print("Path length:", len(path))
```


### Custom Parameters

* `width`, `height` — maze size
* `entry`, `exit` — entry and exit cells `(x, y)`
* `seed` — deterministic random seed
* `blocked` — optional set of cells kept closed during generation

Different generation strategies can be selected by instantiating different
generator classes (`PrimGenerator`, `KruskalGenerator`, `DFSGenerator`).


### Accessing the Maze Structure

The generated maze structure can be accessed programmatically:

* `maze.cell_value[(x, y)]`
  → 4-bit wall mask (bit = 1 means closed)

* `maze.blocked`
  → set of blocked cells

* `maze.to_hex_lines()`
  → list of hexadecimal strings representing each row


### Accessing a Solution

A shortest path from entry to exit can be computed using:

```python
path = solve_bfs(maze)
```

The returned value is a list of `Direction` values (`N`, `E`, `S`, `W`) representing
the path.


## Packaging the Reusable Module

The reusable module can be built into standard Python distribution formats.

From the repository root:

```bash
python3 -m pip install --user build setuptools wheel
python3 -m build
```

This generates under the directory `dist`:

* `dist/mazegen-1.0.0-py3-none-any.whl`
* `dist/mazegen-1.0.0.tar.gz`

The package can then be installed with:

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

When testing the installed package, it is recommended to run Python from a
different directory (e.g. `/tmp`) to avoid importing the local `mazegen/` folder.


## Development Utilities

The Makefile provides additional development commands:

```bash
make install
make lint
make lint-strict
make debug
make clean
```


## Notes on Repository Artifacts

The following directories and files are generated locally and should not be
committed:

* `venv/`
* `dist/`
* `__pycache__/`
* `*.egg-info/`
* `output_maze.txt`


## Algorithms Explanation

### Prim’s Algorithm

Prim’s algorithm generates the maze by **growing a connected region step by step**.

1. Start from a valid initial cell (preferably the entry).
2. Mark the starting cell as visited.
3. Add all neighbouring walls (edges) between visited and unvisited cells to a frontier list.
4. Randomly select one frontier edge.
5. If the edge connects to an unvisited cell, remove the wall and mark the new cell as visited.
6. Add the new cell’s neighbouring edges to the frontier.
7. Repeat until all reachable cells are visited.

This approach ensures the maze is fully connected while maintaining randomness.
In this project, Prim’s algorithm produces balanced mazes with varied corridor
lengths and no isolated regions.


### Kruskal’s Algorithm

Kruskal’s algorithm treats the maze as a **graph of cells** and constructs a
minimum spanning tree.

1. Initially, all cells are disconnected and every wall is present.
2. Each cell is assigned to its own set using a Disjoint Set Union (DSU).
3. All possible walls between adjacent cells are listed.
4. The wall list is shuffled randomly.
5. For each wall:
   - If the two cells belong to different sets, remove the wall.
   - Merge the two sets in the DSU.
   - If they are already in the same set, keep the wall to avoid cycles.
6. Continue until all cells are connected.

This guarantees a **perfect maze** with no cycles and exactly one path between
any two reachable cells. It demonstrates explicit cycle detection and
graph-based reasoning.


### Depth-First Search (DFS)

The DFS-based generator uses a **recursive backtracking strategy**.

1. Start from an initial unblocked cell.
2. Mark the current cell as visited.
3. Randomly select one unvisited neighbouring cell.
4. Remove the wall between the current cell and the chosen neighbour.
5. Move to the neighbour and repeat the process.
6. If a cell has no unvisited neighbours, backtrack to the previous cell.
7. Continue until all reachable cells are visited.

DFS tends to create long, winding corridors with fewer branches.
Its simplicity makes it easy to implement and reason about, while still
producing visually distinct maze structures.


### Breadth-First Search (BFS)

BFS is used as the **maze solver**, not as a generator.

1. Start from the entry cell.
2. Explore all reachable neighbouring cells level by level.
3. Keep track of the previous cell and direction for each visited cell.
4. Stop when the exit cell is reached.
5. Reconstruct the shortest path by backtracking from the exit to the entry.

Because BFS explores the maze in increasing distance order, it always finds
the **shortest path** if one exists. In this project, BFS validates that the
generated maze is solvable and provides a reference path for visualisation.


### Reason for Choosing These Algorithms

These algorithms were selected to demonstrate different maze-generation strategies
and algorithmic paradigms required by the project, including incremental growth,
cycle detection, backtracking, and shortest-path validation.

- **Prim**: incremental growth with controlled randomness
- **Kruskal**: explicit cycle prevention using graph theory
- **DFS**: depth-oriented exploration with natural backtracking
- **BFS**: shortest-path solving and correctness validation

Together, they demonstrate a clear understanding of algorithmic diversity,
maze topology, and practical trade-offs between simplicity, structure, and
control.

## Resources

### AI Usage

AI-assisted tools were used during the development of this project for the
following purposes:

1. Understanding algorithmic concepts and assisting with implementations
2. Designing and implementing ASCII animations
3. Understanding and applying bitwise operations for wall encoding
4. Validating packaging and build steps for the reusable module
5. Suggesting program structure and error-handling strategies
6. Improving docstrings, comments, and type annotations
7. Learning and applying ANSI escape codes for terminal text coloring, cursor movement, and screen control to create interactive ASCII interfaces

All AI-generated suggestions were reviewed, understood, and manually
validated. The final implementation, architectural decisions, and
algorithmic logic remain fully under the responsibility of the authors.


## Team and Project Management

### yi-yang

- `a_maze_ing.py` — main program entry point
- `fireworks_ascii.py` — animation and celebration effects
- `io_format.py` — input/output file handling
- `solver.py` — BFS solver implementation
- `view_ascii.py` — ASCII rendering and visual features


### jiezhang

- `pipeline.py` — generation pipeline control
- `utils.py` — shared utilities
- `mazegen/maze.py` — core maze data structure
- `mazegen/generators.py` — maze generation algorithms
- `mazegen/utils.py` — helper functions and constraints


### Cooperation

- Reusable package generation (`mazegen.py`)
- Makefile design and automation
- README documentation
- Overall program architecture and structure
- Algorithm selection and validation
- Error handling and debugging
- Animation and visual design decisions


## Anticipated Planning and Evolution

- Initially planned to add background music between rounds, but this was
  replaced by a terminal-based firework animation for better portability
- Planned to implement continuous color ripples on maze walls, later refined
  into a user-controlled color-switch feature
- Planned to implement the A* algorithm, but BFS was chosen due to its
  simplicity, correctness, and ease of explanation


## What Worked Well and What Could Be Improved

**What worked well:**
- Clear separation between reusable library code and application logic
- Early definition of maze constraints and error handling
- Deterministic generation using seeds, which simplified debugging and testing


**Future Improvements:**
- Enhanced animations and optional sound effects
- Extending the pipeline with additional generation algorithms
- Estimating maze difficulty and allowing user-selected difficulty levels
- Supporting graphical displays beyond ASCII rendering


## Tools Usage

This project is implemented entirely using **Python 3 standard library
modules**, without external runtime dependencies.