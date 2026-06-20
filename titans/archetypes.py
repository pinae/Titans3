"""
archetypes.py — Die sieben spielbaren Archetypen.

Jeder Eintrag bündelt: Combatant-Werte, Signatur-Deck und Standardtaktik
(reserve_dodge / kite). Startwerte sind bewusste Schätzungen für etwa gleiches
Power-Level; Balance wird per Turnier-Simulation justiert.

Designabsicht (Schere-Stein-Papier, nicht 'einer ist besser'):
  Nahkampf-Brecher (Barbar) schlägt zerbrechliche Fernkämpfer beim Anschluss.
  Fernkämpfer (Bogen/Schleuder) schlagen langsame Nahkämpfer durch Kiten.
  Schnelle Nahkämpfer (Mönch/Fechter) schließen schnell auf und stören Fernkampf.
  Tank (Kämpfer) überdauert, verliert aber gegen reine Burst-/Kite-Strategien.
  Granatwerfer/Kämpfer entfalten sich v.a. im Teamkampf (Fläche/Gruppentaktik).
"""
from __future__ import annotations
from .entities import Combatant, ATTRIBUTES
from .hexgrid import Hex
from .cards import Card


def _attrs(**kw):
    d = {a: 3 for a in ATTRIBUTES}
    d.update(kw)
    return d


def _basics(n_attack=2, n_react=1):
    out = []
    for _ in range(n_attack):
        out.append(Card("Hieb", cost=5, role="attack",
                        text="Standardangriff."))
    for _ in range(n_react):
        out.append(Card("Ausweichen", cost=5, role="reaction",
                        difficulty_bonus=2, reaction_trigger="on_attacked",
                        text="Reaktion: +2 Schwierigkeit."))
    return out


# --------------------------------------------------------------------------- #
#  Decks je Archetyp
# --------------------------------------------------------------------------- #
def deck_kaempfer():
    return [
        Card("Schildblock", cost=5, role="reaction", difficulty_bonus=3,
             success_reduction=2, reaction_trigger="on_attacked",
             text="Reaktion: +3 Schwierigkeit, -2 Erfolge. Starker Block."),
        Card("Schildblock", cost=5, role="reaction", difficulty_bonus=3,
             success_reduction=2, reaction_trigger="on_attacked"),
        Card("Schildstoß", cost=5, role="attack", success_bonus=1,
             text="Stoß mit dem Schild. +1 Erfolg."),
        Card("Formationshieb", cost=6, role="attack", success_bonus=1,
             text="Kontrollierter Hieb. +1 Erfolg."),
    ] + _basics(2, 1)


def deck_fechter():
    return [
        Card("Finte", cost=4, role="attack", difficulty_mod=-2,
             text="Täuschung: -3 Schwierigkeit dieses Angriffs."),
        Card("Schneller Hieb", cost=4, role="attack", pool_bonus=-1,
             text="Flink und günstig. -1 Würfel."),
        Card("Schneller Hieb", cost=4, role="attack", pool_bonus=-1),
        Card("Ausweichen", cost=4, role="reaction", difficulty_bonus=2,
             reaction_trigger="on_attacked", text="Reaktion: +2 Schwierigkeit."),
        Card("Riposte", cost=4, role="attack", success_bonus=1, difficulty_mod=-1,
             text="Antwortstoß nach der Parade. +1 Erfolg, -1 Schwierigkeit."),
    ] + _basics(2, 1)


def deck_barbar():
    return [
        Card("Wuchtschlag", cost=7, role="attack", success_bonus=2,
             text="Schwerer Schlag. +2 Erfolge."),
        Card("Wuchtschlag", cost=7, role="attack", success_bonus=2),
        Card("Zweihand-Schwung", cost=8, role="attack", aoe_radius=1,
             splash_penalty=1, text="Breiter Schwung: trifft auch Nachbarn (-1)."),
        Card("Raserei", cost=4, role="attack", pool_bonus=2, difficulty_mod=2,
             text="Wilder Angriff: +2 Würfel, aber +2 Schwierigkeit (ungenau)."),
    ] + _basics(2, 0)


def deck_moench():
    return [
        Card("Schlagflut", cost=4, role="attack", pool_bonus=-1,
             text="Schnelle Schläge. Günstig, -1 Würfel."),
        Card("Schlagflut", cost=4, role="attack", pool_bonus=-1),
        Card("Schlagflut", cost=4, role="attack", pool_bonus=-1),
        Card("Ausweichen", cost=4, role="reaction", difficulty_bonus=3,
             reaction_trigger="on_attacked", text="Reaktion: +3 Schwierigkeit."),
        Card("Fußfeger", cost=4, role="attack", success_bonus=1,
             text="Fegt die Beine weg. +1 Erfolg."),
    ] + _basics(1, 1)


