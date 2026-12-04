"""What an easter egg is: a game (or a band) with its triggers, its look and its scenes, all in one module.

To add one, copy an existing egg (metro.py is the simplest game, kino.py the simplest music-only one), change
it, and list it in ALL in buddy/eggs/__init__.py. Nothing else in the code names a game.
"""


class Egg:
    """One easter egg. A subclass sets the attributes and overrides the hooks it needs."""
    key = ""            # its name: in the view (view["egg"]), in the outfit and in settings ("egg_words")
    name = ""           # the title shown while one of its games runs, when the program isn't in game_names
    line = ""           # the subtitle under that title
    music = None        # regex (compiled) over "artist title" of what's playing that turns it on
    programs = None     # regex matched from the start of running program names (lowercase, no ".exe")
    titles = None       # regex matched against window titles; they must start with the game's name
    game_names = {}     # program name (spaces removed) → a proper title ("metroexodus" → "Metro Exodus")

    def subtitle(self, view):
        """The line under the game's title while idle."""
        return self.line

    def scene(self, view, now):
        """Which of its scenes to show (view["eggscene"]), for eggs with several; None: just the one."""
        return None

    def outdoor(self, view):
        """Is its idle scene out in the open? Then the weather (rain, snow, fog...) falls on it too."""
        return False

    def own_sky(self, sky):
        """The weather its outdoor scene shows, given the real one (None: none). By default, the real one."""
        return sky

    def starry(self, view):
        """Is its outdoor scene a night sky (a shooting star can cross it)? Else the UFO comes instead."""
        return False

    def dress(self, k, view):
        """Adjust the mascot's keyword arguments before it's drawn (its hat, outfit, scarf...). The outfit
        defaults to the egg's key."""

    def behind(self, d, view, x, y, k):
        """Draw just before the mascot, e.g. what it carries on its back. k: the mascot's arguments."""

    def idle(self, st):
        """Its idle scene: a list of (draw_fn(d), duration_ms). st: the stage (render/scenes.py): st.mascot,
        st.base_y, st.view and friends."""
        raise NotImplementedError

    def backdrop(self, d, view, n):
        """While Claude works: drawn first, behind the weather and the mascot. n: the frame number."""

    def overlay(self, d, view, n, length):
        """While Claude works: drawn over the weather's back layer, behind the mascot."""
