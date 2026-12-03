"""ScramblyChain, a terminal word-chain fight with optional live OpenAI play."""

import argparse
import json
import random
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from getpass import getpass
from pathlib import Path

from chain_ko_model import BOSS_PROMPT, CARD_PROMPT, REVIEW_PROMPT, LiveModel, ModelError, load_api_key


MAX_HP = 50
MAX_HINTS = 5
GAME_MODES = ("classic", "endless")
ENDLESS_BOSS_HP_STEP = 5
ENDLESS_RECOVERY = 15
ENDLESS_KO_BONUS = 100
POISON_TURNS = 2
START_WORDS = ("arena", "claws", "clear", "coral", "flare", "frost", "hero", "palm", "rain", "soap")
STARTER_TILES = ("castle", "forest", "master", "plates", "stones", "stripe")
TILE_WEIGHTS = {
    "a": 10, "b": 2, "c": 3, "d": 5, "e": 13, "f": 2, "g": 3, "h": 4,
    "i": 8, "j": 1, "k": 2, "l": 5, "m": 3, "n": 7, "o": 9, "p": 3,
    "q": 1, "r": 8, "s": 6, "t": 8, "u": 5, "v": 2, "w": 3, "x": 1,
    "y": 3, "z": 1,
}
EFFECT_LIMITS = {
    "damage": 15, "heal": 14, "shield": 14, "stun": 1, "poison": 4,
    "shatter": 12, "cleanse": 0, "tiles": 10, "steal": 6, "swap_hp": 0,
}
WILD_THEMES = ("a broken claw machine", "a time loop", "a goblin delivery", "gravity", "a mirror maze")
WORD_THEMES = WILD_THEMES + (
    "a ghost train", "a faulty vending machine", "an echo chamber",
    "a rooftop thunderstorm", "a pocket dimension", "a stage magician",
)
BOSS_CARD_WORDS = ("dragon", "freeze", "heal", "shield", "venom", "rust", "cleanse", "mirror")

# The boss uses the built-in bank. Players can also use the system
# dictionary on machines that ship one.
WORD_BANK = set("""
    ace act age air ale ant ape art apple alert angel arena arise amber altar
    bad bag bar bat bay bed bee bet bid bit bow box bus bake bead bear beat bell
    belt bend best blade blast blend blind block bloom board brain brave bread
    cab can cap car cat cob cod cop cot cow cub cut cake calm cape cart case cast
    cave chain clash claws clean clear cloud coast coral craft crate crown
    dab dam day den dew did dig dip dog dot dry dug drum dusk daisy dance draft
    dream dress drift drive drawn
    ear eat eel egg elf elk elm end era eve eye earn east echo edge else empty
    earth eagle event extra exact
    fan far fat fax fed few fig fin fit fix fly fog fox fun face fact fade fail
    fall fame fare fast fern fire fish flame flare flash fleet float frost fruit
    gap gas gel gem get gig gin god got gum gut gale game gate gear germ
    ghost giant glass glove grace grade grain grape grass great green grind
    ham has hat hay hem hen her hey hid hip hit hog hot hub hug hut hail hair
    hall halt hard hare harm harp hash hate heap heat hero habit heart hinge
    ice icy ill imp ink inn ion ire ivy idea idle inch into iced inset irony
    ivory island invite ignite insect
    jab jam jar jaw jay jet jig job jog jot joy jut jade jail jazz jean jest jolt
    judge juice jolly jumbo jumpy jacket
    keg ken key kid kin kit kite kick kiln kind king kiss knee knit knot
    kayak kneel knife knock kitten keeper
    lab lag lap law lax lay led leg let lid lie lip lit log lot low lug
    lace lake lamb lamp land lane last late leaf lean left lend lift lime line
    lion list live loaf loan loft lone long lord lore loud lucky light lemon
    mad man map mat may men met mew mix mob mop mud mug mace made mail main
    male mane mare mark mart mash mask mast mate maze meal mean meat meet melt
    mesh metal medal melon maker maple march match master meadow
    nab nag nap nay net new nib nil nip nit nod nor not now nub nut nail name
    near neat neck need nest news next nice nine node none nose note nerve night
    noble noise north novel needle
    oak oat odd ode off oil old one opt orb ore our out owe owl own oath oboe
    odds omen omit once onto ooze open oval oven over ocean olive orbit otter
    pad pal pan pat paw pay pea pen pet pie pig pin pip pit pod pop pot pub pun
    pace pack pact page paid pail pain pair pale palm pane pant pare park part
    paste peach pearl plane plant plate plain plank polar power prime prism
    qat quad quay quid quip quit quiz quack quail quake quart queen query quest
    queue quick quiet quilt quite quote
    rag ram ran rap rat raw ray red rib rid rim rip rob rod rot row rub rug run
    raft rage raid rail rain rake ramp rang rank rant rare rash rate read real
    ream reap rear reed reef rent rest rice ride ring rinse reach react roast
    robot round route royal
    sac sad sag sap sat saw say sea see set sew she shy sip sir sit six ski sky
    sly sob sod son sow soy spa spy sty sum sun sap sage sail sale salt same
    sand sane sash sate save seam sear seal seat seed seen sere sent shin
    shoe shot show slam slap slat sled slim slip slit slot slow slug slum snap
    snow soak soar soap soda soft soil sold sole some sort sown span spar spat
    spin spit spot stab stag star stay stem step stew stir stop stow stray
    scale scare scent shade shark spear smear smart stare steam steel stone storm
    stack stage stake stale stare stark start stash strap stream streak
    tab tag tan tap tar tax tea ten the tie tin tip toe ton too top tow toy tub
    tug two tack tail take tale tall tame tang tank tape tarp tart task teal
    team tear teat teem tell tend tent term test text tide tidy tier tile till
    tilt time tine tint tire toad toil toll tomb tone took torn tote tour town
    trap treat trail train trick truck trail tulip turtle
    ump urn use undo unit unto upon urge used user ultra uncle uncut under
    union unity unite unfair uneven
    van vat vet vex via vie vim vow vane vary vase vast veer veil vein vent
    verb very vest veto view vine visa void vole volt vote value valve vapor
    video venom violet victory
    wad wag wan war was wax way web wed wee wet who why wig win wit woe won
    wow wake walk wall wand wane want ward ware warm warn warp wart wash wasp
    wave weak wean wear weed week weep weld well went were west what when
    wind wine wing wire wise wish wolf wood wool word work worm worn worry
    white watch water wedge weave whale wheel where while whole world wrist
    xenon xeric xylem xylene xylitol
    yak yam yap yaw yea yen yes yet yew you yuck yard yarn yawn yeah year yell
    yelp yoga yoke yolk your yacht yearn yeast yield young yellow
    zag zap zen zig zip zoo zeal zero zest zinc zing zone zoom zebra zesty
    zipper zodiac zombie
""".split())


