"""
Hangman game.

Bot picks a secret word. Players guess one letter (or the whole word)
at a time by typing in the group chat. Bot tracks guessed letters,
wrong guesses, and renders an ASCII gallows + blanks after every guess.
Anyone in the group can guess - first to complete the word "wins",
but everyone who contributed a correct letter gets a small point too.
"""

import random

MAX_WRONG_GUESSES = 6

WORDS = [
    # Animals
    ("python", "animals"),
    ("elephant", "animals"),
    ("giraffe", "animals"),
    ("dolphin", "animals"),
    ("dinosaur", "animals"),
    ("butterfly", "animals"),
    ("penguin", "animals"),
    ("kangaroo", "animals"),
    ("octopus", "animals"),
    ("cheetah", "animals"),
    ("flamingo", "animals"),
    ("crocodile", "animals"),
    ("chameleon", "animals"),
    ("porcupine", "animals"),
    ("wolverine", "animals"),
    ("hamster", "animals"),
    ("platypus", "animals"),
    ("scorpion", "animals"),
    ("panther", "animals"),
    ("mongoose", "animals"),
    ("albatross", "animals"),
    ("barracuda", "animals"),
    ("chimpanzee", "animals"),
    ("orangutan", "animals"),
    ("pelican", "animals"),
    # Nature
    ("volcano", "nature"),
    ("rainbow", "nature"),
    ("hurricane", "nature"),
    ("mountain", "nature"),
    ("waterfall", "nature"),
    ("glacier", "nature"),
    ("tsunami", "nature"),
    ("avalanche", "nature"),
    ("blizzard", "nature"),
    ("tornado", "nature"),
    ("stalactite", "nature"),
    ("quicksand", "nature"),
    ("mangrove", "nature"),
    ("tundra", "nature"),
    ("savanna", "nature"),
    ("fjord", "nature"),
    ("lagoon", "nature"),
    ("plateau", "nature"),
    # Food
    ("chocolate", "food"),
    ("sandwich", "food"),
    ("avocado", "food"),
    ("spaghetti", "food"),
    ("cinnamon", "food"),
    ("broccoli", "food"),
    ("pineapple", "food"),
    ("blueberry", "food"),
    ("croissant", "food"),
    ("doughnut", "food"),
    ("mozzarella", "food"),
    ("guacamole", "food"),
    ("jalapeno", "food"),
    ("tiramisu", "food"),
    ("quesadilla", "food"),
    ("milkshake", "food"),
    ("watermelon", "food"),
    ("raspberry", "food"),
    # Technology
    ("telegram", "technology"),
    ("keyboard", "technology"),
    ("spaceship", "technology"),
    ("algorithm", "technology"),
    ("bluetooth", "technology"),
    ("satellite", "technology"),
    ("processor", "technology"),
    ("database", "technology"),
    ("software", "technology"),
    ("internet", "technology"),
    ("password", "technology"),
    ("microchip", "technology"),
    ("bandwidth", "technology"),
    ("hologram", "technology"),
    # Objects
    ("umbrella", "objects"),
    ("calendar", "objects"),
    ("treasure", "objects"),
    ("bicycle", "objects"),
    ("firework", "objects"),
    ("notebook", "objects"),
    ("telescope", "objects"),
    ("microscope", "objects"),
    ("binoculars", "objects"),
    ("parachute", "objects"),
    ("suitcase", "objects"),
    ("compass", "objects"),
    ("lantern", "objects"),
    ("magnifying glass", "objects"),
    ("chandelier", "objects"),
    ("trampoline", "objects"),
    # Places
    ("pyramid", "places"),
    ("library", "places"),
    ("labyrinth", "places"),
    ("cemetery", "places"),
    ("aquarium", "places"),
    ("colosseum", "places"),
    ("monastery", "places"),
    ("observatory", "places"),
    ("cathedral", "places"),
    ("parliament", "places"),
    ("amphitheater", "places"),
    ("lighthouse", "places"),
    # Jobs
    ("astronaut", "jobs"),
    ("detective", "jobs"),
    ("architect", "jobs"),
    ("pharmacist", "jobs"),
    ("economist", "jobs"),
    ("journalist", "jobs"),
    ("blacksmith", "jobs"),
    ("cartographer", "jobs"),
    ("sommelier", "jobs"),
    ("acrobat", "jobs"),
    ("navigator", "jobs"),
    ("geologist", "jobs"),
    # Music
    ("guitar", "music"),
    ("symphony", "music"),
    ("saxophone", "music"),
    ("accordion", "music"),
    ("xylophone", "music"),
    ("harmonica", "music"),
    ("orchestra", "music"),
    ("conductor", "music"),
    ("turntable", "music"),
    # Sports
    ("marathon", "sports"),
    ("fencing", "sports"),
    ("badminton", "sports"),
    ("bobsled", "sports"),
    ("gymnastics", "sports"),
    ("skateboard", "sports"),
    ("volleyball", "sports"),
    ("wrestling", "sports"),
    ("triathlon", "sports"),
    # Misc
    ("adventure", "misc"),
    ("carnival", "misc"),
    ("mystery", "misc"),
    ("champion", "misc"),
    ("labrador", "misc"),
    ("enchanted", "misc"),
    ("explosion", "misc"),
    ("brilliant", "misc"),
    ("disguise", "misc"),
    ("illusion", "misc"),
    ("sorcerer", "misc"),
    ("universe", "misc"),
    ("paradise", "misc"),
    ("forbidden", "misc"),
]

