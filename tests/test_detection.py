"""What turns an easter egg on, and what must not: songs, programs, window titles, your own words."""
import unittest

import helpers
assert helpers.ROOT.exists()                    # (helpers puts the repository on the path)
from buddy.eggs import egg_for_music, egg_for_program, egg_for_title
from buddy.outside import FILE_TITLE, NOT_GAMES, clean_track


class Music(unittest.TestCase):
    def check(self, cases, extra=None):
        for heard, egg in cases:
            with self.subTest(heard=heard):
                self.assertEqual(egg_for_music(heard, extra), egg)

    def test_turns_on(self):
        self.check([("Takaya Kuroda Baka Mitai", "yakuza"), ("ばかみたい 桐生一馬", "yakuza"),
                    ("Like a Dragon: Infinite Wealth OST - Prowl", "yakuza"), ("龍が如く 維新 サントラ", "yakuza"),
                    ("Kino Группа крови", "kino"), ("Кино Звезда по имени Солнце", "kino"),
                    ("Carlos Viola Blasphemous OST", "blasphemous"), ("Alexey Omelchuk Race Against Fate", "metro"),
                    ("Metro Exodus OST", "metro"), ("Lorien Testard Lumière", "expedition33"),
                    ("Clair Obscur: Expedition 33 OST - Une vie à t'aimer", "expedition33"),
                    ("Alice Duport-Percier Alicia", "expedition33")])

    def test_lookalikes_stay_off(self):
        self.check([("Metro Boomin Superhero", ""), ("Metro Station Shake It", ""),
                    ("Judas Priest Judgement of the Gods", ""), ("Ichiban (J-pop song)", ""),
                    ("Ninja Gaiden Black OST", ""), ("Infinite Stratos", ""), ("Kinoko Teikoku", ""), ("", ""),
                    ("Clair Obscur Sur la terre", ""), ("Expedition 333", ""), ("Lumière Testament", "")])

    def test_your_own_words(self):
        extra = {"yakuza": ["For Faith", "Receive You"], "not-an-egg": ["Anything"]}
        self.check([("Some Band - For Faith", "yakuza"), ("Anything at all", "")], extra)

    def test_first_egg_wins(self):
        self.assertEqual(egg_for_music("Kino Yakuza"), "kino")          # the registry's order


class Games(unittest.TestCase):
    def test_programs(self):
        self.assertEqual(egg_for_program("metroexodus"), ("metro", "Metro Exodus"))
        self.assertEqual(egg_for_program("yakuza0"), ("yakuza", "Yakuza 0"))
        self.assertEqual(egg_for_program("likeadragon8"), ("yakuza", "Infinite Wealth"))
        self.assertEqual(egg_for_program("blasphemous"), ("blasphemous", "Blasphemous"))
        for prog in ("sandfall-win64-shipping", "sandfall-wingdk-shipping", "expedition33_steam"):
            self.assertEqual(egg_for_program(prog), ("expedition33", "Expedition 33"))
        self.assertIsNone(egg_for_program("sandfall"))
        self.assertIsNone(egg_for_program("chrome"))

    def test_window_titles_start_with_the_game(self):
        for title, egg in (("Yakuza 0", "yakuza"), ("Like a Dragon: Infinite Wealth", "yakuza"), ("龍が如く7", "yakuza"),
                           ("Metro Exodus", "metro"), ("Blasphemous 2", "blasphemous"),
                           ("Clair Obscur: Expedition 33", "expedition33"), ("Expedition 33", "expedition33"),
                           ("Clair obscur.pdf - Adobe Acrobat", ""), ("Notes on Expedition 33", ""),
                           ("My yakuza notes - Notepad", ""), ("Watching Yakuza 0 - YouTube", "")):
            with self.subTest(title=title):
                self.assertEqual(egg_for_title(title), egg)

    def test_files_and_viewers_never_count(self):
        """A README image open in Photos kept the Yakuza theme on for an hour once."""
        self.assertTrue(FILE_TITLE.search("egg-yakuza.gif - Photos"))
        self.assertTrue(FILE_TITLE.search("Kiryu Baka Mitai.mp4 - VLC media player"))
        self.assertFalse(FILE_TITLE.search("Yakuza 0"))
        for prog in ("microsoft.photos", "vlc", "chrome", "brave", "windowsterminal", "code", "discord"):
            with self.subTest(program=prog):
                self.assertTrue(NOT_GAMES.match(prog))


class Tracks(unittest.TestCase):
    def test_clean_track(self):
        self.assertEqual(clean_track("Gruppa Krovi / Группа Крови", "Kino - Topic"), ("Gruppa Krovi", "Kino"))
        self.assertEqual(clean_track("Kino - Zvezda (Official Video)", "Some Channel"), ("Zvezda", "Kino"))
        self.assertEqual(clean_track("Song - Remastered", "Band", video=False), ("Song - Remastered", "Band"))


if __name__ == "__main__":
    unittest.main()
