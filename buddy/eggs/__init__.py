"""Easter eggs: games and music with scenes and outfits of their own. One module per egg (see base.py).

ALL is the registry, in priority order: when what's playing matches two eggs, the first one wins.
"""
import re

from buddy.eggs import blasphemous, expedition33, kino, metro, yakuza

ALL = (kino.EGG, blasphemous.EGG, metro.EGG, yakuza.EGG, expedition33.EGG)
EGGS = {e.key: e for e in ALL}
EGG_NAMES = {e.key: e.name for e in ALL if e.programs}         # the ones that are games


def own_words(extra):
    """{egg key: regex} from your own "egg_words" lists in claude-screen.json."""
    out = {}
    for key, words in (extra or {}).items():
        words = [re.escape(str(w)) for w in (words or []) if str(w).strip()]
        if key in EGGS and words:
            out[key] = re.compile("|".join(words), re.I)
    return out


def egg_for_music(heard, extra=None):
    """The egg that "artist title" of what's playing turns on, or ""."""
    if not heard:
        return ""
    rules = [(e.music, e.key) for e in ALL if e.music] + [(rx, key) for key, rx in own_words(extra).items()]
    return next((key for rx, key in rules if rx.search(heard)), "")


def egg_for_program(name):
    """(egg key, game title) for a running program name (lowercase, no .exe), or None."""
    for e in ALL:
        if e.programs and e.programs.match(name):
            return e.key, e.game_names.get(name.replace(" ", ""), e.name)
    return None


def egg_for_title(title, extra=None):
    """The egg a window title belongs to (it must start with the game's name), or ""."""
    rules = [(e.titles, e.key) for e in ALL if e.titles] + [(rx, key) for key, rx in own_words(extra).items()]
    return next((key for rx, key in rules if rx.search(title)), "")