# Stages of the gallows, indexed by number of wrong guesses (0 to MAX_WRONG_GUESSES)
GALLOWS_STAGES = [
    """
```
  +---+
  |   |
      |
      |
      |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
      |
      |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
  |   |
      |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
 /|   |
      |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
 /|\\  |
      |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
 /|\\  |
 /    |
      |
=========
```
""",
    """
```
  +---+
  |   |
  O   |
 /|\\  |
 / \\  |
      |
=========
```
""",
]


def new_word(exclude_recent: list[str] | None = None) -> dict:
    pool = WORDS
    if exclude_recent:
        pool = [w for w in WORDS if w[0] not in exclude_recent] or WORDS
    word, category = random.choice(pool)
    return {
        "word": word,
        "category": category,
        "guessed_letters": [],
        "wrong_guesses": 0,
        "contributors": {},  # user_id (str) -> correct letters guessed count
    }


def render_blanks(state: dict) -> str:
    return " ".join(
        letter if (letter == " " or letter in state["guessed_letters"]) else "_"
        for letter in state["word"]
    )


def render_board(state: dict) -> str:
    gallows = GALLOWS_STAGES[min(state["wrong_guesses"], MAX_WRONG_GUESSES)]
    blanks = render_blanks(state)
    wrong_letters = sorted(
        l for l in state["guessed_letters"] if l not in state["word"]
    )
    wrong_display = ", ".join(wrong_letters) or "none yet"
    remaining = MAX_WRONG_GUESSES - state["wrong_guesses"]
    return (
        f"{gallows}\n"
        f"📁 Category: *{state['category']}*\n"
        f"🔤 Word: `{blanks}`\n"
        f"❌ Wrong letters: {wrong_display}\n"
        f"❤️ Lives left: {remaining}"
    )


def guess_letter(state: dict, letter: str, user_id: str) -> dict:
    """
    Apply a single-letter guess. Returns a result dict describing what happened:
    {status: "already_guessed" | "correct" | "wrong" | "win" | "lose", ...}
    """
    letter = letter.lower()
    if letter in state["guessed_letters"]:
        return {"status": "already_guessed"}

    state["guessed_letters"].append(letter)

    if letter in state["word"]:
        state["contributors"][user_id] = state["contributors"].get(user_id, 0) + 1
        # Win = every non-space character is guessed
        if all(c == " " or c in state["guessed_letters"] for c in state["word"]):
            return {"status": "win"}
        return {"status": "correct"}
    else:
        state["wrong_guesses"] += 1
        if state["wrong_guesses"] >= MAX_WRONG_GUESSES:
            return {"status": "lose"}
        return {"status": "wrong"}


def guess_word(state: dict, guess: str) -> bool:
    """Whole-word guess shortcut. Returns True if correct."""
    return guess.strip().lower() == state["word"]


def get_hint(state: dict) -> str | None:
    """
    Reveal one unguessed letter for free (does not count as a wrong guess).
    Returns the revealed letter, or None if every letter is already guessed.
    """
    unguessed = [c for c in set(state["word"]) if c not in state["guessed_letters"] and c != " "]
    if not unguessed:
        return None
    letter = random.choice(unguessed)
    state["guessed_letters"].append(letter)
    return letter
