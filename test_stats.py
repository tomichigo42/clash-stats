"""Tests sur des combats fictifs : python -m unittest"""
import tempfile
import unittest
from pathlib import Path

from build_db import build
from collect import read_jsonl, run

TAG = "2PGQ9QQQP"


def cards(first=1, level=14, evo=0):
    return [{"id": i, "name": f"C{i}", "level": level, "maxLevel": 16,
             **({"evolutionLevel": evo} if evo and i == first else {})}
            for i in range(first, first + 8)]


def battle(n, mine=1, theirs=0, kind="PvP", month="12", **kw):
    return {"type": kind, "battleTime": f"2026{month}01T{n:06d}.000Z",
            "team": [{"tag": "#" + TAG, "crowns": mine, "cards": kw.get("deck", cards())}],
            "opponent": [{"tag": f"#OPP{n}", "crowns": theirs, "cards": cards(20, 15)}]}


class StatsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / "data"

    def collect(self, log, trophies=100, players=(TAG,)):
        def get(path, token):
            if "BAD" in path:
                raise RuntimeError("HTTP 404")
            return log if path.endswith("battlelog") else {"name": "T", "trophies": trophies}
        return run([{"tag": "#" + p} for p in players], "x", self.data, get)

    def stored(self):
        return [b for f in self.data.glob("battles/*/*.jsonl") for b in read_jsonl(f)]

    def test_dedoublonnage(self):
        self.collect([battle(n) for n in range(25)])
        self.collect([battle(n) for n in range(10, 35)])
        self.assertEqual(len(self.stored()), 35)
        self.assertFalse((self.data / "gaps.jsonl").exists())

    def test_trou_detecte_une_fois(self):
        self.collect([battle(1)])
        self.collect([battle(50), battle(51)])
        self.collect([battle(50), battle(51)])
        gaps = read_jsonl(self.data / "gaps.jsonl")
        self.assertEqual(len(gaps), 1)
        self.assertIn("000050", gaps[0]["before"])

    def test_decoupage_par_mois(self):
        self.collect([battle(1, month="11"), battle(2)])
        self.assertEqual(sorted(p.stem for p in self.data.glob("battles/*/*")), ["2026-11", "2026-12"])

    def test_profil_seulement_si_change(self):
        for trophies in (100, 100, 130):
            self.collect([], trophies)
        self.assertEqual(len(read_jsonl(self.data / f"profiles/{TAG}.jsonl")), 2)

    def test_un_joueur_en_echec_ne_bloque_pas_les_autres(self):
        self.assertEqual(self.collect([battle(1)], players=("BAD", TAG)), 1)
        self.assertEqual(len(self.stored()), 1)

    def test_base(self):
        two = battle(5)
        two["team"].insert(0, {"tag": "#AMI", "crowns": 1, "cards": cards(40)})
        self.collect([battle(1), battle(2, 0, 1), battle(3, deck=cards(evo=1)),
                      battle(4, kind="pathOfLegend"), two])
        db = build(self.data, Path(self.tmp.name) / "t.db")
        self.addCleanup(db.close)
        ladder = db.execute("SELECT battles, win_rate, avg_level_gap FROM deck_stats "
                            "WHERE mode='ladder' ORDER BY battles DESC").fetchall()
        self.assertEqual(ladder, [(2, 50.0, -1.0), (1, 100.0, -1.0)])
        self.assertEqual(db.execute("SELECT COUNT(*) FROM battles WHERE mode='classe'").fetchone()[0], 1)
        duo = db.execute("SELECT cards FROM battles JOIN decks USING(deck_id) WHERE mode='2v2'").fetchone()
        self.assertIn("C1", duo[0])
        self.assertNotIn("C40", duo[0])
        self.assertEqual(db.execute("SELECT battles, win_rate FROM opponent_card_stats WHERE opp_card='C20' "
                                    "AND mode='ladder' ORDER BY battles DESC").fetchone(), (2, 50.0))


if __name__ == "__main__":
    unittest.main()
