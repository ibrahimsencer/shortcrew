"""Fast checks with no models or media: python -m unittest discover tests"""
import unittest
import numpy as np
from shortcrew.pipeline import captions
from shortcrew.quality import check as Q
from shortcrew import brand as B


class Units(unittest.TestCase):
    def test_captions_break_on_punctuation_and_length(self):
        ws = [dict(text=t, start=i * .3, end=i * .3 + .25) for i, t in enumerate("An octopus has three hearts. Two of them push blood through the gills.".split())]
        cs = captions(ws)
        self.assertEqual(cs[0]["text"], "An octopus has three hearts.")
        self.assertTrue(all(len(c["text"].split()) <= 5 for c in cs))
        self.assertTrue(all(cs[i]["b"] <= cs[i + 1]["a"] + 1e-9 for i in range(len(cs) - 1)))

    def test_captions_keep_written_words_when_heard_differs(self):
        from shortcrew.pipeline import spell_as_written
        out = spell_as_written("push blood through the".split(), [("push", 0, .3), ("bloods", .3, .7), ("rough", .7, 1), ("the", 1, 1.2)])
        self.assertEqual([w for w, *_ in out], ["push", "blood", "through", "the"])
        out = spell_as_written("blood through".split(), [("bloods", 0, .5), ("rough", .5, 1), ("x", 1, 1.2)])
        self.assertEqual([w for w, *_ in out], ["blood", "through"]); self.assertLessEqual(out[-1][2], 1.2)

    def test_norm_joins_thousands_and_drops_tags(self):
        self.assertEqual(Q.norm("It cost 1,500 [laughs] dollars."), ["it", "cost", "1500", "dollars"])

    def test_harshness_separates_dull_from_bright(self):
        sr = 32000; t = np.arange(sr * 3) / sr
        dull = .3 * np.sin(2 * np.pi * 220 * t)
        bright = dull + .2 * np.sin(2 * np.pi * 8000 * t)
        self.assertLess(Q.harshness(dull.astype(np.float32), sr), Q.MUSIC_WARN)
        self.assertGreater(Q.harshness(bright.astype(np.float32), sr), Q.MUSIC_ERR)

    def test_example_brand_loads(self):
        b = B.load("curio")
        self.assertIn("<svg", b["_logo_svg"])
        self.assertTrue(B.music_for(b, "curious").endswith(".m4a"))


if __name__ == "__main__":
    unittest.main()
