"""
ruleset.py — Zentrale Stellschrauben.

ALLE Regel-Varianten, die wir testen wollen, liegen hier als Parameter.
Eine neue Idee ausprobieren = hier einen Wert ändern oder eine der
'model'-Strings umschalten. Die Engine liest ausschließlich von hier,
nie hartkodierte Konstanten.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Ruleset:
    # ----- Rüstung ---------------------------------------------------------- #
    # "difficulty_only" : Rüstung setzt nur die Schwierigkeit des Angriffs.
    # "two_layer"       : Rüstung erhöht Schwierigkeit UND zieht fix Erfolge ab.
    armor_model: str = "difficulty_only"
    armor_soak: int = 0          # nur bei two_layer: fixe Erfolge, die abprallen

    # ----- Trefferpunkte ---------------------------------------------------- #
    # "konstitution"    : HP = Konstitution.
    # "konstitution_mult": HP = Konstitution * hp_multiplier.
    hp_model: str = "konstitution"
    hp_multiplier: float = 1.0

    # ----- Wundschwellen (nur für 'wichtige' Charaktere) -------------------- #
    use_wounds: bool = False
    # Bruchteile des HP-Pools, ab denen Mali greifen, plus Pool-Malus.
    # z.B. (0.5, 1) -> ab 50% verlorener HP: -1 auf Würfelpools.
    wound_thresholds: tuple = ((0.5, 1), (0.25, 2))

    # ----- Angriffslogik ---------------------------------------------------- #
    attack_threshold: int = 1    # nötige Erfolge, damit ein Treffer überhaupt sitzt
    # Ausweichen/Block als Reaktion: fixer Aufschlag auf die Schwierigkeit.
    dodge_difficulty_bonus: int = 2
    block_difficulty_bonus: int = 2

    # ----- Action-Economy --------------------------------------------------- #
    # Schnelligkeit = Zeitbudget pro Runde. Aktion + Reaktion aus einem Topf.
    shared_budget: bool = True
    base_attack_cost: int = 5
    base_dodge_cost: int = 5
    move_cost_per_hex: int = 1   # Bewegung über das freie 'Bewegungsfeld'/Dash

    # ----- Sicherheitsnetz / Grundaktionen ---------------------------------- #
    # Basis-Angriff und Basis-Ausweichen sind IMMER verfügbar (keine Karte nötig),
    # damit eingeschleuste Negativkarten nie wehrlos machen.
    basic_actions_always_available: bool = True

    # ----- Stickiness: Opportunity-Attacks (OA) ----------------------------- #
    # Bewegt sich jemand aus der Nahkampfreichweite eines Nahkämpfers heraus,
    # darf dieser eine OA (freier Basis-Angriff) machen -- bezahlt als REAKTION
    # aus demselben Budget. So wird Kiten/Hit-and-Run bestraft.
    disengage_surcharge: int = 3   # Extra-Budget, um gefahrlos zu lösen (keine OA)
    ranged_in_melee_penalty: int = 2   # Schwierigkeits-Malus: Fernschuss mit Feind benachbart

    # ----- Deck / Hand ------------------------------------------------------ #
    hand_size: int = 5           # Handkarten werden pro Runde hierauf aufgefüllt
    draw_initial_full: bool = True

    # ----- Positionierung / Zonenkontrolle ---------------------------------- #
    opportunity_attacks: bool = True    # Verlassen der Nahkampf-Reichweite provoziert OA
    oa_cost: int = 4                    # Budgetkosten einer Opportunity-Attack

    def max_hp(self, konstitution: int) -> int:
        if self.hp_model == "konstitution":
            return konstitution
        if self.hp_model == "konstitution_mult":
            return max(1, round(konstitution * self.hp_multiplier))
        raise ValueError(f"Unbekanntes hp_model: {self.hp_model}")
