"""
cards.py — Karten- und Effektmodell.

Eine Card trägt menschenlesbaren Text (für den Tisch) UND eine strukturierte
Wirkung (für die Engine). Die Wirkung beschreibt nur WAS passiert; ausgeführt
(state mutation) wird sie ausschließlich von der Engine.

Karten-Rollen in v1:
  * 'attack'   : auf dem eigenen Zug gespielt -> Angriff mit Profil
  * 'reaction' : im Reaktionsfenster gespielt -> verändert eingehenden Angriff
  * 'curse'    : Fluchkarte; verstopft die Hand, kostet Budget zum Ablegen
Erweiterbar (Bewegung, Buff/Debuff) über das 'move_allow'-Feld bzw. neue Profile.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class AttackProfile:
    """Was ein Angriff konkret tut. Basis-Angriff = alle Boni 0."""
    cost: int
    pool_bonus: int = 0          # zusätzliche/weniger Würfel
    success_bonus: int = 0       # flache Zusatz-Erfolge bei Treffer
    difficulty_mod: int = 0      # verändert die Ziel-Schwierigkeit (z.B. durchdringend)
    aoe_radius: int = 0          # >0: trifft zusätzlich Gegner im Umkreis des Ziels
    splash_penalty: int = 0      # Erfolgs-Abzug für Splash-Ziele (Zentrum trifft voll)
    name: str = "Basis-Angriff"


@dataclass
class DefenseResponse:
    """Wie eine Reaktion einen eingehenden Angriff verändert."""
    cost: int
    difficulty_bonus: int = 0    # erhöht die Schwierigkeit des Angreifers
    success_reduction: int = 0   # zieht Erfolge ab (Block/Absorption)
    name: str = "Basis-Ausweichen"
    card: "Card | None" = None   # falls aus einer Karte (zum Ablegen)


@dataclass
class Card:
    name: str
    cost: int
    role: str                          # 'attack' | 'reaction' | 'curse'
    text: str = ""                     # selbsterklärender Regeltext für Spieler
    move_allow: int = 0                # freie Bewegung, die die Karte gewährt (Hex)
    requirements: dict = field(default_factory=dict)   # Attribut-Mindestwerte fürs Deck

    # Rollen-spezifische Parameter
    pool_bonus: int = 0                # attack
    success_bonus: int = 0             # attack
    difficulty_mod: int = 0            # attack
    aoe_radius: int = 0                # attack: Flächenschaden
    splash_penalty: int = 0            # attack: Abzug für Splash-Ziele
    difficulty_bonus: int = 0          # reaction
    success_reduction: int = 0         # reaction
    reaction_trigger: str = ""         # reaction, z.B. 'on_attacked'
    discard_cost: int = 0              # curse: Budget zum Ablegen

    def to_attack_profile(self) -> AttackProfile:
        return AttackProfile(cost=self.cost, pool_bonus=self.pool_bonus,
                             success_bonus=self.success_bonus,
                             difficulty_mod=self.difficulty_mod,
                             aoe_radius=self.aoe_radius,
                             splash_penalty=self.splash_penalty, name=self.name)

    def to_defense_response(self) -> DefenseResponse:
        return DefenseResponse(cost=self.cost, difficulty_bonus=self.difficulty_bonus,
                               success_reduction=self.success_reduction,
                               name=self.name, card=self)


# --------------------------------------------------------------------------- #
#  Das gemeinsame Level-1-Starterdeck (lehrt die "Grammatik" des Kampfes)
# --------------------------------------------------------------------------- #
def starter_deck() -> list[Card]:
    """
    Bewusst klein und lehrreich. Jede Karte erklärt im Text, was sie tut.
    Identisch für alle Level-1-Charaktere -> Anfängerfreundlichkeit.
    """
    return [
        Card("Wuchtschlag", cost=7, role="attack", success_bonus=2,
             text="Ein schwerer Schlag. Bei Treffer +2 Erfolge (Schaden). Langsam.",
             move_allow=0),
        Card("Wuchtschlag", cost=7, role="attack", success_bonus=2,
             text="Ein schwerer Schlag. Bei Treffer +2 Erfolge (Schaden). Langsam."),
        Card("Schneller Hieb", cost=3, role="attack", pool_bonus=-1,
             text="Flink, aber leicht. -1 Würfel, dafür günstig (kann oft folgen).",
             move_allow=1),
        Card("Schneller Hieb", cost=3, role="attack", pool_bonus=-1,
             text="Flink, aber leicht. -1 Würfel, dafür günstig.", move_allow=1),
        Card("Parade", cost=5, role="reaction", difficulty_bonus=2, success_reduction=1,
             reaction_trigger="on_attacked",
             text="Reaktion: Wenn du angegriffen wirst. +2 Schwierigkeit, -1 Erfolg."),
        Card("Finte", cost=4, role="attack", difficulty_mod=-2,
             text="Täuschung. Senkt die Schwierigkeit dieses Angriffs um 2.",
             move_allow=1),
        Card("Ausfallschritt", cost=4, role="attack", pool_bonus=1, move_allow=2,
             text="Vorstoß: bewege bis 2 Hex und greife mit +1 Würfel an."),
        Card("Deckung suchen", cost=4, role="reaction", difficulty_bonus=3,
             reaction_trigger="on_attacked",
             text="Reaktion: +3 Schwierigkeit gegen den eingehenden Angriff."),
    ]


def curse_card() -> Card:
    """Eine eingeschleuste Negativkarte (z.B. durch Gegnereffekt)."""
    return Card("Stolpern", cost=0, role="curse", discard_cost=3,
                text="Fluch: Kostet 3 Budget zum Ablegen. Blockiert sonst die Hand.")
