import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sessions
class Paths(unittest.TestCase):
    def test_finds_media_paths_and_trims_punctuation(self):
        got = [p.decode() for p in sessions.paths_in(b'wrote "/a/out/hero.png", then ~/p/film.mp4. And /x/y/page.html) done /q/r.pdf/s')]
        self.assertEqual(got, ["/a/out/hero.png", "~/p/film.mp4", "/x/y/page.html"])
    def test_ignores_non_media(self):
        self.assertEqual(list(sessions.paths_in(b'/a/b/notes.txt /c/d.pngx relative/pic.png')), [])
class Attach(unittest.TestCase):
    def test_renders_get_their_sessions(self):
        data = {"days": [{"renders": [{"i": "a", "k": "img"}, {"i": "b", "k": "img"}]}]}
        paths = {"a": "/w/one.png", "b": "/w/two.png"}
        found = {"s1": {"title": "first", "at": 5, "paths": ["/w/one.png"]}, "s2": {"title": "", "at": 9, "paths": ["/w/one.png", "/w/two.png"]}}
        sessions.attach(data, paths, {}, found)
        self.assertEqual([s["id"] for s in data["sessions"]], ["s2", "s1"]); self.assertEqual(data["sessions"][0]["t"], "s2")
        self.assertEqual(data["days"][0]["renders"][0]["s"], [0, 1]); self.assertEqual(data["days"][0]["renders"][1]["s"], [0])
if __name__ == "__main__": unittest.main()
