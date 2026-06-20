"""
actions.py — Aktions-Intents.

Eine Action ist eine 'Absicht', die ein Agent ausgibt und die Engine auflöst.
Karten werden später einfach zu Factories für solche Intents — die Engine
muss dafür nicht angefasst werden.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

from .entities import Combatant
from .hexgrid import Hex


class ActionType(Enum):
    ATTACK = "attack"
    MOVE = "move"
    DODGE = "dodge"      # Reaktion
    DISCARD = "discard"  # Karte (z.B. Fluch) ablegen, kostet Budget
    PASS = "pass"        # Budget halten / nichts tun


@dataclass
class Action:
    kind: ActionType
    actor: Combatant
    target: Combatant | None = None      # für ATTACK / DODGE-Bezug
    dest: Hex | None = None              # für MOVE
    cost: int = 0                        # Budgetkosten (wird von Engine gesetzt/geprüft)
    name: str = ""                       # Kartenname o.ä. (Logging)
    profile: object = None               # optional: cards.AttackProfile (sonst Basis)
    card: object = None                  # optional: cards.Card (zum Ablegen nach Spiel)
    disengage: bool = False              # MOVE: gefahrlos lösen (kostet Aufschlag, keine OA)