def deck_bogen():
    return [
        Card("Gezielter Schuss", cost=6, role="attack", difficulty_mod=-3,
             text="Präzise: -3 Schwierigkeit (durchdringt Deckung/Rüstung)."),
        Card("Gezielter Schuss", cost=6, role="attack", difficulty_mod=-3),
        Card("Schnellschuss", cost=4, role="attack", pool_bonus=-1,
             text="Schneller Schuss. -1 Würfel."),
        Card("Ausweichschritt", cost=4, role="reaction", difficulty_bonus=2,
             reaction_trigger="on_attacked", text="Reaktion: +2 Schwierigkeit."),
    ] + _basics(2, 0)


def deck_schleuder():
    return [
        Card("Steinhagel", cost=4, role="attack",
             text="Schneller, billiger Wurf."),
        Card("Steinhagel", cost=4, role="attack"),
        Card("Steinhagel", cost=4, role="attack"),
        Card("Zielwurf", cost=4, role="attack", difficulty_mod=-2,
             text="Sorgfältiger Wurf: -2 Schwierigkeit."),
    ] + _basics(2, 0)


def deck_granate():
    return [
        Card("Granate", cost=6, role="attack", aoe_radius=1, splash_penalty=0,
             text="Wurf mit Flächenschaden: trifft Ziel und alle Nachbarn voll."),
        Card("Granate", cost=6, role="attack", aoe_radius=1, splash_penalty=0),
        Card("Splitterbombe", cost=7, role="attack", aoe_radius=2, splash_penalty=2,
             text="Großer Radius (2), aber Splash -2."),
        Card("Schnellwurf", cost=4, role="attack", pool_bonus=-1,
             text="Schneller Wurf. -1 Würfel."),
    ] + _basics(2, 0)


# --------------------------------------------------------------------------- #
#  Archetyp-Registry:  name -> (Combatant-Bauer, Deck-Bauer, Taktik)
# --------------------------------------------------------------------------- #
def _make(name, team, pos, **kw):
    base = dict(attack_skill=5, armor=3, base_defense=2, attack_range=1,
                is_important=True)
    base.update(kw)
    attrs = base.pop("attrs")
    return Combatant(name=name, team=team, attributes=attrs, pos=pos, **base)


ARCHETYPES = {
    # name:        (werte-dict,                                              deck,           taktik)
    "Kaempfer":  (dict(attrs=_attrs(Konstitution=12, Schnelligkeit=9, Staerke=6),
                       attack_skill=6, armor=6, base_defense=2, attack_range=1),
                  deck_kaempfer, dict(reserve_dodge=True, kite=False)),

    "Fechter":   (dict(attrs=_attrs(Konstitution=8, Schnelligkeit=10, Geschicklichkeit=7),
                       attack_skill=6, armor=2, base_defense=2, attack_range=1),
                  deck_fechter, dict(reserve_dodge=True, kite=False)),

    "Barbar":    (dict(attrs=_attrs(Konstitution=13, Schnelligkeit=8, Staerke=8),
                       attack_skill=8, armor=2, base_defense=2, attack_range=1),
                  deck_barbar, dict(reserve_dodge=False, kite=False)),

    "Moench":    (dict(attrs=_attrs(Konstitution=8, Schnelligkeit=10, Geschicklichkeit=6),
                       attack_skill=6, armor=1, base_defense=3, attack_range=1,
                       move_per_hex=1),
                  deck_moench, dict(reserve_dodge=True, kite=False)),

    "Bogen":     (dict(attrs=_attrs(Konstitution=10, Schnelligkeit=9, Geschicklichkeit=6),
                       attack_skill=7, armor=1, base_defense=2, attack_range=6),
                  deck_bogen, dict(reserve_dodge=True, kite=True)),

    "Schleuder": (dict(attrs=_attrs(Konstitution=7, Schnelligkeit=10, Geschicklichkeit=4),
                       attack_skill=4, armor=0, base_defense=2, attack_range=4),
                  deck_schleuder, dict(reserve_dodge=False, kite=True)),

    "Granate":   (dict(attrs=_attrs(Konstitution=10, Schnelligkeit=9, Geschicklichkeit=5),
                       attack_skill=6, armor=2, base_defense=2, attack_range=4),
                  deck_granate, dict(reserve_dodge=False, kite=True)),
}


def build(name, team, pos):
    vals, deck_fn, tactic = ARCHETYPES[name]
    c = _make(name, team, pos, **vals)
    return c, deck_fn(), tactic
