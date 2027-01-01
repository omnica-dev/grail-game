# Grail Game — MVP

Old-school ASCII-art text adventure with a typed parser. This MVP is a
**complete, finishable short quest** (the earlier slice ended at the cave):
misty road → castle → moat → permits window → forest/orchard → cave of
small terrors → bridge riddle → shrine → the Grail (win / THE END).

Original parody writing throughout; no movie dialogue, scenes, or
characters reproduced.

## Run

```sh
python3 grail_game.py            # play in a terminal
python3 grail_game.py --demo     # scripted winning playthrough
python3 -m unittest test_grail_game -v
```

No dependencies (Python 3 standard library only).

## What's in the MVP

- 9 locations, each with ASCII art, description, and listed exits
- Parser: directions / `GO NORTH`, `TAKE`, `EXAMINE`, `TALK TO`,
  `GIVE … TO …`, `ANSWER`, `UNLOCK … WITH …`, `USE COCONUTS`,
  `INVENTORY`, `SCORE`, `MAP`, `HELP`
- Item/puzzle chain: rubber duck → quest permit; berries → fed terror →
  brass key; bridge riddle (3 wrong answers = river, recoverable);
  locked grate → Grail
- Progressive `HINT` command, silliness score out of 100
- `SAVE [file]` / `LOAD [file]` (JSON, default `grail_save.json`)
- Win ending with final score/move count; soft-fail states only

`demo-transcript.txt` is the recorded `--demo` run (23 moves, 100/100).

## Honest limits / polish stage

- Terminal only in this MVP. Browser release (Pyodide running this same
  file) is the planned next step, not included here.
- One short quest (~10–15 minutes). More chapters, NPCs, and a nonsense
  item chain are future content, not missing plumbing — the engine is
  data-driven (`LOCATIONS`/`EXITS`) so chapters are additive.
- No sound, no graphics beyond ASCII (by design).