@dataclass
class Fighter:
    name: str
    hp: int = MAX_HP
    tiles: Counter[str] = field(default_factory=Counter)
    cards: Counter[str] = field(default_factory=Counter)
    shield: int = 0
    stunned: bool = False
    poison_damage: int = 0
    poison_turns: int = 0
    max_hp: int = MAX_HP

    def damage(self, amount: int) -> tuple[int, int]:
        blocked = min(self.shield, amount)
        self.shield -= blocked
        lost = min(self.hp, amount - blocked)
        self.hp -= lost
        return lost, blocked

    def heal(self, amount: int) -> int:
        restored = min(amount, self.max_hp - self.hp)
        self.hp += restored
        return restored


@dataclass(frozen=True)
class Effect:
    kind: str
    target: str
    low: int = 0
    high: int = 0


@dataclass
class EndlessRun:
    wave: int = 1
    score: int = 0
    bosses_defeated: int = 0
    lowest_boss_hp: int = MAX_HP

    def state(self) -> dict:
        return {"wave": self.wave, "score": self.score, "bosses_defeated": self.bosses_defeated}


@dataclass
class Match:
    rng: random.Random
    model: LiveModel | None = None
    round_number: int = 1
    history: list[dict] = field(default_factory=list)
    quiet: bool = False
    hints_left: int = MAX_HINTS
    endless: EndlessRun | None = None

    def say(self, message: str, *, flush: bool = False) -> None:
        if not self.quiet:
            print(message, flush=flush)

    def record(self, event: str, fighter: Fighter, **details) -> None:
        if self.endless:
            details["wave"] = self.endless.wave
        self.history.append({"round": self.round_number, "event": event, "actor": fighter.name, **details})

    def score_boss(self, boss: Fighter) -> None:
        run = self.endless
        if run is None or boss.hp >= run.lowest_boss_hp:
            return
        run.score += run.lowest_boss_hp - boss.hp
        run.lowest_boss_hp = boss.hp
        if not boss.hp:
            run.bosses_defeated += 1
            run.score += ENDLESS_KO_BONUS
            self.record("boss_defeated", boss, score=run.score)
            self.say(f"  Boss {run.wave} defeated. Score {run.score}.")

    def context(self, actor: Fighter, opponent: Fighter, chain: str) -> dict:
        previous_cards = [
            {key: event[key] for key in ("round", "actor", "word", "model_output", "applied")}
            for event in self.history
            if event["event"] == "card" and event["source"] == "llm"
        ]
        return {
            "round": self.round_number,
            "chain": chain,
            "caster": fighter_state(actor),
            "opponent": fighter_state(opponent),
            "previous_cards": previous_cards[-4:],
        }


