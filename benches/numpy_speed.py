"""The small matrices of speed.rt with every cell in a NumPy array."""

import time

import numpy as np

seed = 3


def dice(limit):
    global seed
    seed = (seed * 6364136223846793005 + 1442695040888963407) % 2**64
    return (seed >> 33) % limit


def random(rows, cols, count):
    items = []
    for _ in range(count):
        row = dice(rows)
        col = dice(cols)
        items.append((row, col, dice(1000) / 1000.0))
    return items


def best(label, times, run):
    least = float("inf")
    for _ in range(times):
        start = time.perf_counter()
        total = run()
        least = min(least, time.perf_counter() - start)
    print(f"{label:<30} {least * 1000:>9.2f} ms  {total:.9e}")


random(100_000, 100_000, 1_000_000)
small = np.zeros((2000, 2000))
for row, col, value in random(2000, 2000, 40_000):
    small[row, col] += value
ones = np.ones(2000)
best("small, times a vector", 9, lambda: (small @ ones).sum())
best("small, times itself", 5, lambda: (small @ small).sum())

side = 45
plate = np.zeros((side * side, side * side))
for y in range(side):
    for x in range(side):
        i = y * side + x
        plate[i, i] = 4
        if x > 0:
            plate[i, i - 1] = plate[i - 1, i] = -1
        if y > 0:
            plate[i, i - side] = plate[i - side, i] = -1
right = np.ones(side * side)
best("plate 45 × 45, direct", 5, lambda: np.linalg.solve(plate, right).sum())
