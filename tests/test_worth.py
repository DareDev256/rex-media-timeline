import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import collect
K = 1000
def row(rel, size=500 * K, t=100, proj="p"): return (t, "/root/p/" + rel, proj, size, rel)
def paths(rows): return sorted(os.path.basename(r[1]) for r in rows)
class Worth(unittest.TestCase):
    def test_keeps_finished_work(self):
        rows, hid = collect.worth([row("out/hero.png"), row("out/promo.mp4"), row("docs/report.pdf", 90 * K)])
        self.assertEqual(paths(rows), ["hero.png", "promo.mp4", "report.pdf"]); self.assertEqual(hid, {})
    def test_size_floors(self):
        rows, hid = collect.worth([row("a.png", 30 * K), row("b.mp4", 100 * K), row("c.pdf", 10 * K)])
        self.assertEqual(rows, []); self.assertEqual(hid["too small"], 3)
    def test_draft_folders_and_names(self):
        rows, hid = collect.worth([row("raw/a.png"), row("docs/screenshots/b.png"), row("out/contact-sheet.png"), row("out/frame-12.png"), row("out/keep.png")])
        self.assertEqual(paths(rows), ["keep.png"]); self.assertEqual(hid["draft folders"], 2); self.assertEqual(hid["sheets and frames"], 2)
    def test_page_pictures_and_your_list(self):
        rows, hid = collect.worth([row("artifact-sources/x/pic.png"), row("vf/a.png"), row("out/b.png")], ["vf"])
        self.assertEqual(paths(rows), ["b.png"]); self.assertEqual(hid["page pictures"], 1); self.assertEqual(hid["your list"], 1)
    def test_poster_frame_follows_video(self):
        rows, hid = collect.worth([row("out/film.mp4"), row("out/film.png")])
        self.assertEqual(paths(rows), ["film.mp4"]); self.assertEqual(hid["poster frames"], 1)
    def test_numbered_run_collapses_to_newest(self):
        rows, hid = collect.worth([row(f"out/shot-{n:03d}.png", t=n) for n in range(8)])
        self.assertEqual(len(rows), 1); self.assertEqual(rows[0][3], 7); self.assertEqual(os.path.basename(rows[0][1]), "shot-007.png")
    def test_video_in_tests_folder_kept_images_not(self):
        rows, hid = collect.worth([row("tests/2026-12-11/cut-v3.mp4"), row("tests/2026-12-11/b.png"), row("raw/c.mp4")])
        self.assertEqual(paths(rows), ["cut-v3.mp4"]); self.assertEqual(hid["draft folders"], 2)
    def test_versions_keep_final(self):
        rows, hid = collect.worth([row("out/film-v1.mp4", t=5), row("out/film-final.mp4", t=1), row("out/film-v2.mp4", t=9)])
        self.assertEqual(paths(rows), ["film-final.mp4"]); self.assertEqual(hid["versions"], 2)
    def test_caps(self):
        rows, hid = collect.worth([row(f"out/{chr(97 + n)}pic.png", t=n, proj="a") for n in range(26)] )
        self.assertEqual(len(rows), collect.PER_PROJECT); self.assertEqual(hid["over the day cap"], 26 - collect.PER_PROJECT)
    def test_pages_are_kept(self):
        rows, hid = collect.worth([row("docs/pages/x/page.html", 2 * K)])
        self.assertEqual([r[4] for r in rows], ["page"])
if __name__ == "__main__": unittest.main()