# Offline play and API fallbacks sample these presets independently of the cue.
IMPROVISED_EFFECTS = (
    ("Echo", (Effect("damage", "opponent", 6, 11),)),
    ("Decoy", (Effect("stun", "opponent"), Effect("tiles", "self", 2, 4))),
    ("Bramble Snare", (Effect("poison", "opponent", 2, 4),)),
    ("Mirror Wall", (Effect("shield", "self", 6, 10),)),
    ("Static Pickpocket", (Effect("steal", "opponent", 3, 6),)),
    ("Embrace", (Effect("heal", "self", 4, 8), Effect("shield", "self", 2, 5))),
    ("Glass Breaker", (Effect("shatter", "opponent", 6, 12), Effect("damage", "opponent", 3, 5))),
    ("Clean Slate", (Effect("cleanse", "self"), Effect("shield", "self", 3, 6))),
)
WILD_EFFECTS = (
    ("Pocket Lightning", (Effect("damage", "opponent", 7, 15),)),
    ("Power Failure", (Effect("stun", "opponent"),)),
    ("Wrong Address", (Effect("shield", "opponent", 6, 13),)),
    ("Friendly Fire", (Effect("damage", "self", 5, 12),)),
    ("Banana Peel", (Effect("stun", "self"),)),
    ("First Aid", (Effect("heal", "self", 7, 13),)),
    ("Generous Mistake", (Effect("heal", "opponent", 6, 13),)),
    ("Double Trouble", (Effect("damage", "self", 5, 10), Effect("damage", "opponent", 5, 10))),
    ("Magnet Spill", (Effect("steal", "opponent", 3, 6),)),
    ("Body Swap", (Effect("swap_hp", "self"),)),
    ("Letter Jackpot", (Effect("tiles", "self", 6, 10),)),
    ("Protection Racket", (Effect("shield", "self", 7, 12), Effect("stun", "self"))),
    ("Bad Air", (Effect("poison", "self", 2, 3), Effect("poison", "opponent", 3, 4))),
    ("Venom Delivery", (Effect("poison", "opponent", 3, 4),)),
    ("Rust Storm", (Effect("shatter", "opponent", 6, 12), Effect("damage", "opponent", 3, 6))),
    ("Clean Break", (Effect("cleanse", "self"), Effect("shield", "self", 4, 6))),
)


def load_dictionary() -> set[str]:
    words = set(WORD_BANK)
    try:
        with Path("/usr/share/dict/words").open(encoding="utf-8", errors="ignore") as file:
            for line in file:
                word = line.strip()
                if len(word) >= 3 and word.isascii() and word.isalpha() and word.islower():
                    words.add(word)
    except OSError:
        # The built-in bank covers every starting letter.
        pass
    return words


def show_health(player: Fighter, boss: Fighter) -> None:
    def bar(fighter: Fighter) -> str:
        filled = (fighter.hp * 10 + fighter.max_hp - 1) // fighter.max_hp
        shield = f" +{fighter.shield} shield" if fighter.shield else ""
        poison = f" | Poison {fighter.poison_damage} HP/turn ×{fighter.poison_turns}" if fighter.poison_turns else ""
        return f"{fighter.name} [{'#' * filled}{'-' * (10 - filled)}] {fighter.hp}/{fighter.max_hp} HP{shield}{poison}"

    print(f"  {bar(player)}    {bar(boss)}")


def format_tiles(letters: str) -> str:
    return " ".join(letters.upper()) or "(empty)"


def random_tiles(rng: random.Random, count: int) -> str:
    return "".join(rng.choices(tuple(TILE_WEIGHTS), weights=tuple(TILE_WEIGHTS.values()), k=count))


def roll_turn(fighter: Fighter, first: str, match: Match) -> dict:
    rng = match.rng
    roll = rng.randint(1, 6)
    if roll == 6:
        card = rng.choice(("word", "wild"))
        fighter.cards[card] += 1
        match.record("roll", fighter, roll=roll, card=card)
        match.say(f"  {fighter.name} rolled 6 and drew a {card.title()} Card.")
        return match.history[-1]

    # A missing chain letter uses one slot from the roll.
    needed = "" if fighter.tiles[first] else first
    drawn = needed + random_tiles(rng, roll - len(needed))
    fighter.tiles.update(drawn)
    match.record("roll", fighter, roll=roll, tiles=drawn)
    match.say(f"  {fighter.name} rolled {roll} and drew: {format_tiles(drawn)}")
    return match.history[-1]


