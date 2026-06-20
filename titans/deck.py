"""
deck.py — Deck-Mechanik mit Ziehen/Hand/Ablage/Mischen.

Echtes Deck-Building: gemischter Nachziehstapel, Handkarten, Ablagestapel.
Ist der Nachziehstapel leer, wird die Ablage neu gemischt. Das ermöglicht
auch das Einschleusen von Fluchkarten durch Gegner.
"""
from __future__ import annotations
import numpy as np

from .cards import Card


class Deck:
    def __init__(self, cards: list[Card], rng: np.random.Generator):
        self.rng = rng
        self.draw_pile: list[Card] = list(cards)
        self.hand: list[Card] = []
        self.discard: list[Card] = []
        self._shuffle_draw()

    def _shuffle_draw(self):
        idx = self.rng.permutation(len(self.draw_pile))
        self.draw_pile = [self.draw_pile[i] for i in idx]

    def _reshuffle_discard_into_draw(self):
        self.draw_pile.extend(self.discard)
        self.discard = []
        self._shuffle_draw()

    def draw(self, n: int):
        for _ in range(n):
            if not self.draw_pile:
                self._reshuffle_discard_into_draw()
            if not self.draw_pile:
                break   # wirklich keine Karten mehr
            self.hand.append(self.draw_pile.pop())

    def refill_hand(self, hand_size: int):
        need = hand_size - len(self.hand)
        if need > 0:
            self.draw(need)

    def play(self, card: Card):
        """Karte aus der Hand in die Ablage legen (gespielt)."""
        if card in self.hand:
            self.hand.remove(card)
        self.discard.append(card)

    def discard_card(self, card: Card):
        """Karte ohne Effekt ablegen (z.B. Fluch loswerden)."""
        if card in self.hand:
            self.hand.remove(card)
        self.discard.append(card)

    def inject(self, card: Card, into_draw: bool = True):
        """Gegner schleust eine (Fluch-)Karte ein."""
        if into_draw:
            self.draw_pile.append(card)
            self._shuffle_draw()
        else:
            self.hand.append(card)

    def hand_by_role(self, role: str) -> list[Card]:
        return [c for c in self.hand if c.role == role]
