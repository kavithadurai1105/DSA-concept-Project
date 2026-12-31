"""Standalone recursion, backtracking and dynamic programming algorithms."""

from functools import lru_cache


@lru_cache(None)
def fibonacci(n):
    """F(n)=F(n-1)+F(n-2): overlapping subproblems collapse via caching."""
    if n < 0:
        raise ValueError("nonnegative n required")
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


def subsets(items):
    if not items:
        return [[]]
    rest = subsets(items[1:])
    return rest + [[items[0], *part] for part in rest]


def permutations(items):
    if not items:
        return [[]]
    return [
        [item, *tail]
        for i, item in enumerate(items)
        for tail in permutations(items[:i] + items[i + 1 :])
    ]


def combination_sum(candidates, target):
    if any(x <= 0 for x in candidates):
        raise ValueError("positive candidates required")
    candidates = sorted(set(candidates))
    results = []

    def visit(start, remaining, path):
        if remaining == 0:
            results.append(path[:])
        for i in range(start, len(candidates)):
            x = candidates[i]
            if x > remaining:
                break
            visit(i, remaining - x, path + [x])

    visit(0, target, [])
    return results


def n_queens(n):
    if n < 0:
        raise ValueError("nonnegative board size required")
    results = []

    def solve(cols, used, diag1, diag2):
        r = len(cols)
        if r == n:
            results.append(tuple(cols))
            return
        for c in range(n):
            if c not in used and r - c not in diag1 and r + c not in diag2:
                solve(cols + [c], used | {c}, diag1 | {r - c}, diag2 | {r + c})

    solve([], set(), set(), set())
    return results


def sudoku(board):
    """Return solved copy or None; 0 means blank in a 9x9 puzzle."""
    if len(board) != 9 or any(len(row) != 9 for row in board):
        raise ValueError("expected 9x9 board")
    work = [list(row) for row in board]

    def allowed(r, c, n):
        return (
            n not in work[r]
            and n not in [work[i][c] for i in range(9)]
            and n
            not in [
                work[i][j]
                for i in range(r // 3 * 3, r // 3 * 3 + 3)
                for j in range(c // 3 * 3, c // 3 * 3 + 3)
            ]
        )

    for r in range(9):
        for c in range(9):
            n = work[r][c]
            if not isinstance(n, int) or not 0 <= n <= 9:
                raise ValueError("digits 0–9 required")
            if n:
                work[r][c] = 0
                valid = allowed(r, c, n)
                work[r][c] = n
                if not valid:
                    return None

    def visit():
        cell = next(
            ((r, c) for r in range(9) for c in range(9) if not work[r][c]), None
        )
        if cell is None:
            return True
        r, c = cell
        for n in range(1, 10):
            if allowed(r, c, n):
                work[r][c] = n
                if visit():
                    return True
                work[r][c] = 0
        return False

    return work if visit() else None


def grid_shape(grid):
    """Validate a rectangular grid and return its dimensions."""
    cols = len(grid[0]) if grid else 0
    if any(len(row) != cols for row in grid):
        raise ValueError("rectangular grid required")
    return len(grid), cols


def word_search(grid, word):
    rows, cols = grid_shape(grid)
    if not word:
        return True
    if not grid or not grid[0]:
        return False

    def visit(r, c, k, seen):
        if k == len(word):
            return True
        if (
            not (0 <= r < rows and 0 <= c < cols)
            or (r, c) in seen
            or grid[r][c] != word[k]
        ):
            return False
        return any(
            visit(r + dr, c + dc, k + 1, seen | {(r, c)})
            for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
        )

    return any(visit(r, c, 0, set()) for r in range(rows) for c in range(cols))


def maze_paths(grid):
    """Rat in a maze: all simple paths over passable=1 cells."""
    rows, cols = grid_shape(grid)
    if not rows or not cols or not grid[0][0]:
        return []
    paths = []

    def visit(r, c, path):
        if not (0 <= r < rows and 0 <= c < cols) or not grid[r][c] or (r, c) in path:
            return
        path = path + [(r, c)]
        if (r, c) == (rows - 1, cols - 1):
            paths.append(path)
            return
        for dr, dc in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            visit(r + dr, c + dc, path)

    visit(0, 0, [])
    return paths


def unique_paths(rows, cols):
    if rows < 1 or cols < 1:
        return 0
    dp = [1] * cols
    for _ in range(rows - 1):
        for c in range(1, cols):
            dp[c] += dp[c - 1]
    return dp[-1]


def min_path_sum(grid):
    rows, cols = grid_shape(grid)
    if not rows or not cols:
        raise ValueError("nonempty grid required")
    dp = [float("inf")] * cols
    dp[0] = 0
    for row in grid:
        for c, n in enumerate(row):
            dp[c] = n + min(dp[c], dp[c - 1] if c else float("inf"))
    return dp[-1]


if __name__ == "__main__":
    print("Fibonacci(10):", fibonacci(10), "N-Queens(4):", n_queens(4))
    print("Unique 3x3 paths:", unique_paths(3, 3))
