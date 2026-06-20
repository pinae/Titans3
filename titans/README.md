# Titans — Kampfsimulation (v1)

Modulare Engine zum Testen von Regelvarianten des Titans-Kampfsystems.

## Schnellstart
```
python run_demo.py
```

## Architektur (jede Datei ein klarer Zweck)

| Datei | Zweck |
|---|---|
| `titans/dice.py` | W10-Kern: Explosion bei 9, Erfolgswurf, Alpha-Würfel, Lucky/Patzer. Kennt keine Kampfregeln. |
| `titans/ruleset.py` | **Zentrale Stellschrauben.** Hier ändern, um Regelideen zu testen (Rüstungsmodell, HP-Modell, Wunden, Kosten ...). |
| `titans/hexgrid.py` | Hex-Koordinaten (Cube), Distanz, Nachbarn, Bewegung. |
| `titans/entities.py` | Combatant: Attribute, HP, Budget, Zustände, abgeleitete Werte. |
| `titans/actions.py` | Aktions-Intents (Angriff, Bewegung, Ausweichen, Passen). |
| `titans/engine.py` | Setzt Regeln durch: Initiative, Runden, Budget, Reaktionsfenster, Würfelauflösung. Einziger Ort, der Zustand verändert. |
| `titans/agents.py` | Taktik. Schmales Interface (`choose_action`, `choose_reaction`), bereit für GA/RL später. |
| `titans/cards.py` | Karten- und Effektmodell (Angriff/Reaktion/Fluch) + gemeinsames Starterdeck. |
| `titans/deck.py` | Deck-Mechanik: Nachziehstapel, Hand, Ablage, Mischen, Fluch-Einschleusung. |
| `titans/scenarios.py` | Archetypen (goblin/knight/elite) und Szenario-Builder. |
| `titans/simulate.py` | Batch-Runner: tausende Kämpfe, aggregierte Statistik, optionale Decks. |

## Eine neue Regelidee testen
1. Parameter in `ruleset.py` ergänzen/ändern (z.B. `armor_model`, `hp_multiplier`).
2. Falls nötig, die Logik in `engine.py` (Auflösung) oder `entities.py` (abgeleitete Werte) erweitern.
3. `simulate.run_batch(...)` mit dem neuen Ruleset laufen lassen und Kennzahlen vergleichen.

## Bekannte Vereinfachungen (bewusst, für v1)
- Reaktionsfenster: Ausweichen + Reaktionskarten (Parade/Deckung). Weitere Trigger erweiterbar.
- Karten/Deck: Angriff, Reaktion, Fluch implementiert. Cleave/Buff/Bewegungskarten als nächste Stufe.
- Agenten sind regelbasiert (kein GA/RL — Sandbox hat kein PyTorch).
- Aggregierte Trefferquote mischt Held- und Gegnerangriffe (separate Tracker = nächster Schritt).

## Karten/Deck
- Gemeinsames Level-1-Starterdeck in `cards.starter_deck()` (lehrt die Grammatik).
- Decks werden über `simulate.run_batch(..., hero_deck_factory=...)` zugewiesen.
- Fluchkarten via `cards.curse_card()`; `deck.inject(card)` schleust sie ein.
- Basis-Angriff/-Ausweichen bleiben immer verfügbar (Sicherheitsnetz).


## Archetypen & Turnier (neu)
- `titans/archetypes.py` — 7 Archetypen (Werte + Signatur-Deck + Taktik) in einer Registry.
- `titans/tournament.py` — `duel_matrix()` (1v1-Siegmatrix) und `team_winrate()` (NvN).
- Engine kann jetzt: Fernkampf (`attack_range`), begrenztes Brett (`board_radius`),
  Flächenschaden (`aoe_radius`/`splash_penalty`), Kiting (Agenten-Flag `kite`).

### Balance-Stand (nach 4 Tuning-Runden)
- 1v1-Spannweite der Mittel-Siegraten von 70 -> 47 Prozentpunkte gedrückt.
- Kämpfer & Granate sind BEWUSST 1v1-schwach, im Team aber stark (3v3-Test bestätigt).
- Offene Stellhebel: Höhe der Reaktionsboni (sehr sensibel), AoE-Stärke gegen Cluster.


## Opportunity-Attacks & Disengage (neu)
- `ruleset.opportunity_attacks` (Standard an): Verlassen der Nahkampfreichweite
  eines Nahkämpfers provoziert einen freien Angriff, bezahlt als Reaktion (`oa_cost`).
- `disengage_surcharge`: Extra-Budget, um gefahrlos zu lösen (keine OA).
- `ranged_in_melee_penalty`: Schwierigkeits-Malus für Fernschuss mit Feind benachbart.
- Wirkung (gemessen): OA verschiebt Macht zu klebrigem Nahkampf und bestraft Kiten.
  -> Fernkämpfer müssen bei aktiver OA leicht hochgezogen werden, damit die Balance hält.
- Designentscheidung offen: Disengage als kleiner Budget-Aufschlag (aktuell) ODER
  als 'diese Runde kein Angriff' (D&D-Modell). Beide im Code leicht umsetzbar.