def skip_if_stunned(fighter: Fighter, match: Match) -> bool:
    if not fighter.stunned:
        return False
    fighter.stunned = False
    match.record("stunned", fighter)
    match.say(f"  {fighter.name} | Stunned. Action skipped.")
    return True


def begin_turn(
    fighter: Fighter, first: str, match: Match, on_poison: Callable[[], None] | None = None,
) -> tuple[bool, dict | None]:
    if fighter.poison_turns:
        damage = min(fighter.hp, fighter.poison_damage)
        fighter.hp -= damage
        fighter.poison_turns -= 1
        if not fighter.poison_turns:
            fighter.poison_damage = 0
        match.record("poison_tick", fighter, damage=damage, target_hp=fighter.hp)
        match.say(f"  {fighter.name} | Poison dealt {damage} HP.")
        if on_poison:
            on_poison()
    if not fighter.hp:
        return False, None
    draw = roll_turn(fighter, first, match)
    return not skip_if_stunned(fighter, match), draw


def playable_words(tiles: Counter[str], first: str, dictionary: set[str]) -> Iterator[str]:
    available = tiles.total()
    return (
        word for word in dictionary
        if word.startswith(first) and len(word) <= available and Counter(word) <= tiles
    )


def best_word(tiles: Counter[str], first: str, dictionary: set[str]) -> str | None:
    return max(playable_words(tiles, first, dictionary), key=lambda word: (len(word), word), default=None)


def word_attack(actor: Fighter, target: Fighter, word: str, match: Match) -> None:
    actor.tiles -= Counter(word)
    lost, blocked = target.damage(len(word))
    match.record(
        "attack", actor, word=word, damage=lost, shield_absorbed=blocked,
        target_hp=target.hp, remaining_tiles=sorted_tiles(actor),
    )
    verb = "play" if actor.name == "You" else "plays"
    guard = f" ({blocked} absorbed by shield)" if blocked else ""
    match.say(f"  {actor.name} {verb} {word.upper()} for {len(word)} damage{guard}.")
    match.say(f"  {actor.name} | Tiles left: {format_tiles(sorted_tiles(actor))}")


def sorted_tiles(fighter: Fighter) -> str:
    return "".join(sorted(fighter.tiles.elements()))


def fighter_state(fighter: Fighter) -> dict:
    return {
        "hp": fighter.hp,
        "max_hp": fighter.max_hp,
        "tiles": sorted_tiles(fighter),
        "cards": {kind: fighter.cards[kind] for kind in ("word", "wild")},
        "shield": fighter.shield,
        "stunned": fighter.stunned,
        "poison_damage": fighter.poison_damage,
        "poison_turns": fighter.poison_turns,
    }


def apply_effect(effect: Effect, actor: Fighter, opponent: Fighter, rng: random.Random) -> str:
    target = actor if effect.target == "self" else opponent
    amount = rng.randint(effect.low, effect.high)
    if effect.kind == "damage":
        lost, blocked = target.damage(amount)
        guard = f", {blocked} absorbed by shield" if blocked else ""
        return f"{target.name}: -{lost} HP{guard}."
    if effect.kind == "heal":
        return f"{target.name}: +{target.heal(amount)} HP."
    if effect.kind == "shield":
        target.shield += amount
        return f"{target.name}: +{amount} shield."
    if effect.kind == "stun":
        target.stunned = True
        return f"{target.name}: stunned for the next action."
    if effect.kind == "poison":
        target.poison_damage = max(target.poison_damage, amount)
        target.poison_turns = POISON_TURNS
        return f"{target.name}: poisoned for {target.poison_damage} HP at the start of each of the next {POISON_TURNS} turns."
    if effect.kind == "shatter":
        lost = min(amount, target.shield)
        target.shield -= lost
        return f"{target.name}: lost {lost} shield."
    if effect.kind == "cleanse":
        cleared = [name for name, active in (("poison", target.poison_turns), ("stun", target.stunned)) if active]
        if not cleared:
            return f"{target.name}: no poison or stun to clear."
        target.poison_damage = target.poison_turns = 0
        target.stunned = False
        return f"{target.name}: cleared {' and '.join(cleared)}."
    if effect.kind == "tiles":
        letters = random_tiles(rng, amount)
        target.tiles.update(letters)
        return f"{target.name}: +{format_tiles(letters)}."
    if effect.kind == "steal":
        tiles = list(target.tiles.elements())
        stolen = rng.sample(tiles, k=min(amount, len(tiles)))
        target.tiles -= Counter(stolen)
        actor.tiles.update(stolen)
        if not stolen:
            return f"{target.name} has no tiles to steal."
        return f"{target.name} -> {actor.name}: {format_tiles(''.join(stolen))}."
    if effect.kind == "swap_hp":
        actor.hp, opponent.hp = min(opponent.hp, actor.max_hp), min(actor.hp, opponent.max_hp)
        return f"HP swapped. {actor.name}: {actor.hp}. {opponent.name}: {opponent.hp}."
    raise ValueError(f"Unknown card effect: {effect.kind}")


