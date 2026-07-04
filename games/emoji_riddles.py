"""
Emoji Riddles game.

Bot posts an emoji sequence representing a movie/phrase/object.
Anyone in the group can guess by typing in chat.
First correct guess wins the round and earns points.

Two difficulty modes:
  - easy: short titles / 1-2 word objects
  - hard: full sentences or longer phrases
"""

import random

# Each entry: (emoji clue, list of acceptable answers (lowercase), category)
EASY_RIDDLES = [
    # Movies
    ("🦁👑", ["lion king", "the lion king"], "movie"),
    ("🕷️👨", ["spiderman", "spider-man", "spider man"], "movie"),
    ("🧊👑", ["frozen"], "movie"),
    ("🦈🌊", ["jaws"], "movie"),
    ("👽📞🏠", ["et", "e.t.", "e.t"], "movie"),
    ("🚢🧊💔", ["titanic"], "movie"),
    ("🐠🔍", ["finding nemo"], "movie"),
    ("🃏🦇", ["joker"], "movie"),
    ("🍫🏭", ["willy wonka"], "movie"),
    ("👻🚫", ["ghostbusters"], "movie"),
    ("🦖🏝️", ["jurassic park"], "movie"),
    ("🐝🎥", ["bee movie"], "movie"),
    ("🤖❤️🌱", ["wall-e", "walle"], "movie"),
    ("👦🧙‍♂️⚡", ["harry potter"], "movie"),
    ("🦋🎨", ["butterfly effect"], "movie"),
    ("🧙‍♂️💍🌋", ["lord of the rings"], "movie"),
    ("👸🏼❄️", ["snow white"], "movie"),
    ("🦇👨🌃", ["batman"], "movie"),
    ("🐭🏰", ["cinderella"], "movie"),
    ("🍿🎬👨‍🦯", ["scent of a woman"], "movie"),
    ("🐟🔍🌊", ["finding dory"], "movie"),
    ("🧟‍♂️🌍", ["world war z"], "movie"),
    ("🚀👨‍🚀🌙", ["apollo 13"], "movie"),
    ("🦸‍♂️🔴🔵💊", ["the matrix"], "movie"),
    ("🤠🐍👒", ["indiana jones"], "movie"),
    ("🦁🐯🐻", ["wizard of oz"], "movie"),
    ("🧜‍♀️🌊👑", ["the little mermaid"], "movie"),
    ("🐻🍯🌲", ["winnie the pooh"], "movie"),
    ("🌹👹🏰", ["beauty and the beast"], "movie"),
    ("🧚‍♀️✨🧒", ["peter pan"], "movie"),
    ("🐘🌪️🎪", ["dumbo"], "movie"),
    ("🦌❄️🛷", ["bambi"], "movie"),
    ("🐶🐕🏠", ["101 dalmatians"], "movie"),
    ("🦁🐗🐦🌍", ["the lion king"], "movie"),
    ("🔫🍸🕵️", ["james bond", "007"], "movie"),
    ("🧛‍♂️🌙❤️", ["twilight"], "movie"),
    ("🌀🦸‍♂️⚡", ["thor"], "movie"),
    ("🕸️🏙️👊", ["spiderman"], "movie"),
    ("🐉🧝‍♀️🏹", ["how to train your dragon"], "movie"),
    ("🐸💚🌿", ["shrek"], "movie"),
    ("🌮🍕🤖", ["transformers"], "movie"),
    ("🐧🎩🎪", ["happy feet"], "movie"),
    ("🐠🐟🦈🌊", ["nemo"], "movie"),
    ("🤖🚗💥", ["transformers"], "movie"),
    ("🦸‍♀️⭐🌟", ["wonder woman"], "movie"),
    ("🕵️🔍🧩", ["sherlock holmes"], "movie"),
    ("🐼🥋🥊", ["kung fu panda"], "movie"),
    ("🧝‍♂️🌲🏹", ["lord of the rings"], "movie"),
    ("🚂💨❄️🎄", ["the polar express"], "movie"),
    ("🐙🌊🏴‍☠️", ["pirates of the caribbean"], "movie"),
    # TV Shows
    ("🟠⚫🔒👩", ["orange is the new black"], "tv show"),
    ("🧟‍♂️🔫🌾", ["the walking dead"], "tv show"),
    ("🐉👸🔥", ["game of thrones"], "tv show"),
    ("🍕🤓🔬", ["breaking bad"], "tv show"),
    ("☂️🌧️🎭", ["grey's anatomy"], "tv show"),
    ("🕵️🧠💊", ["house md", "house"], "tv show"),
    ("👨‍👩‍👧‍👦🏠🌻", ["modern family"], "tv show"),
    ("🤣🛋️☕", ["friends"], "tv show"),
    ("🔵🟡⚫🤣", ["the simpsons"], "tv show"),
    ("🧪👨‍🔬💀", ["breaking bad"], "tv show"),
    ("🏝️✈️💥", ["lost"], "tv show"),
    ("🦸‍♂️🦸‍♀️💥🌆", ["the avengers"], "tv show"),
    ("🩺🏥❤️", ["greys anatomy"], "tv show"),
    ("📺🛸👽🌽", ["stranger things"], "tv show"),
    ("🎮👾🏠🌲", ["minecraft"], "game"),
    # Objects & Actions
    ("🌧️☔🐱🐶", ["raining cats and dogs"], "idiom"),
    ("🍞🧈", ["bread and butter"], "idiom"),
    ("⏰🐦", ["early bird"], "idiom"),
    ("🐝📕", ["spelling bee"], "phrase"),
    ("🌙🚶", ["moonwalk"], "action"),
    ("🔥👨", ["firefighter", "fireman"], "job"),
    ("🍕🇮🇹", ["pizza"], "food"),
    ("☕🌅", ["morning coffee"], "phrase"),
    ("🔑🏠", ["house key", "home"], "object"),
    ("🎸🎤🎶", ["rock music", "rock star"], "music"),
    ("📱💬", ["texting", "messaging"], "action"),
    ("🎂🕯️🎉", ["birthday"], "event"),
    ("🌍✈️🧳", ["travel", "vacation"], "activity"),
    ("🎯🏹", ["target", "archery"], "activity"),
    ("📚🎓🏫", ["school", "education"], "place"),
    ("🌮🌯🥙", ["taco", "burrito", "wrap"], "food"),
    ("🏋️‍♂️💪", ["gym", "workout"], "activity"),
    ("🎭🎪", ["theatre", "theater"], "place"),
    ("🎨🖌️", ["painting", "art"], "activity"),
    ("🧁🎂🍰", ["cake", "cupcake"], "food"),
    ("🚀🌌⭐", ["space", "astronaut"], "concept"),
    ("🦊🌲", ["fox in the woods", "fox"], "animal"),
    ("🐺🌕", ["wolf", "werewolf"], "animal"),
    ("🦅🌤️", ["eagle", "freedom"], "animal"),
    ("🐊🌿🌊", ["crocodile", "alligator"], "animal"),
    ("🦓🌍", ["zebra"], "animal"),
    ("🦩🌸", ["flamingo"], "animal"),
    ("🐠🌊🌈", ["tropical fish", "clown fish"], "animal"),
    ("🎄🎁🎅", ["christmas"], "holiday"),
    ("🥚🐰🌸", ["easter"], "holiday"),
    ("🎃👻🕷️", ["halloween"], "holiday"),
    ("💍👰🤵", ["wedding"], "event"),
    ("🌙⭐😴", ["goodnight", "good night"], "phrase"),
    ("🚗🏁🏎️", ["race car", "racing"], "activity"),
    ("🎻🎹🎺", ["orchestra", "classical music"], "music"),
    ("🌋💥🔥", ["volcano"], "nature"),
    ("🌊🏄‍♂️", ["surfing"], "activity"),
    ("🏔️❄️🧗", ["mountain climbing", "hiking"], "activity"),
    ("🕯️🛁🌹", ["romantic", "romance"], "concept"),
]

