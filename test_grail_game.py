"""Scripted playthrough + parser/save-load tests for Grail Game MVP."""
import tempfile
import unittest
from pathlib import Path

from grail_game import DEMO_SCRIPT, MAX_SCORE, Game


def run(commands):
    lines = []
    game = Game(out=lines.append)
    for cmd in commands:
        if not game.command(cmd):
            break
    return game, "\n".join(lines)


class GrailGameTest(unittest.TestCase):
    def test_full_playthrough_wins_with_max_score(self):
        game, text = run(DEMO_SCRIPT)
        self.assertTrue(game.won)
        self.assertEqual(game.score, MAX_SCORE)
        self.assertIn("THE END", text)
        self.assertIn("THE GRAIL", game.inventory)

    def test_permit_gate_blocks_unpermitted(self):
        game, text = run(["NORTH", "NORTH", "NORTH"])
        self.assertEqual(game.place, "gate")
        self.assertIn("No permit", text)

    def test_riddle_three_wrong_answers_dumps_to_forest(self):
        prefix = DEMO_SCRIPT[:DEMO_SCRIPT.index("TALK TO KEEPER")]
        game, text = run(prefix + ["ANSWER FISH", "ANSWER ROCK",
                                   "ANSWER TAXES"])
        self.assertEqual(game.place, "forest")
        self.assertNotIn("riddle_solved", game.flags)
        # Recoverable: walk back and answer correctly.
        game2_text = []
        game.out = game2_text.append
        game.command("NORTH")
        game.command("ANSWER DUCK")
        self.assertIn("riddle_solved", game.flags)

    def test_terror_cannot_be_fought_or_robbed_awake(self):
        prefix = DEMO_SCRIPT[:DEMO_SCRIPT.index("GIVE BERRIES TO TERROR")]
        game, text = run(prefix + ["FIGHT TERROR", "TAKE KEY"])
        self.assertNotIn("BRASS KEY", game.inventory)
        self.assertIn("undefeated", text)

    def test_save_load_roundtrip(self):
        game, _ = run(DEMO_SCRIPT[:10])  # through TAKE STICK, in forest
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "save.json")
            game.save(path)
            restored = Game(out=lambda *_: None)
            self.assertTrue(restored.load(path))
            self.assertEqual(restored.place, game.place)
            self.assertEqual(restored.score, game.score)
            self.assertEqual(restored.inventory, game.inventory)
            self.assertEqual(restored.flags, game.flags)
            # And the restored game can still be finished.
            rest = DEMO_SCRIPT[10:]
            for cmd in rest:
                if not restored.command(cmd):
                    break
            self.assertTrue(restored.won)

    def test_load_missing_file_is_graceful(self):
        game = Game(out=lambda *_: None)
        self.assertFalse(game.load("/nonexistent/nope.json"))
        self.assertEqual(game.place, "road")

    def test_parser_synonyms_and_hint(self):
        game, text = run(["go north", "hint", "x clerk", "i", "score"])
        self.assertEqual(game.place, "castle")
        self.assertIn("Hint:", text)
        self.assertIn("COCONUT SHELLS", text)


if __name__ == "__main__":
    unittest.main()
