"""
tournament.py — Archetyp-Turniere.

duel_matrix(): jede Archetyp-Paarung 1v1, viele Wiederholungen, Siegmatrix.
team_matrix(): NvN-Spiegelkämpfe (gleiche Größe), für Fläche/Gruppentaktik.

Balance-Lesart:
  * Spalte 'Schnitt' = mittlere Siegrate eines Archetyps über alle Gegner.
    Ziel: alle nahe 50% (kein Archetyp generell stärker).
  * Einzelzellen dürfen abweichen (Schere-Stein-Papier), solange der Schnitt passt.
"""
from __future__ import annotations
import numpy as np

from .engine import CombatEngine
from .agents import TacticalAgent
from .deck import Deck
from .ruleset import Ruleset
from .hexgrid import Hex
from . import archetypes as arch


def _spawn(name_a, name_b, sep, rng):
    """Zwei Kämpfer im Abstand 'sep' auf einer Linie."""
    a_c, a_deck, a_t = arch.build(name_a, "A", Hex(-sep, sep, 0))
    b_c, b_deck, b_t = arch.build(name_b, "B", Hex(sep, -sep, 0))
    a_c.deck = Deck(a_deck, rng)
    b_c.deck = Deck(b_deck, rng)
    agents = {
        id(a_c): TacticalAgent(use_cards=True, **a_t),
        id(b_c): TacticalAgent(use_cards=True, **b_t),
    }
    return [a_c, b_c], agents


def duel_winrate(name_a, name_b, rules, n, seed, board_radius=6, sep=3):
    """Siegrate von A gegen B über n Duelle (Seiten pro Lauf getauscht für Fairness)."""
    mrng = np.random.default_rng(seed)
    wins_a = 0
    for i in range(n):
        rng = np.random.default_rng(mrng.integers(0, 2**63))
        # Seiten alternieren, damit Initiative-/Positions-Asymmetrie sich ausgleicht
        if i % 2 == 0:
            combatants, agents = _spawn(name_a, name_b, sep, rng)
            hero_team = "A"
        else:
            combatants, agents = _spawn(name_b, name_a, sep, rng)
            hero_team = "B"
        eng = CombatEngine(combatants, rules, rng, board_radius=board_radius,
                           max_rounds=60)
        log = eng.run(agents)
        if log.winner == hero_team:
            wins_a += 1
    return wins_a / n


def duel_matrix(rules: Ruleset, n=400, seed=0, names=None, board_radius=6):
    names = names or list(arch.ARCHETYPES.keys())
    k = len(names)
    M = np.full((k, k), np.nan)
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            if i == j:
                continue
            M[i, j] = duel_winrate(a, b, rules, n, seed + i * 100 + j,
                                   board_radius=board_radius)
    return names, M


def print_matrix(names, M):
    col = 10
    header = " " * 11 + "".join(f"{n[:8]:>{col}}" for n in names) + f"{'Schnitt':>{col}}"
    print(header)
    for i, a in enumerate(names):
        row = f"{a[:10]:<11}"
        vals = []
        for j in range(len(names)):
            if np.isnan(M[i, j]):
                row += f"{'—':>{col}}"
            else:
                row += f"{M[i, j]*100:>{col-1}.0f}%"
                vals.append(M[i, j])
        avg = np.mean(vals) if vals else float("nan")
        row += f"{avg*100:>{col-1}.0f}%"
        print(row)
    print("\nLesart: Zeile = Archetyp A, Wert = Siegrate von A gegen Spaltengegner.")
    print("Ziel: 'Schnitt' aller Zeilen nahe 50% (Gesamtbalance).")


def _spawn_teams(team_a_names, team_b_names, rng, gap=4):
    """Zwei Teams einander gegenüber; AoE-relevante Aufstellung (nah beieinander)."""
    from .hexgrid import Hex
    combatants, agents = [], {}
    for i, nm in enumerate(team_a_names):
        c, dk, t = arch.build(nm, "A", Hex(-gap, gap - i, -(-gap + gap - i)))
        c.deck = Deck(dk, rng); combatants.append(c)
        agents[id(c)] = TacticalAgent(use_cards=True, **t)
    for i, nm in enumerate(team_b_names):
        c, dk, t = arch.build(nm, "B", Hex(gap, -gap + i, -(gap - gap + i)))
        c.deck = Deck(dk, rng); combatants.append(c)
        agents[id(c)] = TacticalAgent(use_cards=True, **t)
    return combatants, agents


def team_winrate(team_a, team_b, rules, n, seed, board_radius=6):
    mrng = np.random.default_rng(seed)
    wa = 0
    for _ in range(n):
        rng = np.random.default_rng(mrng.integers(0, 2**63))
        combatants, agents = _spawn_teams(team_a, team_b, rng)
        eng = CombatEngine(combatants, rules, rng, board_radius=board_radius, max_rounds=80)
        if eng.run(agents).winner == "A":
            wa += 1
    return wa / n
