#!/usr/bin/env python3
"""
GRAIL GAME — MVP (complete short playthrough)
An old-school ASCII-art text adventure with a typed parser.

Run:            python3 grail_game.py
Scripted demo:  python3 grail_game.py --demo
Tests:          python3 -m unittest test_grail_game -v

The quest is finishable start to finish: misty road -> castle -> moat ->
permits window -> forest/orchard -> cave of small terrors -> bridge of
the riddle keeper -> shrine -> the Grail (win / THE END). SAVE and LOAD
persist to a JSON file. HINT gives progressive, spoiler-light nudges.

Original parody writing throughout: inspired by the absurd Arthurian
quest tradition, no movie dialogue, scenes, or characters reproduced.
Web release path (not in this MVP): this file can run in a browser via
Pyodide so the Python codebase stays the single source of truth.
"""
import json
import sys
from pathlib import Path

ART = {
    "road": r"""
        /\              /\
       /  \    _  _    /  \
      / /\ \  ( \/ )  / /\ \
     / /  \ \  \  /  / /  \ \
    /_/____\_\  \/  /_/____\_\
        ||   ~ mist ~   ||
   -----||--------------||-----
        [==]  clip-clop  [==]
""",
    "castle": r"""
          |>>>          |>>>
      _  _|_  _     _  _|_  _
     |;|_|;|_|;|   |;|_|;|_|;|
      \\:  .  /     \\:  .  /
       ||:   |_______||:   |
       ||:   | GRAIL ||:   |
      _||_   |_______|  _||_
""",
    "moat": r"""
   ~  ~   ~  ~   ~  ~   ~  ~
      __        ~      __
   __/  \__   ~    __/  \__
  /  o  o  \     /  -  -  \
  \   __   /     \   __   /
   \______/       \______/
  ~  DUCK?   ~  ~   ~  ~
""",
    "gate": r"""
      ______________________
     |  PERMITS & QUESTS    |
     |   ________________   |
     |  | FORM 27-B      |  |
     |  |________________|  |
     |      O  <- CLERK     |
     |_____/|_______________|
""",
    "forest": r"""
      /\    /\      /\    /\
     /  \  /  \    /  \  /  \
    / /\ \/ /\ \  / /\ \/ /\ \
       ||    ||      ||    ||
   ~  a path, probably  ~
""",
    "orchard": r"""
          _  .  _  .  _
        _(o)_(o)_(o)_(o)_
       /  BERRIES (o)    \
          ||  ||  ||
       ___||__||__||___
""",
    "cave": r"""
           .-~~~~~~~~-.
        .~              ~.
      /    .-~~~~~~-.     \
     |    /  o    o  \     |
     |   |    \__/    |    |
      \   \  BEWARE  /    /
       '.  '-......-'   .'
        tiny footprints...
""",
    "bridge": r"""
      ________________________
     /  BRIDGE OF PAPERWORK  /
    /____[]____[]____[]_____/
        ||   ~ river ~  ||
        O  <- KEEPER (retired
       /|\     from riddling,
       / \     allegedly)
""",
    "shrine": r"""
           /\
          /  \
         / /\ \
        / /  \ \
       | | () | |   <- something
       | |____| |      gleams
       |________|
""",
}

LOCATIONS = {
    "road": ("THE MISTY ROAD",
             "You are a knight of questionable funding. Your horse is two "
             "coconut shells and optimism. A castle looms NORTH. Your "
             "quest: find the Grail, or at least a decent cup."),
    "castle": ("CASTLE OF QUESTIONABLE PLUMBING",
               "A clerk guards a permits window to the NORTH. The moat "
               "gurgles EAST. The road lies WEST. A sign reads: NO "
               "QUESTING WITHOUT FORM 27-B."),
    "moat": ("THE MOAT", None),
    "gate": ("PERMITS WINDOW",
             "The clerk stamps forms that have not been invented yet. "
             "'Quest permit,' he says. 'Or a tribute of equal silliness.' "
             "SOUTH returns to the castle; the quest road runs NORTH "
             "for the properly permitted."),
    "forest": ("THE FOREST OF MILD INCONVENIENCE",
               "Trees. A path WEST to an orchard, EAST toward a cave "
               "mouth, NORTH to a bridge, SOUTH back to the permits "
               "window. A STURDY STICK leans against a stump, looking "
               "useful."),
    "orchard": ("THE ORCHARD",
                "Low branches heavy with BERRIES. EAST returns to the "
                "forest. Something small has been eating here and "
                "leaving tiny, satisfied footprints."),
    "cave": ("THE CAVE OF SMALL TERRORS",
             "Tiny footprints. A warning sign in very serious lettering. "
             "Whatever lives here is small, fluffy, and undefeated. "
             "WEST returns to the forest."),
    "bridge": ("BRIDGE OF PAPERWORK",
               "A retired riddle keeper guards the bridge NORTH to a "
               "shrine. SOUTH returns to the forest. He is sharpening "
               "a riddle. It looks well used."),
    "shrine": ("THE SHRINE OF THE DECENT CUP",
               "A small stone shrine. Behind a locked grate, something "
               "gleams with ancient, cup-like authority. SOUTH crosses "
               "back over the bridge."),
}