def local_card(card: str, rng: random.Random, focus: str | None = None) -> tuple[str, tuple[Effect, ...]]:
    if card == "word":
        return rng.choice(IMPROVISED_EFFECTS)
    candidates = [preset for preset in WILD_EFFECTS if any(effect.kind == focus for effect in preset[1])]
    return rng.choice(candidates or WILD_EFFECTS)


def model_text(data: dict, key: str, limit: int) -> str:
    value = data.get(key)
    if isinstance(value, str):
        line = " ".join(value.split())
        if line and line.isprintable():
            return line[:limit]
    raise ModelError(f"model response is missing readable {key} text")


def model_effects(
    plan: dict, limits: dict[str, int] = EFFECT_LIMITS, focus: str | None = None,
) -> tuple[Effect, ...]:
    specs = plan.get("effects")
    if not isinstance(specs, list) or not 1 <= len(specs) <= 2:
        raise ModelError("card must contain one or two effects")
    effects = []
    chosen = set()
    for spec in specs:
        if not isinstance(spec, dict):
            raise ModelError("card effect is not an object")
        kind, target, amount = spec.get("kind"), spec.get("target"), spec.get("amount")
        if not isinstance(kind, str) or kind not in limits or target not in ("self", "opponent"):
            raise ModelError("card effect has an unknown kind or target")
        limit = limits[kind]
        if type(amount) is not int or not min(1, limit) <= amount <= limit:
            raise ModelError("card effect amount is outside the game rules")
        if (kind == "steal" and target != "opponent") or (kind == "swap_hp" and target != "self"):
            raise ModelError("card effect uses the wrong target")
        if (kind, target) in chosen:
            raise ModelError("card repeats an effect")
        chosen.add((kind, target))
        effects.append(Effect(kind, target, amount, amount))
    if focus and all(effect.kind != focus for effect in effects):
        raise ModelError("card omitted its main effect")
    return tuple(effects)


def play_card(
    card: str, actor: Fighter, opponent: Fighter, chain: str, match: Match, word: str = "",
) -> None:
    rng = match.rng
    generated = None
    flavor = ""
    focus = None
    if match.model:
        context = match.context(actor, opponent, chain)
        limits = EFFECT_LIMITS.copy()
        if card == "wild":
            choices = ["damage", "shield", "stun", "poison", "tiles"]
            if actor.hp != opponent.hp:
                choices.append("swap_hp")
            if max(actor.max_hp - actor.hp, opponent.max_hp - opponent.hp) >= 5:
                choices.append("heal")
            focus = rng.choice(choices)
            context["fortune"] = rng.choice(("boon", "backfire", "twist"))
            context["theme"] = rng.choice(WILD_THEMES)
            context["primary_effect"] = focus
            if focus != "heal":
                limits.pop("heal")
        else:
            context["theme"] = rng.choice(WORD_THEMES)
        context.update(card=card, word=word, effect_limits=limits)
        match.say(f"  {actor.name} | Generating {card.title()} Card...", flush=True)
        try:
            plan, raw = match.model.ask(CARD_PROMPT, context)
            title = model_text(plan, "title", 64)
            effects = model_effects(plan, limits, focus)
            flavor = model_text(plan, "flavor", 200)
            generated = raw
        except ModelError as exc:
            match.say(f"  Using a local card effect ({exc}).")
            match.record("fallback", actor, task="card", reason=str(exc))
    if generated is None:
        title, effects = local_card(card, rng, focus)

    actor.cards[card] -= 1
    display_title = f"{word.upper()} | {title}" if card == "word" else title
    match.say(f"  {actor.name} | {card.title()} Card: {display_title}")
    if flavor:
        match.say(f"    {flavor}")
    applied = [apply_effect(effect, actor, opponent, rng) for effect in effects]
    for description in applied:
        match.say(f"    {description}")
    match.say("    The chain stays put.")
    match.record(
        "card", actor, card=card, word=word, title=title, flavor=flavor,
        source="llm" if generated is not None else "local", model_output=generated,
        applied=applied, caster_hp=actor.hp, opponent_hp=opponent.hp,
    )


