"""
scenarios.py — Archetypen und Szenario-Aufbau.

Hier definieren wir wiederkehrende Kämpfer-Vorlagen und Funktionen, die ein
fertiges Schlachtfeld (Kämpfer + Positionen) aufbauen.
"""
from __future__ import annotations
import numpy as np

from .entities import Combatant, ATTRIBUTES
from .hexgrid import Hex, ring


def _attrs(**kw) -> dict:
    """Attribut-dict mit Default 3, überschrieben durch kw."""
    d = {a: 3 for a in ATTRIBUTES}
    d.update(kw)
    return d


# --------------------------------------------------------------------------- #
#  Archetypen   (Werte sind Startannahmen, die wir per Simulation kalibrieren)
# --------------------------------------------------------------------------- #
def goblin(name: str, team: str, pos: Hex) -> Combatant:
    return Combatant(
        name=name, team=team, attributes=_attrs(Konstitution=3, Schnelligkeit=7),
        pos=pos, attack_skill=2, armor=0, base_defense=2, attack_range=1,
        is_important=False)


def knight(name: str, team: str, pos: Hex) -> Combatant:
    return Combatant(
        name=name, team=team, attributes=_attrs(Konstitution=12, Schnelligkeit=10),
        pos=pos, attack_skill=5, armor=6, base_defense=2, attack_range=1,
        is_important=True)


def elite(name: str, team: str, pos: Hex) -> Combatant:
    return Combatant(
        name=name, team=team, attributes=_attrs(Konstitution=14, Schnelligkeit=12),
        pos=pos, attack_skill=9, armor=5, base_defense=3, attack_range=1,
        is_important=True)


# --------------------------------------------------------------------------- #
#  Szenario: 1 Held gegen N Gegner, ringförmig aufgestellt
# --------------------------------------------------------------------------- #
def hero_vs_horde(hero_factory, horde_factory, horde_size: int,
                  rng: np.random.Generator, spread_radius: int = 3):
    """
    Baut: 1 Held (team 'A') im Zentrum, horde_size Gegner (team 'B') auf einem
    Ring darum. Gibt die Liste der Combatants zurück.
    """
    center = Hex(0, 0, 0)
    hero = hero_factory("Held", "A", center)

    ring_cells = ring(center, spread_radius)
    # Falls mehr Gegner als Ringfelder: nach außen erweitern
    cells = list(ring_cells)
    r = spread_radius + 1
    while len(cells) < horde_size:
        cells.extend(ring(center, r))
        r += 1
    # Zufällig mischen, dann die ersten horde_size nehmen
    idx = rng.permutation(len(cells))[:horde_size]
    chosen = [cells[i] for i in idx]

    horde = [horde_factory(f"Gob{i}", "B", chosen[i]) for i in range(horde_size)]
    return [hero] + horde