# Static exits. Gated exits (gate->forest, bridge->shrine) are handled in
# command() because they depend on flags; they are listed here too so MAP
# and movement share one source of truth.
EXITS = {
    "road": {"NORTH": "castle"},
    "castle": {"WEST": "road", "EAST": "moat", "NORTH": "gate"},
    "moat": {"WEST": "castle"},
    "gate": {"SOUTH": "castle", "NORTH": "forest"},
    "forest": {"SOUTH": "gate", "WEST": "orchard", "EAST": "cave",
               "NORTH": "bridge"},
    "orchard": {"EAST": "forest"},
    "cave": {"WEST": "forest"},
    "bridge": {"SOUTH": "forest", "NORTH": "shrine"},
    "shrine": {"SOUTH": "bridge"},
}

DIRECTIONS = {"N": "NORTH", "S": "SOUTH", "E": "EAST", "W": "WEST",
              "NORTH": "NORTH", "SOUTH": "SOUTH", "EAST": "EAST",
              "WEST": "WEST"}

MAX_SCORE = 100  # coconuts 5 + duck 10 + permit 25 + stick 5 + berries 5
                 # + terror fed 15 + key 10 + riddle 15 + grail 10

DEMO_SCRIPT = [
    "USE COCONUTS", "NORTH", "EAST", "TAKE DUCK", "WEST", "NORTH",
    "TALK TO CLERK", "GIVE DUCK TO CLERK", "NORTH", "TAKE STICK",
    "WEST", "TAKE BERRIES", "EAST", "EAST", "GIVE BERRIES TO TERROR",
    "TAKE KEY", "WEST", "NORTH", "TALK TO KEEPER", "ANSWER DUCK",
    "NORTH", "UNLOCK GRATE WITH KEY", "TAKE GRAIL",
]