class InvalidMove(ValueError):
    """A player action that leaves the match untouched."""


def player_action(
    action: str, entry: str, chain: str, player: Fighter, boss: Fighter,
    words: set[str], match: Match,
) -> str:
    if action == "pass":
        match.say("  You pass. The chain stays put.")
        match.record("pass", player)
        return chain
    if action == "word" or action == "wild":
        if not player.cards[action]:
            raise InvalidMove(f"You don't have a {action.title()} Card.")
        if action == "word" and not entry.isalpha():
            raise InvalidMove("Enter a single word for the Word Card.")
        play_card(action, player, boss, chain, match, entry)
        return chain
    if action != "attack":
        raise InvalidMove("Choose an attack, card, or pass.")
    if len(entry) < 3:
        raise InvalidMove("Use at least 3 letters.")
    if not entry.startswith(chain[-1]):
        raise InvalidMove(f"Your word must start with {chain[-1].upper()}.")
    if not Counter(entry) <= player.tiles:
        raise InvalidMove("Use the tiles in your pool, once per tile.")
    if entry not in words:
        raise InvalidMove("That word isn't in the dictionary. Try another or use a hint.")
    word_attack(player, boss, entry, match)
    return entry


def player_hint(player: Fighter, chain: str, words: set[str], match: Match) -> str | None:
    if match.hints_left <= 0:
        raise InvalidMove("You've used all five hints for this match.")
    first = chain[-1]
    hint = best_word(player.tiles, first, WORD_BANK) or best_word(player.tiles, first, words)
    if hint:
        match.hints_left -= 1
        match.record("hint", player, word=hint, hints_left=match.hints_left)
    return hint


def player_turn(
    chain: str,
    player: Fighter,
    boss: Fighter,
    words: set[str],
    match: Match,
) -> str | None:
    first = chain[-1]
    can_act, _ = begin_turn(player, first, match)
    if not can_act:
        return chain
    print(f"  Chain: {chain.upper()} -> {first.upper()}...")
    print(f"  Your pool: {format_tiles(sorted_tiles(player))}")
    print(f"  Your cards: {player.cards['word']} Word, {player.cards['wild']} Wild")

    while True:
        entry = input("  Your move > ").strip().lower()
        command = entry.split(maxsplit=1)[0] if entry else ""
        if entry == "/quit":
            return None
        if entry == "/hint":
            try:
                hint = player_hint(player, chain, words, match)
            except InvalidMove as exc:
                print(f"  {exc}")
                continue
            if hint:
                print(f"  Try {hint.upper()} for {len(hint)} damage. {match.hints_left} hints left.")
            else:
                print("  No chain word found. You can use a card or /pass to keep your tiles.")
            continue
        if command == "/word":
            action, entry = "word", entry[len("/word"):].strip()
        elif entry in ("/wild", "/pass"):
            action, entry = entry[1:], ""
        elif entry.startswith("/"):
            print("  Commands: /word <word>, /wild, /hint, /pass, /quit.")
            continue
        else:
            action = "attack"
        try:
            return player_action(action, entry, chain, player, boss, words, match)
        except InvalidMove as exc:
            print(f"  {exc}")


def model_boss_move(
    chain: str, player: Fighter, boss: Fighter, match: Match, attacks: list[str],
) -> tuple[str, str] | None:
    if match.model is None:
        return None
    options = [
        {"action": "attack", "word": word, "damage": len(word), "next_letter": word[-1]}
        for word in attacks[:8]
    ]
    if boss.cards["word"]:
        options.extend({"action": "word_card", "word": word} for word in BOSS_CARD_WORDS)
    if boss.cards["wild"]:
        options.append({"action": "wild_card"})
    if not options:
        return None

    context = match.context(boss, player, chain)
    context["options"] = [dict(option, id=index) for index, option in enumerate(options)]
    match.say("  Boss is thinking...", flush=True)
    try:
        decision, raw = match.model.ask(BOSS_PROMPT, context, max_tokens=100)
        choice = decision.get("choice")
        if type(choice) is not int or not 0 <= choice < len(options):
            raise ModelError("boss chose an unavailable move")
        option = options[choice]
        action, word = option["action"], option.get("word", "")
    except ModelError as exc:
        match.say(f"  Using a local boss move ({exc}).")
        match.record("fallback", boss, task="decision", reason=str(exc))
        return None
    match.record(
        "boss_decision", boss, choice=action, word=word, model_output=raw,
        prior_cards=[{"round": card["round"], "actor": card["actor"]} for card in context["previous_cards"]],
    )
    return action, word


