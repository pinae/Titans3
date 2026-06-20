"""
engine.py — Die Kampf-Engine.

Setzt die Regeln durch: Initiative, Rundenstruktur, Zeitbudget,
Reaktionsfenster (Ausweichen), Würfelauflösung von Angriffen, Siegbedingung.

Designprinzip: Die Engine ist der EINZIGE Ort, der den Zustand verändert.
Agenten liefern nur Intents. Das hält Regeldurchsetzung an einer Stelle.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

from .entities import Combatant
from .actions import Action, ActionType
from .ruleset import Ruleset
from .dice import success_roll, RollResult
from .hexgrid import distance


@dataclass
class CombatLog:
    """Sammelt Kennzahlen eines Kampfes für die spätere Statistik."""
    rounds: int = 0
    attacks: int = 0
    hits: int = 0
    total_damage: int = 0
    luckies: int = 0
    fumbles: int = 0
    winner: str | None = None
    events: list[str] = field(default_factory=list)

    def log(self, msg: str, verbose: bool):
        if verbose:
            self.events.append(msg)


class CombatEngine:
    def __init__(self, combatants: list[Combatant], rules: Ruleset,
                 rng: np.random.Generator, verbose: bool = False,
                 max_rounds: int = 100, board_radius: int = 6):
        self.combatants = combatants
        self.rules = rules
        self.rng = rng
        self.verbose = verbose
        self.max_rounds = max_rounds
        self.board_radius = board_radius
        self.log = CombatLog()
        for c in combatants:
            c.init_runtime(rules)

    def in_bounds(self, h) -> bool:
        """Hex liegt innerhalb des (sechseckigen) Bretts."""
        return (abs(h.x) + abs(h.y) + abs(h.z)) // 2 <= self.board_radius

    # --------------------------------------------------------------------- #
    #  Hilfsabfragen
    # --------------------------------------------------------------------- #
    def living(self, team: str | None = None) -> list[Combatant]:
        return [c for c in self.combatants if c.alive
                and (team is None or c.team == team)]

    def enemies_of(self, c: Combatant) -> list[Combatant]:
        return [o for o in self.combatants if o.alive and o.team != c.team]

    def occupied(self, exclude: Combatant | None = None) -> set:
        return {c.pos for c in self.combatants if c.alive and c is not exclude}

    def teams_remaining(self) -> set[str]:
        return {c.team for c in self.combatants if c.alive}

    # --------------------------------------------------------------------- #
    #  Initiative
    # --------------------------------------------------------------------- #
    def initiative_order(self) -> list[Combatant]:
        """Höhere Schnelligkeit zuerst; Gleichstand zufällig."""
        living = self.living()
        # Zufalls-Tiebreak über Permutation des RNG
        keys = [(c.speed, self.rng.random()) for c in living]
        order = sorted(range(len(living)), key=lambda i: keys[i], reverse=True)
        return [living[i] for i in order]

    # --------------------------------------------------------------------- #
    #  Auflösung eines Angriffs (inkl. Reaktionsfenster)
    # --------------------------------------------------------------------- #
    def resolve_attack(self, attacker: Combatant, target: Combatant,
                       defender_agent, profile=None, allow_reaction: bool = True) -> None:
        """
        profile: optional cards.AttackProfile. None -> Basis-Angriff.
        allow_reaction: False bei Opportunity-Attacks (nicht abwehrbar).
        """
        from .cards import AttackProfile, DefenseResponse
        rules = self.rules
        self.log.attacks += 1
        if profile is None:
            profile = AttackProfile(cost=rules.base_attack_cost)

        # ---- Reaktionsfenster: Verteidiger darf reagieren (Karte oder Basis) ----
        response: DefenseResponse | None = None
        if allow_reaction and defender_agent is not None:
            response = defender_agent.choose_reaction(self, target, attacker)
            if response is not None and target.budget >= response.cost:
                target.budget -= response.cost
                if response.card is not None and target.deck is not None:
                    target.deck.play(response.card)
                self.log.log(f"    {target.name} reagiert: {response.name}.", self.verbose)
            else:
                response = None  # nicht bezahlbar -> keine Reaktion

        # ---- Schwierigkeit bestimmen
        difficulty = target.defense_difficulty(rules)
        difficulty += profile.difficulty_mod                  # Angriffs-Modifikator
        if response is not None:
            difficulty += response.difficulty_bonus
        # Fernschuss mit benachbartem Feind -> ungenau
        if attacker.attack_range > 1 and rules.ranged_in_melee_penalty:
            if any(distance(attacker.pos, e.pos) <= 1 for e in self.enemies_of(attacker)):
                difficulty += rules.ranged_in_melee_penalty

        # ---- Angreifer-Pool (Basis + Kartenbonus - Wundmalus)
        pool = max(0, attacker.attack_skill + profile.pool_bonus
                   - attacker.pool_malus(rules))

        res: RollResult = success_roll(
            pool=pool, difficulty=difficulty, rng=self.rng,
            threshold=rules.attack_threshold)

        if res.is_lucky:
            self.log.luckies += 1
        if res.is_fumble:
            self.log.fumbles += 1

        # ---- Schaden = Erfolge (+Kartenbonus), dann Reduktionen
        damage = 0
        if res.is_success:
            damage = res.successes + profile.success_bonus
            if response is not None:
                damage = max(0, damage - response.success_reduction)
            if rules.armor_model == "two_layer":
                damage = max(0, damage - rules.armor_soak)

        if damage > 0:
            target.take_damage(damage)
            self.log.hits += 1
            self.log.total_damage += damage
            tag = " ✦LUCKY" if res.is_lucky else ""
            self.log.log(
                f"    {attacker.name} [{profile.name}] -> {target.name}: "
                f"{damage} Schaden (diff={difficulty})"
                f"{tag}  [hp {target.hp}/{target.max_hp}]", self.verbose)
            if not target.alive:
                self.log.log(f"    !! {target.name} fällt.", self.verbose)
        else:
            tag = " ✖PATZER" if res.is_fumble else ""
            self.log.log(
                f"    {attacker.name} [{profile.name}] -> {target.name}: "
                f"kein Schaden (diff={difficulty}){tag}", self.verbose)

        # ---- Flächenschaden: Gegner im Umkreis des Ziels (ohne Reaktion) -----
        if profile.aoe_radius > 0:
            for other in self.enemies_of(attacker):
                if other is target or not other.alive:
                    continue
                if distance(other.pos, target.pos) <= profile.aoe_radius:
                    sdiff = other.defense_difficulty(rules) + profile.difficulty_mod
                    spool = max(0, attacker.attack_skill + profile.pool_bonus
                                - attacker.pool_malus(rules))
                    sres = success_roll(spool, sdiff, self.rng,
                                        threshold=rules.attack_threshold)
                    if sres.is_success:
                        sdmg = max(0, sres.successes + profile.success_bonus
                                   - profile.splash_penalty)
                        if rules.armor_model == "two_layer":
                            sdmg = max(0, sdmg - rules.armor_soak)
                        if sdmg > 0:
                            other.take_damage(sdmg)
                            self.log.total_damage += sdmg
                            self.log.log(
                                f"      ↳ Splash -> {other.name}: {sdmg} Schaden"
                                f"  [hp {other.hp}/{other.max_hp}]", self.verbose)

    # --------------------------------------------------------------------- #
    #  Ausführung einer einzelnen Aktion
    # --------------------------------------------------------------------- #
    def execute(self, action: Action, agents: dict) -> None:
        rules = self.rules
        actor = action.actor

        if action.kind == ActionType.MOVE and action.dest is not None:
            per = actor.move_per_hex if actor.move_per_hex is not None \
                else rules.move_cost_per_hex
            cost = distance(actor.pos, action.dest) * per
            if action.disengage:
                cost += rules.disengage_surcharge
            if cost <= actor.budget:
                old = actor.pos
                actor.budget -= cost
                actor.pos = action.dest
                # --- Opportunity-Attacks: Nahkämpfer, deren Reichweite wir verlassen ---
                if rules.opportunity_attacks and not action.disengage:
                    leaving = [e for e in self.enemies_of(actor)
                               if e.attack_range == 1
                               and distance(old, e.pos) <= e.attack_range
                               and distance(action.dest, e.pos) > e.attack_range]
                    for e in leaving:
                        ea = agents.get(id(e))
                        if (ea is not None and e.budget >= rules.oa_cost
                                and ea.wants_opportunity_attack(self, e, actor)):
                            e.budget -= rules.oa_cost
                            self.log.log(f"    {e.name} nutzt Gelegenheit "
                                         f"(Opportunity-Attack) auf {actor.name}!",
                                         self.verbose)
                            # OA ist nicht abwehrbar (allow_reaction=False)
                            self.resolve_attack(e, actor, None, allow_reaction=False)
                            if not actor.alive:
                                return

        elif action.kind == ActionType.ATTACK and action.target is not None:
            base_cost = actor.attack_cost if actor.attack_cost is not None \
                else rules.base_attack_cost
            cost = action.profile.cost if action.profile is not None else base_cost
            if actor.budget >= cost:
                actor.budget -= cost
                if action.card is not None and actor.deck is not None:
                    actor.deck.play(action.card)   # Angriffskarte ablegen
                defender_agent = agents.get(id(action.target))
                self.resolve_attack(actor, action.target, defender_agent,
                                    profile=action.profile)

        elif action.kind == ActionType.DISCARD and action.card is not None:
            cost = getattr(action.card, "discard_cost", 0)
            if actor.budget >= cost and actor.deck is not None:
                actor.budget -= cost
                actor.deck.discard_card(action.card)
                self.log.log(f"    {actor.name} legt {action.card.name} ab "
                             f"(Kosten {cost}).", self.verbose)

        elif action.kind == ActionType.PASS:
            # Bewusst nichts tun: restliches Budget BLEIBT erhalten,
            # damit der Charakter auf gegnerischen Zügen reagieren kann.
            pass

    # --------------------------------------------------------------------- #
    #  Hauptschleife
    # --------------------------------------------------------------------- #
    def run(self, agents: dict) -> CombatLog:
        """
        agents: dict gemappt von id(combatant) -> Agent-Objekt.
        """
        for rnd in range(1, self.max_rounds + 1):
            self.log.rounds = rnd

            # Budget auffrischen + Handkarten nachziehen
            for c in self.living():
                c.budget = c.speed
                if c.deck is not None:
                    c.deck.refill_hand(self.rules.hand_size)

            for actor in self.initiative_order():
                if not actor.alive:
                    continue
                agent = agents[id(actor)]
                # Agent agiert, solange er will und Budget hat
                while actor.alive and actor.budget > 0:
                    action = agent.choose_action(self, actor)
                    if action is None or action.kind == ActionType.PASS:
                        break
                    self.execute(action, agents)
                    if len(self.teams_remaining()) <= 1:
                        break
                if len(self.teams_remaining()) <= 1:
                    break

            if len(self.teams_remaining()) <= 1:
                break

        remaining = self.teams_remaining()
        self.log.winner = remaining.pop() if len(remaining) == 1 else "draw"
        return self.log