class Game:
    def __init__(self, out=print):
        self.out = out
        self.place = "road"
        self.score = 0
        self.inventory = {"COCONUT SHELLS"}
        self.flags = set()
        self.moves = 0
        self.won = False
        self.riddle_attempts = 0

    # -- helpers ------------------------------------------------------
    def say(self, text=""):
        self.out(text)

    def award(self, points, flag):
        if flag not in self.flags:
            self.flags.add(flag)
            self.score += points
            return f" (+{points} silliness)"
        return ""

    def look(self):
        title, desc = LOCATIONS[self.place]
        self.say(ART[self.place])
        self.say(title)
        if self.place == "moat":
            desc = ("The moat is duckless and somehow sadder for it. "
                    "WEST returns to the castle."
                    if ("RUBBER DUCK" in self.inventory
                        or "permit" in self.flags) else
                    "Something yellow bobs in the moat. It squeaks with "
                    "ancient authority. A RUBBER DUCK.")
        elif self.place == "forest" and "STURDY STICK" in self.inventory:
            desc = desc.replace(" A STURDY STICK leans against a stump, "
                                "looking useful.", "")
        elif self.place == "orchard" and "BERRIES" in self.inventory:
            desc = ("Low branches, recently and respectfully harvested. "
                    "EAST returns to the forest.")
        elif self.place == "cave":
            if "terror_fed" in self.flags and "BRASS KEY" not in self.inventory:
                desc = ("The small terror sleeps in a berry-scented heap. "
                        "Beneath one paw: a BRASS KEY. WEST returns to "
                        "the forest.")
            elif "BRASS KEY" in self.inventory or "grate_open" in self.flags:
                desc = ("The small terror snores on, undefeated but "
                        "unbothered. WEST returns to the forest.")
        elif self.place == "shrine" and "grate_open" in self.flags \
                and not self.won:
            desc = ("The grate stands open. The GRAIL waits, gleaming "
                    "with cup-like authority. SOUTH crosses back over "
                    "the bridge.")
        self.say(desc)
        exits = ", ".join(sorted(EXITS[self.place]))
        self.say(f"Exits: {exits}.")

    def move(self, dest):
        self.place = dest
        self.look()

    def hint(self):
        if "permit" not in self.flags:
            if "RUBBER DUCK" in self.inventory:
                return ("The clerk wants a tribute of equal silliness. "
                        "You are holding something that squeaks.")
            return ("No permit, no questing. Something in the moat "
                    "squeaks with authority.")
        if "terror_fed" not in self.flags:
            if "BERRIES" in self.inventory:
                return ("The small terror is undefeated in battle, but "
                        "nobody said anything about snacks.")
            return ("Tiny footprints lead from the orchard to the cave. "
                    "Something small likes what grows there.")
        if "BRASS KEY" not in self.inventory and "grate_open" not in self.flags:
            return "The terror sleeps. Check beneath its paw."
        if "riddle_solved" not in self.flags:
            return ("The keeper's riddle is about something you once "
                    "carried that squeaked in a moat.")
        if "grate_open" not in self.flags:
            return "Brass key, locked grate. The classics endure."
        return "Take the Grail. That's the whole quest, really."

    # -- save / load ----------------------------------------------------
    def save(self, path):
        data = {"place": self.place, "score": self.score,
                "inventory": sorted(self.inventory),
                "flags": sorted(self.flags), "moves": self.moves,
                "won": self.won, "riddle_attempts": self.riddle_attempts}
        Path(path).write_text(json.dumps(data, indent=2))
        self.say(f"Quest saved to {path}.")

    def load(self, path):
        try:
            data = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            self.say(f"No readable save at {path}. The mist shrugs.")
            return False
        if data.get("place") not in LOCATIONS:
            self.say("That save is from a realm that does not exist.")
            return False
        self.place = data["place"]
        self.score = int(data.get("score", 0))
        self.inventory = set(data.get("inventory", []))
        self.flags = set(data.get("flags", []))
        self.moves = int(data.get("moves", 0))
        self.won = bool(data.get("won", False))
        self.riddle_attempts = int(data.get("riddle_attempts", 0))
        self.say("Quest loaded.")
        self.look()
        return True

    # -- parser ---------------------------------------------------------
    def command(self, raw):
        """Handle one typed command. Returns False when the game ends."""
        cmd = " ".join(raw.strip().upper().split())
        cmd = cmd.replace(" THE ", " ").replace(" A ", " ")
        if not cmd:
            return True
        self.moves += 1
        words = cmd.split()
        verb = words[0]

        if cmd in ("QUIT", "Q", "EXIT"):
            self.say("You retire to a life of sensible hats. "
                     "The quest weeps.")
            return False
        if cmd in ("HELP", "?"):
            self.say("Commands: LOOK, NORTH/SOUTH/EAST/WEST (or GO NORTH), "
                     "TAKE [thing], EXAMINE [thing], TALK TO [person], "
                     "GIVE [thing] TO [person], ANSWER [word], UNLOCK "
                     "[thing] WITH [thing], USE COCONUTS, INVENTORY, "
                     "SCORE, HINT, MAP, SAVE [file], LOAD [file], QUIT.")
            return True
        if cmd in ("LOOK", "L"):
            self.look(); return True
        if cmd in ("INVENTORY", "I"):
            self.say("You carry: " + (", ".join(sorted(self.inventory))
                                      or "nothing but confidence") + ".")
            return True
        if cmd == "SCORE":
            self.say(f"Silliness: {self.score} / {MAX_SCORE} "
                     f"in {self.moves} moves.")
            return True
        if cmd == "HINT":
            self.say("Hint: " + self.hint()); return True
        if cmd == "MAP":
            self.say("Road -N- Castle (-E- Moat, -N- Permits) -N- Forest "
                     "(-W- Orchard, -E- Cave) -N- Bridge -N- Shrine. "
                     f"You are at: {LOCATIONS[self.place][0]}.")
            return True
        if verb == "SAVE":
            self.save(words[1].lower() if len(words) > 1
                      else "grail_save.json")
            return True
        if verb == "LOAD":
            self.load(words[1].lower() if len(words) > 1
                      else "grail_save.json")
            return True
        if "COCONUT" in cmd:
            self.say("Clip-clop. Clip-clop. Somewhere, a historian "
                     "quietly gives up." + self.award(5, "coconuts"))
            return True

        # Movement (bare direction or GO <direction>)
        direction = None
        if cmd in DIRECTIONS:
            direction = DIRECTIONS[cmd]
        elif verb == "GO" and len(words) > 1 and words[1] in DIRECTIONS:
            direction = DIRECTIONS[words[1]]
        if direction:
            return self._go(direction)

        p = self.place
        if verb in ("EXAMINE", "X", "READ"):
            return self._examine(cmd)
        if p == "castle" and ("CLERK" in cmd or "PERMIT" in cmd):
            self.move("gate"); return True
        if p == "moat" and "DUCK" in cmd and verb in ("TAKE", "GET", "GRAB"):
            if "RUBBER DUCK" in self.inventory or "permit" in self.flags:
                self.say("The duck has moved on to a career in permits.")
            else:
                self.inventory.add("RUBBER DUCK")
                self.say("Taken. The duck squeaks once, approvingly."
                         + self.award(10, "duck"))
            return True
        if p == "forest" and "STICK" in cmd and verb in ("TAKE", "GET"):
            if "STURDY STICK" in self.inventory:
                self.say("You already hold the stick. It holds up well.")
            else:
                self.inventory.add("STURDY STICK")
                self.say("Taken. A fine stick. Every quest needs one."
                         + self.award(5, "stick"))
            return True
        if p == "orchard" and "BERR" in cmd and verb in ("TAKE", "GET",
                                                         "PICK"):
            if "BERRIES" in self.inventory:
                self.say("You have enough berries. The orchard has "
                         "boundaries.")
            else:
                self.inventory.add("BERRIES")
                self.say("Taken. Sweet, dark, and exactly snack-sized "
                         "for something small." + self.award(5, "berries"))
            return True
        if p == "gate" and "DUCK" in cmd and verb in ("GIVE", "OFFER",
                                                      "SHOW"):
            if "permit" in self.flags:
                self.say("The clerk and duck are now colleagues. "
                         "Do not interrupt.")
            elif "RUBBER DUCK" not in self.inventory:
                self.say("The clerk looks at your empty hands. "
                         "'Bold tribute. Denied.'")
            else:
                self.inventory.discard("RUBBER DUCK")
                self.inventory.add("QUEST PERMIT (FORM 27-B)")
                self.say("The clerk salutes the duck, stamps your permit "
                         "seventeen times, and opens the way NORTH."
                         + self.award(25, "permit"))
            return True
        if p == "gate" and verb in ("TALK", "ASK"):
            self.say("'Why a duck?' you ask. 'Why not a duck?' he "
                     "replies, and stamps something. The sensible answer "
                     "was never going to work here.")
            return True
        if p == "cave" and "BERR" in cmd and verb in ("GIVE", "FEED",
                                                      "OFFER"):
            if "terror_fed" in self.flags:
                self.say("The terror snores. Dessert is not required.")
            elif "BERRIES" not in self.inventory:
                self.say("You offer empty hands. The terror is small, "
                         "fluffy, and deeply unimpressed.")
            else:
                self.inventory.discard("BERRIES")
                self.say("The small terror accepts the berries with "
                         "grave ceremony, eats every one, and falls "
                         "asleep mid-bow. Beneath one paw: a BRASS KEY."
                         + self.award(15, "terror_fed"))
            return True
        if p == "cave" and verb in ("FIGHT", "ATTACK", "HIT"):
            self.say("You raise your " +
                     ("stick" if "STURDY STICK" in self.inventory
                      else "confidence") +
                     ". The terror yawns. It has never lost, and it "
                     "is not starting today. Perhaps it is hungry.")
            return True
        if p == "cave" and "KEY" in cmd and verb in ("TAKE", "GET"):
            if "BRASS KEY" in self.inventory or "grate_open" in self.flags:
                self.say("You already took the key.")
            elif "terror_fed" not in self.flags:
                self.say("The key is beneath the terror's paw, and the "
                         "terror is awake, fluffy, and undefeated.")
            else:
                self.inventory.add("BRASS KEY")
                self.say("Taken, very quietly." + self.award(10, "key"))
            return True
        if p == "bridge" and verb in ("TALK", "ASK"):
            if "riddle_solved" in self.flags:
                self.say("'Cross freely,' says the keeper. 'Retirement "
                         "suits me.'")
            else:
                self.say("'One riddle,' says the keeper. 'I squeak in "
                         "moats, I open permits, I am saluted by clerks. "
                         "What am I? ANSWER when ready.'")
            return True
        if p == "bridge" and verb == "ANSWER":
            if "riddle_solved" in self.flags:
                self.say("Already solved. The keeper nods you through.")
            elif "DUCK" in cmd:
                self.say("'A duck,' the keeper sighs happily. 'Nobody "
                         "ever remembers the duck. Cross NORTH.'"
                         + self.award(15, "riddle_solved"))
            else:
                self.riddle_attempts += 1
                if self.riddle_attempts >= 3:
                    self.riddle_attempts = 0
                    self.say("Third wrong answer. The keeper sighs, "
                             "pulls a lever, and the river returns you "
                             "to the forest, damp but wiser.")
                    self.move("forest")
                else:
                    self.say(f"'No,' says the keeper. "
                             f"({3 - self.riddle_attempts} attempts "
                             "before the river.) Think moats. Think "
                             "squeaking.")
            return True
        if p == "shrine" and verb in ("UNLOCK", "OPEN") and \
                ("GRATE" in cmd or "KEY" in cmd):
            if "grate_open" in self.flags:
                self.say("The grate already stands open.")
            elif "BRASS KEY" not in self.inventory:
                self.say("Locked. The grate wants a brass key, "
                         "specifically.")
            else:
                self.flags.add("grate_open")
                self.say("The brass key turns with a sound like a small "
                         "bell clearing its throat. The grate swings "
                         "open. The GRAIL gleams within reach.")
            return True
        if p == "shrine" and "GRAIL" in cmd and verb in ("TAKE", "GET",
                                                         "CLAIM"):
            if "grate_open" not in self.flags:
                self.say("The Grail gleams behind the locked grate, "
                         "just out of reach.")
                return True
            self.inventory.add("THE GRAIL")
            self.award(10, "grail")
            self.won = True
            self.say(r"""
              ___________
             '._==_==_=_.'
              .-\:      /-.
             | (|:.     |) |
              '-|:.     |-'
                \::.    /
                 '::. .'
                   ) (
                 _.' '._
                '-------'
""")
            self.say("You lift the Grail. It is, undeniably, a very "
                     "decent cup. The coconuts clip-clop a small "
                     "fanfare. Somewhere, a clerk stamps something "
                     "in your honor.")
            self.say(f"\nTHE END. Final silliness: {self.score} / "
                     f"{MAX_SCORE} in {self.moves} moves. "
                     "Quest complete — thank you for questing.")
            return False

        self.say(f"The realm does not understand '{cmd}'. "
                 "Try HELP, LOOK, HINT, or a direction.")
        return True

    def _go(self, direction):
        dest = EXITS[self.place].get(direction)
        if dest is None:
            self.say("You cannot go that way. The mist is load-bearing "
                     "there.")
            return True
        if self.place == "gate" and direction == "NORTH" \
                and "permit" not in self.flags:
            self.say("No permit, no questing. The clerk's stamp hovers "
                     "menacingly.")
            return True
        if self.place == "bridge" and direction == "NORTH" \
                and "riddle_solved" not in self.flags:
            self.say("The keeper folds his arms. 'Riddle first. "
                     "TALK TO KEEPER.'")
            return True
        self.move(dest)
        return True

    def _examine(self, cmd):
        notes = [
            ("DUCK", "Yellow. Authoritative. Squeaks in ancient tones."),
            ("PERMIT", "Form 27-B, stamped seventeen times. Official."),
            ("CLERK", "A man who has seen every form and feared none."),
            ("TERROR", "Small. Fluffy. Undefeated. Possibly hungry."),
            ("KEEPER", "Retired from riddling, allegedly. The riddle "
                       "looks freshly sharpened."),
            ("GRAIL", "It gleams with cup-like authority."),
            ("GRATE", "Iron, locked, and brass-key-shaped in its "
                      "expectations."),
            ("KEY", "Brass. Warm from a small paw."),
            ("STICK", "Sturdy. A classic."),
            ("BERR", "Sweet, dark, snack-sized."),
            ("SIGN", "Very serious lettering. It means it."),
        ]
        for key, text in notes:
            if key in cmd:
                self.say(text)
                return True
        self.say("It looks exactly as described, only more so.")
        return True

    def play(self, commands=None):
        self.say("GRAIL GAME — a text adventure in the old style. (MVP)")
        self.say("Type HELP if the mist confuses you, HINT if it "
                 "doesn't help.\n")
        self.look()
        if commands is not None:
            for raw in commands:
                self.say(f"\n> {raw}")
                if not self.command(raw):
                    break
            return self.won
        while True:
            try:
                raw = input("\n> ")
            except (EOFError, KeyboardInterrupt):
                self.say("\nThe quest pauses. The coconuts rest.")
                break
            if not self.command(raw):
                break
        return self.won


if __name__ == "__main__":
    if "--demo" in sys.argv:
        won = Game().play(DEMO_SCRIPT)
        sys.exit(0 if won else 1)
    Game().play()