def boss_turn(
    chain: str, player: Fighter, boss: Fighter, match: Match, on_poison: Callable[[], None] | None = None,
) -> str:
    first = chain[-1]
    can_act, _ = begin_turn(boss, first, match, on_poison)
    if not can_act:
        return chain
    # Count a poison tick before a boss can heal on the same turn.
    match.score_boss(boss)
    attacks = sorted(
        playable_words(boss.tiles, first, WORD_BANK), key=lambda word: (len(word), word), reverse=True,
    )
    move = model_boss_move(chain, player, boss, match, attacks)
    if move is None:
        if boss.cards["word"]:
            word = match.rng.choice(BOSS_CARD_WORDS)
            move = ("word_card", word)
        elif boss.cards["wild"]:
            move = ("wild_card", "")
        elif attacks:
            move = ("attack", attacks[0])
    if move is None:
        match.say("  Boss passes and keeps its tiles.")
        match.record("pass", boss)
        return chain

    action, word = move
    if action == "attack":
        word_attack(boss, player, word, match)
        return word
    card = "word" if action == "word_card" else "wild"
    play_card(card, boss, player, chain, match, word)
    return chain


def ringside_review(summary: dict, match: Match) -> dict:
    if match.model:
        final_move = next(event for event in reversed(match.history) if event["event"] in ("attack", "card", "poison_tick"))
        cards = [
            {key: event[key] for key in ("actor", "title", "applied")}
            for event in match.history
            if event["event"] == "card"
        ]
        facts = {
            "outcome": summary["outcome"],
            "final_play": {key: value for key, value in final_move.items() if key in (
                "event", "actor", "word", "title", "applied",
            )},
            "card_moments": cards[-6:],
        }
        if match.endless:
            facts["endless"] = summary["endless"]
        match.say("\n  Writing the ringside review...", flush=True)
        try:
            result, raw = match.model.ask(REVIEW_PROMPT, facts, max_tokens=300)
            return {
                "source": "llm",
                "headline": model_text(result, "headline", 100),
                "review": model_text(result, "review", 1000),
                "model_output": raw,
            }
        except ModelError as exc:
            match.say(f"  Using a local recap ({exc}).")

    if match.endless:
        run = summary["endless"]
        count = run["bosses_defeated"]
        bosses = "boss" if count == 1 else "bosses"
        review = f"You cleared {count} {bosses} and put {run['score']} points on the board in {summary['rounds']} rounds."
    else:
        review = f"The match lasted {summary['rounds']} rounds."
    return {
        "source": "local", "headline": summary["outcome"],
        "review": f"{review} Its last word was {summary['chain'].upper()}.",
    }


