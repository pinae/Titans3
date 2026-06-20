"""
run_demo.py — Einstiegspunkt zum Ausprobieren.

Aufruf:  python run_demo.py
"""
from titans.ruleset import Ruleset
from titans.simulate import run_batch
from titans.scenarios import knight, goblin, elite, hero_vs_horde
import numpy as np


def demo_single_fight():
    """Ein Kampf mit vollem Log."""
    print("\n=== Beispielkampf: Ritter vs 5 Goblins (mit Log) ===")
    from titans.engine import CombatEngine
    from titans.agents import MeleeAgent
    rng = np.random.default_rng(7)
    rules = Ruleset()
    combatants = hero_vs_horde(knight, goblin, 5, rng)
    agents = {id(c): MeleeAgent(reserve_dodge=False) for c in combatants}
    eng = CombatEngine(combatants, rules, rng, verbose=True)
    log = eng.run(agents)
    for e in log.events:
        print(e)
    print(f"Sieger: {log.winner} | Runden: {log.rounds} | Angriffe: {log.attacks}")


def demo_tipping_point():
    """Kipppunkt-Tabelle für verschiedene Rulesets."""
    print("\n=== Kipppunkt-Vergleich (Ritter vs Goblin-Horde) ===")
    configs = {
        "Defaults (HP=Konst, Rüstung=Schwierigkeit)": Ruleset(),
        "HP x1.5": Ruleset(hp_model="konstitution_mult", hp_multiplier=1.5),
        "Zweischichtige Rüstung (Soak 1)": Ruleset(armor_model="two_layer", armor_soak=1),
    }
    sizes = range(6, 31, 2)
    for label, rules in configs.items():
        line = []
        for n in sizes:
            b = lambda rng, n=n: hero_vs_horde(knight, goblin, n, rng)
            wr = run_batch(b, rules, n=800, seed=1, hero_reserve_dodge=False).hero_winrate
            line.append(f"{n}:{wr*100:3.0f}%")
        print(f"  {label}")
        print("    " + "  ".join(line))


def demo_cards():
    """Deck-Kampf + Wirkung eingeschleuster Flüche."""
    print("\n=== Deck & Flüche: Ritter (Starterdeck) vs Goblin-Horde ===")
    from titans.cards import starter_deck, curse_card
    rules = Ruleset(hand_size=5)
    deck_plain = lambda rng: starter_deck()
    deck_cursed = lambda rng: starter_deck() + [curse_card() for _ in range(6)]
    for n in [12, 16, 20]:
        b = lambda rng, n=n: hero_vs_horde(knight, goblin, n, rng)
        d = run_batch(b, rules, n=800, seed=1, hero_reserve_dodge=False,
                      hero_deck_factory=deck_plain).hero_winrate
        c = run_batch(b, rules, n=800, seed=1, hero_reserve_dodge=False,
                      hero_deck_factory=deck_cursed).hero_winrate
        print(f"  {n} Goblins -> Starterdeck {d*100:3.0f}%  |  +6 Flüche {c*100:3.0f}%")


if __name__ == "__main__":
    demo_single_fight()
    demo_tipping_point()
    demo_cards()
    print("\nFertig. Stellschrauben in titans/ruleset.py anpassen und erneut laufen lassen.")
