"""
entities.py — Kämpfer-Objekte.

Ein Combatant bündelt Attribute, abgeleitete Kampfwerte, Position, HP,
Zustände und das Rundenbudget. Die Engine mutiert diese Objekte.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from .hexgrid import Hex
from .ruleset import Ruleset


# Die neun Titans-Attribute. Wir führen sie als dict, damit Karten/Regeln
# generisch darauf zugreifen können (z.B. pool = attr['Geschicklichkeit']).
ATTRIBUTES = [
    "Staerke", "Konstitution", "Geschicklichkeit", "Schnelligkeit",
    "Intelligenz", "Intuition", "Willenskraft", "Charisma", "Selbstbewusstsein",
]


@dataclass
class Combatant:
    name: str
    team: str
    attributes: dict[str, int]
    pos: Hex

    # Kampf-relevante abgeleitete / gesetzte Werte
    attack_skill: int = 3          # Würfelpool für den Basis-Angriff
    armor: int = 3                 # setzt (Teil der) Angriffsschwierigkeit
    base_defense: int = 2          # Grund-Schwierigkeit ohne Rüstung (Beweglichkeit etc.)
    attack_range: int = 1          # Angriffsreichweite in Hex (Nahkampf=1, Fernkampf>1)
    move_per_hex: int = None       # Budgetkosten je Hex (None -> rules.move_cost_per_hex)
    attack_cost: int = None        # Basis-Angriffskosten-Override (None -> rules.base_attack_cost)
    is_important: bool = False     # True = 'wichtiger Charakter' (Wundschwellen)

    # Laufzeit-Zustand
    hp: int = field(default=0)
    max_hp: int = field(default=0)
    budget: int = field(default=0)         # verbleibendes Zeitbudget diese Runde
    states: set[str] = field(default_factory=set)
    alive: bool = True
    deck: object = field(default=None)     # optional: titans.deck.Deck

    def init_runtime(self, rules: Ruleset) -> None:
        """HP & Co. aus Attributen/Ruleset initialisieren."""
        self.max_hp = rules.max_hp(self.attributes["Konstitution"])
        self.hp = self.max_hp
        self.budget = self.attributes["Schnelligkeit"]
        self.alive = True
        self.states = set()

    # ---- abgeleitete Werte -------------------------------------------------- #
    @property
    def speed(self) -> int:
        return self.attributes["Schnelligkeit"]

    def defense_difficulty(self, rules: Ruleset, reacting_dodge: bool = False) -> int:
        """Schwierigkeit, die ein Angreifer gegen dieses Ziel überwinden muss."""
        diff = self.base_defense + self.armor
        if reacting_dodge:
            diff += rules.dodge_difficulty_bonus
        return diff

    def pool_malus(self, rules: Ruleset) -> int:
        """Wundmalus auf Würfelpools (nur wenn Wundschwellen aktiv)."""
        if not (rules.use_wounds and self.is_important):
            return 0
        lost_frac = 1.0 - self.hp / max(1, self.max_hp)
        malus = 0
        for frac, m in rules.wound_thresholds:
            if lost_frac >= frac:
                malus = max(malus, m)
        return malus

    def take_damage(self, dmg: int) -> None:
        if dmg <= 0:
            return
        self.hp -= dmg
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def __repr__(self) -> str:
        return (f"<{self.name}[{self.team}] hp={self.hp}/{self.max_hp} "
                f"budget={self.budget} pos=({self.pos.x},{self.pos.y},{self.pos.z})>")
