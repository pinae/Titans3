"""
hexgrid.py — Minimales, aber korrektes Hex-Koordinatensystem.

Wir verwenden Cube-Koordinaten (x + y + z = 0). Das ist der Standardtrick,
mit dem Hex-Distanzen und Nachbarn trivial werden.
Siehe redblobgames.com/grids/hexagons als Referenz für die Mathematik.
"""
from __future__ import annotations
from dataclasses import dataclass


# Die 6 Nachbarrichtungen in Cube-Koordinaten.
_DIRECTIONS = [
    (+1, -1, 0), (+1, 0, -1), (0, +1, -1),
    (-1, +1, 0), (-1, 0, +1), (0, -1, +1),
]


@dataclass(frozen=True)
class Hex:
    x: int
    y: int
    z: int

    def __post_init__(self):
        assert self.x + self.y + self.z == 0, "Cube-Koordinaten müssen x+y+z=0 erfüllen"

    def __add__(self, other: "Hex") -> "Hex":
        return Hex(self.x + other.x, self.y + other.y, self.z + other.z)

    def neighbors(self) -> list["Hex"]:
        return [Hex(self.x + dx, self.y + dy, self.z + dz)
                for dx, dy, dz in _DIRECTIONS]


def distance(a: Hex, b: Hex) -> int:
    """Hex-Distanz = (|dx| + |dy| + |dz|) / 2."""
    return (abs(a.x - b.x) + abs(a.y - b.y) + abs(a.z - b.z)) // 2


def step_towards(start: Hex, goal: Hex, blocked: set[Hex]) -> Hex:
    """
    Ein Schritt von start in Richtung goal, der die Distanz möglichst verringert
    und kein belegtes Feld betritt. Gibt start zurück, wenn kein Schritt hilft.
    """
    best = start
    best_d = distance(start, goal)
    for nb in start.neighbors():
        if nb in blocked:
            continue
        d = distance(nb, goal)
        if d < best_d:
            best_d = d
            best = nb
    return best


def ring(center: Hex, radius: int) -> list[Hex]:
    """Alle Felder mit exakt 'radius' Abstand zum Zentrum."""
    if radius == 0:
        return [center]
    results = []
    h = center + Hex(_DIRECTIONS[4][0] * radius,
                     _DIRECTIONS[4][1] * radius,
                     _DIRECTIONS[4][2] * radius)
    for i in range(6):
        for _ in range(radius):
            results.append(h)
            dx, dy, dz = _DIRECTIONS[i]
            h = Hex(h.x + dx, h.y + dy, h.z + dz)
    return results
