"""
simulate.py — Batch-Runner.

Lässt tausende Kämpfe eines Szenarios laufen und aggregiert Kennzahlen.
Optional bekommen Kämpfer Decks (CardAgent) statt nur Basis-Aktionen.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np

from .engine import CombatEngine
from .agents import MeleeAgent, CardAgent
from .deck import Deck
from .ruleset import Ruleset


@dataclass
class BatchResult:
    n: int
    hero_winrate: float
    avg_rounds: float
    avg_attacks: float
    avg_hits: float
    hit_rate: float
    avg_luckies: float
    avg_fumbles: float
    avg_survivors_enemy: float

    def __repr__(self):
        return (f"Held-Siegrate: {self.hero_winrate:6.1%} | "
                f"Ø Runden: {self.avg_rounds:5.1f} | "
                f"Ø Angriffe: {self.avg_attacks:6.1f} | "
                f"Trefferquote: {self.hit_rate:5.1%} | "
                f"Ø Lucky/Patzer: {self.avg_luckies:.1f}/{self.avg_fumbles:.1f}")


def run_batch(scenario_builder, rules: Ruleset, n: int = 2000, seed: int = 0,
              hero_reserve_dodge: bool = True,
              enemy_reserve_dodge: bool = False,
              hero_deck_factory=None,
              enemy_deck_factory=None) -> BatchResult:
    """
    scenario_builder(rng) -> list[Combatant]   (Held ist team 'A')
    *_deck_factory(rng)   -> list[Card] | None  (None = kein Deck = MeleeAgent)
    """
    master_rng = np.random.default_rng(seed)
    wins = rounds = attacks = hits = luck = fum = 0
    enemy_survivors = []

    for _ in range(n):
        rng = np.random.default_rng(master_rng.integers(0, 2**63))
        combatants = scenario_builder(rng)

        agents = {}
        for c in combatants:
            is_hero = (c.team == "A")
            reserve = hero_reserve_dodge if is_hero else enemy_reserve_dodge
            factory = hero_deck_factory if is_hero else enemy_deck_factory
            if factory is not None:
                cards = factory(rng)
                if cards:
                    c.deck = Deck(cards, rng)
                    agents[id(c)] = CardAgent(reserve_dodge=reserve)
                    continue
            agents[id(c)] = MeleeAgent(reserve_dodge=reserve)

        engine = CombatEngine(combatants, rules, rng, verbose=False)
        log = engine.run(agents)

        if log.winner == "A":
            wins += 1
            enemy_survivors.append(len([c for c in combatants
                                        if c.team == "B" and c.alive]))
        rounds += log.rounds
        attacks += log.attacks
        hits += log.hits
        luck += log.luckies
        fum += log.fumbles

    return BatchResult(
        n=n, hero_winrate=wins / n, avg_rounds=rounds / n,
        avg_attacks=attacks / n, avg_hits=hits / n,
        hit_rate=hits / max(1, attacks),
        avg_luckies=luck / n, avg_fumbles=fum / n,
        avg_survivors_enemy=float(np.mean(enemy_survivors)) if enemy_survivors else 0.0,
    )