HARD_RIDDLES = [
    # Proverbs
    ("🍎📅🚫👨‍⚕️", ["an apple a day keeps the doctor away"], "proverb"),
    ("🐦🤲💰🌳", ["money doesn't grow on trees"], "proverb"),
    ("🦅🦅🦅🤝", ["birds of a feather flock together"], "proverb"),
    ("🚫🍳🚫🥚🍳", ["you can't make an omelette without breaking eggs"], "proverb"),
    ("🌧️☁️➡️🌈", ["every cloud has a silver lining"], "proverb"),
    ("🌅🐛➡️🦋", ["good things take time", "patience is a virtue"], "proverb"),
    ("🤐🦁🌙", ["let sleeping dogs lie"], "proverb"),
    ("🪨🗜️💎", ["pressure makes diamonds"], "proverb"),
    ("🧹🏠➡️🧹🏘️", ["charity begins at home"], "proverb"),
    ("🐟🎣🍽️➡️🎣🐟🐟🐟🍽️", ["give a man a fish you feed him for a day teach him to fish you feed him for life"], "proverb"),
    ("👥👁️👁️➡️👥🏔️", ["two heads are better than one"], "proverb"),
    ("🏃‍♂️🚶‍♂️🚫⏰", ["better late than never"], "proverb"),
    ("🔥🔥❌💨", ["fight fire with fire"], "proverb"),
    ("🧵🪡✂️➡️👗", ["measure twice cut once"], "proverb"),
    ("🪵🌊🚣", ["go with the flow"], "proverb"),
    ("🌱🌧️☀️➡️🌳", ["as you sow so shall you reap"], "proverb"),
    ("🐌🐢🏆", ["slow and steady wins the race"], "proverb"),
    ("🚪🔑➡️🚪🪟", ["when one door closes another opens"], "proverb"),
    ("🌊🏊‍♂️🚫⏳", ["you can't stop the waves but you can learn to surf"], "proverb"),
    ("🤝✊🤲", ["united we stand divided we fall"], "proverb"),
    # Fairy tales & stories
    ("🐺👦🐑😱", ["the boy who cried wolf"], "story"),
    ("🐢🐇🏁🐢🏆", ["the tortoise and the hare"], "story"),
    ("🐜🦗☀️❄️", ["the ant and the grasshopper"], "story"),
    ("👧🔴🧥🐺🍪👵", ["little red riding hood"], "story"),
    ("3️⃣🐷🏠🐺💨", ["the three little pigs"], "story"),
    ("👦🐐🐐🐐🌉👹", ["the three billy goats gruff"], "story"),
    ("🛌👧3️⃣🐻🥣", ["goldilocks and the three bears"], "story"),
    ("👦🪓🌱☁️🏰👹", ["jack and the beanstalk"], "story"),
    ("👸💋🐸🤴", ["the princess and the frog"], "story"),
    ("👦🤥👃📏🪵", ["pinocchio"], "story"),
    ("🧜‍♀️🌊🤴💔", ["the little mermaid"], "story"),
    ("🧵🌙👰🧝‍♂️", ["rumpelstiltskin"], "story"),
    ("👸🍎😴🤴💋", ["snow white and the seven dwarfs"], "story"),
    ("🕛👠🎃", ["cinderella"], "story"),
    ("🐦➡️🦢🦢🦢", ["the ugly duckling"], "story"),
    ("🧒🌟⭐🪵🤥", ["pinocchio"], "story"),
    ("🦁🐀🌐🤝", ["androcles and the lion"], "story"),
    ("🐦🦊🍇🚫", ["the fox and the grapes"], "story"),
    # Movie quotes
    ("🧝‍♀️💍1️⃣🌋💍🌑", ["one ring to rule them all"], "movie quote"),
    ("🦁👑💀🐗🐦", ["hakuna matata"], "movie quote"),
    ("🚢⚓🧊💔🎻", ["my heart will go on"], "movie quote"),
    ("🌙🌟😴🛌👶", ["twinkle twinkle little star"], "nursery rhyme"),
    ("🐑👧⬛⬛🧶3️⃣", ["baa baa black sheep"], "nursery rhyme"),
    ("🦸‍♂️🕸️🏙️🦹‍♂️🟢", ["with great power comes great responsibility"], "movie quote"),
    ("🏃‍♂️💨🍫🎁", ["life is like a box of chocolates"], "movie quote"),
    ("🌌⚔️🌌👨‍👦", ["i am your father", "luke i am your father"], "movie quote"),
    ("🐠🌊👨‍👦🦈", ["just keep swimming"], "movie quote"),
    ("👑🦁🌍🌅", ["everything the light touches is our kingdom"], "movie quote"),
    ("🦸‍♂️🇺🇸🛡️⚔️", ["i can do this all day"], "movie quote"),
    ("🧙‍♂️⚪💀🌑", ["you shall not pass"], "movie quote"),
    ("🪞👸🌍🍎", ["mirror mirror on the wall"], "movie quote"),
    ("🐟🌊🧭🏠", ["just keep swimming", "finding nemo"], "movie quote"),
    ("🤖👶🌌", ["i am your father"], "movie quote"),
    ("🧠🐇🕳️", ["curiouser and curiouser"], "movie quote"),
    ("🍕🏠🚗🌧️", ["if you build it they will come"], "movie quote"),
    ("🥄❌", ["there is no spoon"], "movie quote"),
    ("🌪️🐕🏠🚫🇺🇸", ["we're not in kansas anymore"], "movie quote"),
    ("👻😱8️⃣", ["i see dead people"], "movie quote"),
    # Idioms
    ("⭐🐦🚫🎤", ["a little bird told me"], "idiom"),
    ("🐍🛢️💵👀", ["snake oil salesman"], "idiom"),
    ("🍰🍴2️⃣👀", ["you can't have your cake and eat it too"], "idiom"),
    ("🔥🐸💦", ["out of the frying pan into the fire"], "idiom"),
    ("🐺👗👵🛏️", ["a wolf in sheep's clothing"], "idiom"),
    ("🌅🌅👋🌅", ["the early bird catches the worm"], "idiom"),
    ("🤐🐟🐟🐟", ["there are plenty more fish in the sea"], "idiom"),
    ("⛈️🚪➡️🌞", ["every storm runs out of rain"], "idiom"),
    ("🐘🚪🤐", ["elephant in the room"], "idiom"),
    ("🌧️🐱🐶⬇️", ["it's raining cats and dogs"], "idiom"),
    ("🐦✋🌲2️⃣", ["a bird in the hand is worth two in the bush"], "idiom"),
    ("🧊🌊👀", ["tip of the iceberg"], "idiom"),
    ("🎻🔥🌆", ["fiddling while rome burns"], "idiom"),
    ("🐄🏠🔒💥❌", ["closing the barn door after the horse has bolted"], "idiom"),
    ("🥊👺🏆", ["beating around the bush"], "idiom"),
    ("☁️9️⃣🚶‍♂️", ["walking on cloud nine"], "idiom"),
    ("🐈⬛🌧️", ["it's raining cats and dogs"], "idiom"),
    ("🦶👞👟", ["put yourself in someone else's shoes"], "idiom"),
    ("🩸💧🪨", ["you can't get blood from a stone"], "idiom"),
    ("🦴🐕🐕", ["let sleeping dogs lie"], "idiom"),
    ("🔔🙉🚫", ["turn a deaf ear"], "idiom"),
    ("🎭😂😢", ["laugh and the world laughs with you"], "idiom"),
    ("🎨🖼️📸", ["a picture is worth a thousand words"], "idiom"),
    ("🧂🌊🌊", ["adding fuel to the fire"], "idiom"),
    ("🌊🐟🪣", ["a small fish in a big pond"], "idiom"),
    ("🎯🏹💘", ["hit the nail on the head"], "idiom"),
    ("🌙⭐🌙🌟", ["once in a blue moon"], "idiom"),
    ("🧱🏗️🚫🌧️", ["don't cross the bridge before you come to it"], "idiom"),
    ("🔑🔒🎯", ["key to success"], "idiom"),
    ("📞🔕🌊", ["silence is golden"], "idiom"),
    ("⚡💡🧠", ["strike while the iron is hot"], "idiom"),
    ("🎤🎵🚶‍♀️", ["walk the talk"], "idiom"),
    ("🪞🪟🗑️", ["people who live in glass houses shouldn't throw stones"], "idiom"),
    ("🌹🌹🌹💀", ["every rose has its thorn"], "idiom"),
    ("🎪🎠🎡", ["the show must go on"], "idiom"),
    ("🏔️⛏️💎", ["strike gold"], "idiom"),
    ("🌊🏊‍♂️🦈", ["swim with the sharks"], "idiom"),
    ("🐌🏃‍♂️", ["slow and steady"], "idiom"),
    ("🎭🎭🎭", ["all the world's a stage"], "idiom"),
]


def new_riddle(difficulty: str = "easy", exclude_recent: list[str] | None = None) -> dict:
    """Pick a random riddle from the chosen difficulty, avoiding recently used ones."""
    bank = HARD_RIDDLES if difficulty == "hard" else EASY_RIDDLES
    pool = bank
    if exclude_recent:
        pool = [r for r in bank if r[0] not in exclude_recent] or bank
    emoji, answers, category = random.choice(pool)
    return {"emoji": emoji, "answers": answers, "category": category, "difficulty": difficulty}


def check_guess(state: dict, guess: str) -> bool:
    """Case-insensitive, whitespace-trimmed exact match against any accepted answer."""
    guess_clean = guess.strip().lower()
    return guess_clean in state["answers"]


def get_hint(state: dict) -> str:
    """Reveal word count + first letter of the primary answer, e.g. '2 words, starts with B'."""
    answer = state["answers"][0]
    word_count = len(answer.split())
    first_letter = answer[0].upper()
    word_label = "word" if word_count == 1 else "words"
    return f"{word_count} {word_label}, starts with *{first_letter}*"
