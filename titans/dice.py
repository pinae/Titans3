"""
dice.py — Das Würfel-Herzstück von Titans.

Implementiert die W10-Mechanik (Augen 0..9), das "Nachwürfeln" (Explosion bei 9)
und den vollständigen Erfolgswurf inkl. Alpha-Würfel, glücklichem Erfolg und Patzer.

Dieses Modul kennt KEINE Kampfregeln. Es liefert nur das nackte Würfelergebnis.
Alles, was damit gemacht wird (Schaden, Verteidigung ...), liegt in der Engine.
So bleibt die Wahrscheinlichkeits-Mechanik isoliert und unabhängig testbar.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np


# --------------------------------------------------------------------------- #
#  Einzelwürfel
# --------------------------------------------------------------------------- #
def roll_exploding(rng: np.random.Generator) -> tuple[int, list[int]]:
    """
    Wirft EINEN explodierenden W10.

    Ein Würfel, der 9 zeigt, wird erneut geworfen und das Ergebnis aufaddiert
    ("nachwürfeln"). Das kann sich beliebig oft wiederholen.

    Rückgabe: (gesamtwert, [einzel-faces]).
      z.B. 9 -> 9 -> 3  ergibt  (21, [9, 9, 3])
           5             ergibt  (5,  [5])
    """
    total = 0
    faces: list[int] = []
    while True:
        f = int(rng.integers(0, 10))          # 0..9
        faces.append(f)
        total += f
        if f != 9:
            break
    return total, faces


# --------------------------------------------------------------------------- #
#  Ergebnis-Objekt eines Erfolgswurfs
# --------------------------------------------------------------------------- #
@dataclass
class RollResult:
    """Vollständiges, auswertbares Ergebnis eines Erfolgswurfs."""
    difficulty: int
    threshold: int                       # geforderte Mindestzahl an Erfolgen
    successes: int                       # finale Erfolge (nach evtl. Verdoppelung)
    raw_successes: int                   # Erfolge VOR Lucky-Verdoppelung
    is_success: bool                     # successes >= threshold
    is_lucky: bool                       # glücklicher Erfolg
    is_fumble: bool                      # Patzer
    alpha_first: int                     # erstes Face des Alpha-Würfels
    alpha_total: int                     # Gesamtwert des Alpha-Würfels
    die_totals: list[int] = field(default_factory=list)   # Gesamtwert je Pool-Würfel

    def __repr__(self) -> str:
        tag = ""
        if self.is_lucky:
            tag = " ✦LUCKY"
        elif self.is_fumble:
            tag = " ✖PATZER"
        return (f"<Roll diff={self.difficulty} thr={self.threshold} "
                f"succ={self.successes}({'OK' if self.is_success else 'fail'}){tag} "
                f"dice={self.die_totals}>")


# --------------------------------------------------------------------------- #
#  Der Erfolgswurf
# --------------------------------------------------------------------------- #
def success_roll(
    pool: int,
    difficulty: int,
    rng: np.random.Generator,
    threshold: int = 1,
    use_alpha: bool = True,
) -> RollResult:
    """
    Führt einen kompletten Erfolgswurf nach Titans-Regeln aus.

    pool        : Anzahl Würfel in der Hand (Talentwert).
    difficulty  : Mindestaugenzahl je Würfel, um als Erfolg zu zählen.
    threshold   : Mindestanzahl Erfolge, damit der Wurf insgesamt gelingt.
    use_alpha   : ob der Alpha-Würfel (Lucky/Patzer-Logik) ausgewertet wird.

    Regeln im Detail:
      * Jeder Pool-Würfel explodiert bei 9.
      * Erfolg  = Würfel-Gesamtwert >= difficulty.
      * Alpha-Würfel ist EIN markierter Würfel des Pools.
        - Zeigt er beim ERSTEN Wurf eine 9 (explodiert) und erreicht allein
          der nachgewürfelte Anteil (ohne die erste 9) die difficulty, UND
          ist der Gesamtwurf ein Erfolg -> glücklicher Erfolg: Erfolge x2.
        - Zeigt er beim ersten Wurf eine 0, wird der Alpha-Würfel einmal
          nachgeworfen. Erreicht dieser Nachwurf die difficulty NICHT und ist
          der Gesamtwurf ein Misserfolg -> Patzer.
          (Der Fumble-Nachwurf trägt selbst KEINEN Erfolg bei; er entscheidet
           nur über Patzer ja/nein. So gelesen aus "ist es ein normaler
           Misserfolg".)
    """
    if pool <= 0:
        # Kein Würfel -> kein Erfolg. Kann z.B. bei leerem Talent vorkommen.
        return RollResult(difficulty, threshold, 0, 0, threshold <= 0,
                          False, False, 0, 0, [])

    die_totals: list[int] = []
    alpha_first = 0
    alpha_total = 0

    # --- Alpha-Würfel separat werfen (er ist Teil des Pools) ---------------- #
    alpha_idx = 0 if use_alpha else -1
    for i in range(pool):
        total, faces = roll_exploding(rng)
        die_totals.append(total)
        if i == alpha_idx:
            alpha_first = faces[0]
            alpha_total = total

    raw_successes = sum(1 for t in die_totals if t >= difficulty)

    is_lucky = False
    is_fumble = False

    if use_alpha:
        # ---- Glücklicher Erfolg -------------------------------------------- #
        if alpha_first == 9:
            reroll_portion = alpha_total - 9        # "ohne die erste 9 gerechnet"
            if reroll_portion >= difficulty:
                # Bedingung 1+2 erfüllt; Bedingung 3 (Gesamterfolg) unten geprüft
                lucky_candidate = True
            else:
                lucky_candidate = False
        else:
            lucky_candidate = False

        # ---- Patzer -------------------------------------------------------- #
        if alpha_first == 0:
            # Alpha-Würfel einmal nachwerfen (explodierend).
            reroll_total, _ = roll_exploding(rng)
            fumble = reroll_total < difficulty
        else:
            fumble = False
    else:
        lucky_candidate = False
        fumble = False

    # --- Gesamterfolg + Verdoppelung --------------------------------------- #
    successes = raw_successes
    is_success = successes >= threshold

    if lucky_candidate and is_success:
        is_lucky = True
        successes = raw_successes * 2          # Erfolge verdoppeln

    if fumble and not is_success:
        is_fumble = True

    return RollResult(
        difficulty=difficulty,
        threshold=threshold,
        successes=successes,
        raw_successes=raw_successes,
        is_success=is_success,
        is_lucky=is_lucky,
        is_fumble=is_fumble,
        alpha_first=alpha_first,
        alpha_total=alpha_total,
        die_totals=die_totals,
    )