def save_run(output: Path, summary: dict, review: dict, match: Match) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="scramblychain-", dir=output))
    run = {
        "model": match.model.name if match.model else None,
        "final_state": summary,
        "events": match.history,
        "review": review,
    }
    (directory / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (directory / "review.txt").write_text(f"{review['headline']}\n\n{review['review']}\n", encoding="utf-8")
    match.say(f"  Saved match and review to {directory}.")
    return directory


def start_fighter(name: str, rng: random.Random, max_hp: int = MAX_HP) -> Fighter:
    fighter = Fighter(name, hp=max_hp, max_hp=max_hp)
    fighter.tiles.update(rng.choice(STARTER_TILES))
    return fighter


def start_match(match: Match) -> tuple[Fighter, Fighter, str]:
    player = start_fighter("You", match.rng)
    boss = start_fighter("Boss", match.rng)
    # Both starting racks can play from the opening letter, even on a card roll.
    opening_words = [
        word for word in START_WORDS
        if any(playable_words(player.tiles, word[-1], WORD_BANK))
        and any(playable_words(boss.tiles, word[-1], WORD_BANK))
    ]
    chain = match.rng.choice(opening_words)
    for fighter in (player, boss):
        match.record("start", fighter, state=fighter_state(fighter), chain=chain)
    return player, boss, chain


def next_endless_boss(player: Fighter, match: Match) -> Fighter:
    run = match.endless
    assert run is not None
    run.wave += 1
    boss_hp = MAX_HP + (run.wave - 1) * ENDLESS_BOSS_HP_STEP
    boss = start_fighter("Boss", match.rng, boss_hp)
    run.lowest_boss_hp = boss_hp
    restored = player.heal(ENDLESS_RECOVERY)
    match.record("wave_start", boss, state=fighter_state(boss), recovered_hp=restored)
    match.say(f"  Next boss has {boss.hp} HP. You recovered {restored} HP.")
    return boss


def match_summary(match: Match, player: Fighter, boss: Fighter, chain: str, best_word: str) -> dict:
    if match.endless:
        outcome = "Endless run over."
    elif not player.hp and not boss.hp:
        outcome = "Double knockout. It's a draw."
    elif player.hp:
        outcome = "You win."
    else:
        outcome = "The boss wins."
    summary = {
        "outcome": outcome, "rounds": match.round_number - 1, "chain": chain,
        "player": fighter_state(player), "boss": fighter_state(boss), "best_word": best_word,
        "hints_used": MAX_HINTS - match.hints_left,
    }
    if match.endless:
        summary["endless"] = match.endless.state()
    return summary


def play(
    rng: random.Random, model: LiveModel | None = None, output: Path | None = None,
    *, game_mode: str = "classic",
) -> None:
    match = Match(rng, model, endless=EndlessRun() if game_mode == "endless" else None)
    words = load_dictionary()
    player, boss, chain = start_match(match)
    best_word = ""

    mode = f"Live {model.name}" if model else "Offline prototype"
    print(f"\n  ScramblyChain | {mode}")
    if match.endless:
        print("  Endless Mode | Defeat as many bosses as you can.")
    print("  Each fighter rolls a d6 per turn. Roll 1-5 for tiles, or 6 for a card.")
    print("  Start with the last letter of the previous word. Each letter deals 1 damage.")
    print("  Unused tiles and cards carry over. Play one word or card per turn.")
    print("  /word <word> uses a Word Card   /wild uses a Wild Card")
    print("  /hint shows a word (up to 5 per match)   /pass to skip   /quit to exit")

    while player.hp and boss.hp:
        print(f"\n  --- Round {match.round_number} ---")
        if match.endless:
            print(f"  Wave {match.endless.wave} | Score {match.endless.score}")
        show_health(player, boss)
        next_word = player_turn(chain, player, boss, words, match)
        if next_word is None:
            print("\n  You left the ring.")
            return
        if next_word != chain and len(next_word) > len(best_word):
            best_word = next_word
        chain = next_word
        match.score_boss(boss)
        if player.hp and boss.hp:
            chain = boss_turn(chain, player, boss, match)
            match.score_boss(boss)
        match.round_number += 1
        if match.endless and player.hp and not boss.hp:
            boss = next_endless_boss(player, match)

    summary = match_summary(match, player, boss, chain, best_word)
    outcome = summary["outcome"]
    print(f"\n  {outcome}" if not player.hp and not boss.hp else f"\n  KNOCKOUT! {outcome}")
    show_health(player, boss)
    if best_word:
        print(f"  Biggest hit: {best_word.upper()} ({len(best_word)} damage).")
    print(f"  Final word in the chain: {chain.upper()}.")
    if match.endless:
        print(f"  Final score {match.endless.score} | Bosses defeated {match.endless.bosses_defeated}")

    if model or output is not None or match.endless:
        review = ringside_review(summary, match)
        print(f"\n  {review['headline']}\n  {review['review']}")
        if output is not None:
            save_run(output, summary, review, match)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=GAME_MODES, default="classic", help="Choose Classic 1V1 or Endless Mode.")
    parser.add_argument("--seed", type=int, help="Seed the opening word, dice, and tiles. Live model responses can vary.")
    parser.add_argument("--live", action="store_true", help="Use the course OpenAI model for cards, boss moves, and reviews.")
    parser.add_argument("--output", type=Path, help="Save completed runs here. Live mode defaults to ./runs.")
    args = parser.parse_args()
    try:
        model = None
        output = args.output
        if args.live:
            key = load_api_key()
            if not key and sys.stdin.isatty():
                key = getpass("Course OpenAI API key (hidden): ").strip()
            if not key:
                parser.error("--live needs OPENAI_API_KEY or a key entered through the hidden terminal prompt.")
            model = LiveModel(key)
            output = output or Path("runs")
        play(random.Random(args.seed), model, output, game_mode=args.mode)
    except (EOFError, KeyboardInterrupt):
        print("\n  You left the ring.")


if __name__ == "__main__":
    main()
