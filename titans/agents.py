"""
agents.py — Taktische Agenten (reichweiten- und kartenbewusst).

Interface (bereit für GA/RL später):
    choose_action(engine, actor) -> Action
    choose_reaction(engine, me, attacker) -> DefenseResponse | None

Parameter:
    reserve_dodge : hält Budget für Reaktionen zurück (Defensive).
    kite          : Fernkämpfer weichen vor Nahkampfdrohungen zurück.
    use_cards     : nutzt das Deck (CardAgent) statt nur Basis-Aktionen.
"""
from __future__ import annotations

from .actions import Action, ActionType
from .entities import Combatant
from .hexgrid import distance
from .cards import DefenseResponse


def _enemy_threat_reach(e: Combatant, base_attack_cost: int) -> int:
    """Wie weit ein Gegner sich bewegen und trotzdem angreifen kann."""
    per = e.move_per_hex if e.move_per_hex is not None else 1
    move_hexes = max(0, (e.speed - base_attack_cost)) // max(1, per)
    return e.attack_range + move_hexes


class Agent:
    def choose_action(self, engine, actor): raise NotImplementedError
    def choose_reaction(self, engine, me, attacker): return None
    def wants_opportunity_attack(self, engine, me, mover): return False


class TacticalAgent(Agent):
    def __init__(self, reserve_dodge: bool = True, kite: bool = False,
                 use_cards: bool = False, skirmish: bool = False):
        self.reserve_dodge = reserve_dodge
        self.kite = kite
        self.use_cards = use_cards
        self.skirmish = skirmish    # Nahkampf: nach Treffer aus der Reichweite zurück

    # ---- Wahrnehmung ------------------------------------------------------- #
    def _nearest_enemy(self, engine, actor):
        es = engine.enemies_of(actor)
        return min(es, key=lambda e: distance(actor.pos, e.pos)) if es else None

    def _nearest_threat(self, engine, actor, base_cost):
        """Nächster Gegner, der uns nächste Runde erreichen könnte."""
        best, best_slack = None, 999
        for e in engine.enemies_of(actor):
            slack = distance(actor.pos, e.pos) - _enemy_threat_reach(e, base_cost)
            if slack < best_slack:
                best, best_slack = e, slack
        return best, best_slack  # slack<=0 -> bedroht

    def _free_neighbors(self, engine, actor):
        occ = engine.occupied(exclude=actor)
        return [h for h in actor.pos.neighbors()
                if engine.in_bounds(h) and h not in occ]

    def _provokes(self, engine, actor, dest):
        """Verlässt dieser Schritt die Reichweite eines Nahkämpfers (-> OA)?"""
        return any(e.attack_range == 1
                   and distance(actor.pos, e.pos) <= 1
                   and distance(dest, e.pos) > 1
                   for e in engine.enemies_of(actor))

    # ---- Kartenwahl -------------------------------------------------------- #
    def _best_attack_card(self, actor, budget):
        if actor.deck is None:
            return None
        cards = [c for c in actor.deck.hand_by_role("attack") if c.cost <= budget]
        if not cards:
            return None
        def val(c):
            return (c.success_bonus + 0.5 * c.pool_bonus - 0.3 * c.difficulty_mod
                    + 1.5 * c.aoe_radius)
        return max(cards, key=val)

    def _best_reaction_card(self, actor, budget):
        if actor.deck is None:
            return None
        cards = [c for c in actor.deck.hand_by_role("reaction") if c.cost <= budget]
        if not cards:
            return None
        return max(cards, key=lambda c: c.difficulty_bonus + c.success_reduction)

    # ---- Entscheidung ------------------------------------------------------ #
    def choose_action(self, engine, actor: Combatant):
        rules = engine.rules
        target = self._nearest_enemy(engine, actor)
        if target is None:
            return Action(ActionType.PASS, actor)

        # Mindest-Angriffskosten in der Hand (für die Reserve-Entscheidung)
        base_atk = actor.attack_cost if actor.attack_cost is not None \
            else rules.base_attack_cost
        cheapest = base_atk
        if self.use_cards and actor.deck is not None:
            atk = actor.deck.hand_by_role("attack")
            if atk:
                cheapest = min(cheapest, min(c.cost for c in atk))

        threatened = self._nearest_threat(engine, actor, rules.base_attack_cost)[1] <= 1
        reserve = rules.base_dodge_cost if (self.reserve_dodge and threatened) else 0
        # Niemals so reservieren, dass kein Angriff mehr möglich ist.
        if reserve and actor.budget - reserve < cheapest:
            reserve = 0
        spendable = actor.budget - reserve

        # Fluch ablegen, wenn klarer Überschuss
        if self.use_cards and actor.deck is not None:
            curses = actor.deck.hand_by_role("curse")
            if curses and spendable - curses[0].discard_cost >= rules.base_attack_cost:
                return Action(ActionType.DISCARD, actor, card=curses[0],
                              name=curses[0].name)

        R = actor.attack_range
        d = distance(actor.pos, target.pos)
        in_range = d <= R
        per = actor.move_per_hex if actor.move_per_hex is not None \
            else rules.move_cost_per_hex

        # --- Kiting: vor Nahkampfdrohung zurückweichen ---------------------- #
        if self.kite and R > 1:
            threat, slack = self._nearest_threat(engine, actor, rules.base_attack_cost)
            if threat is not None and slack <= 0 and spendable >= per:
                # Feld wählen: max Abstand zur Drohung, Ziel bleibt in Reichweite
                cand = [h for h in self._free_neighbors(engine, actor)
                        if distance(h, target.pos) <= R]
                if cand:
                    best = max(cand, key=lambda h: distance(h, threat.pos))
                    if distance(best, threat.pos) > distance(actor.pos, threat.pos):
                        dis = (rules.opportunity_attacks and self._provokes(engine, actor, best)
                               and spendable >= per + rules.disengage_surcharge)
                        return Action(ActionType.MOVE, actor, dest=best,
                                      disengage=dis, name="Kiten")

        # --- Skirmish (Nahkampf): nach Treffer aus der Reichweite zurück ----- #
        if self.skirmish and R == 1 and in_range:
            faster = actor.speed > target.speed
            move_reserve = per  # ein Schritt genügt, um Reichweite 1 zu verlassen
            if spendable >= base_atk + move_reserve:
                # Genug Budget: erst treffen (Rückzug kommt im nächsten Aufruf)
                pass
            elif faster and spendable >= move_reserve:
                # Schon getroffen / kein Budget mehr für Angriff -> heraustreten
                cand = [h for h in self._free_neighbors(engine, actor)
                        if distance(h, target.pos) > target.attack_range]
                if cand:
                    best = max(cand, key=lambda h: distance(h, target.pos))
                    dis = (rules.opportunity_attacks and self._provokes(engine, actor, best)
                           and spendable >= move_reserve + rules.disengage_surcharge)
                    return Action(ActionType.MOVE, actor, dest=best,
                                  disengage=dis, name="Heraustreten")

        # --- Angriff, wenn in Reichweite ------------------------------------ #
        if in_range:
            if self.use_cards:
                card = self._best_attack_card(actor, spendable)
                if card is not None:
                    return Action(ActionType.ATTACK, actor, target=target,
                                  profile=card.to_attack_profile(), card=card,
                                  name=card.name)
            if spendable >= rules.base_attack_cost:
                return Action(ActionType.ATTACK, actor, target=target,
                              name="Basis-Angriff")
            return Action(ActionType.PASS, actor)

        # --- Sonst aufschließen --------------------------------------------- #
        cand = self._free_neighbors(engine, actor)
        if not cand:
            return Action(ActionType.PASS, actor)
        nxt = min(cand, key=lambda h: distance(h, target.pos))
        if distance(nxt, target.pos) >= d:      # kein Fortschritt möglich
            return Action(ActionType.PASS, actor)
        if spendable >= per:
            return Action(ActionType.MOVE, actor, dest=nxt, name="Schritt")
        return Action(ActionType.PASS, actor)

    def choose_reaction(self, engine, me: Combatant, attacker: Combatant):
        rules = engine.rules
        if self.use_cards:
            card = self._best_reaction_card(me, me.budget)
            if card is not None:
                return card.to_defense_response()
        if self.reserve_dodge and me.budget >= rules.base_dodge_cost:
            return DefenseResponse(cost=rules.base_dodge_cost,
                                   difficulty_bonus=rules.dodge_difficulty_bonus,
                                   name="Basis-Ausweichen")
        return None

    def wants_opportunity_attack(self, engine, me: Combatant, mover: Combatant):
        # Nahkämpfer nutzen die Gelegenheit, wenn sie Budget haben.
        return me.attack_range == 1 and me.budget >= engine.rules.oa_cost


# Bequeme Aliase (rückwärtskompatibel)
class MeleeAgent(TacticalAgent):
    def __init__(self, reserve_dodge: bool = True, kite: bool = False):
        super().__init__(reserve_dodge=reserve_dodge, kite=kite, use_cards=False)


class CardAgent(TacticalAgent):
    def __init__(self, reserve_dodge: bool = True, kite: bool = False):
        super().__init__(reserve_dodge=reserve_dodge, kite=kite, use_cards=True)
