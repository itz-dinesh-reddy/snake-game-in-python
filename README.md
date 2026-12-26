# Snake — Wrap-Around Classic Rules

A polished take on classic Nokia *Snake*, built with Python and Pygame. It keeps the classic rule set, except the walls wrap around instead of ending the game: leave one edge and the snake emerges from the opposite edge. The presentation uses a procedurally textured forest floor, smooth movement, shaded apples, and synthesized sound effects. No image or audio assets are required.

## Rules

- **One food item at a time** appears on the board.
- **Eat food** to score **+1 point** and grow the snake by **one segment**.
- **Walls wrap around** — exiting one edge brings the snake in from the opposite edge.
- **Biting your own body ends the game.**
- **You cannot reverse directly into yourself** — opposite-direction turns are ignored.
- **Fixed speed** — the snake moves at a constant pace.
- **Full board** — filling every cell ends the run with a win.

There are no bonus apples, power-ups, mazes, levels, or speed changes.

## Features

- **Smooth movement** — fixed-timestep logic with interpolated rendering, including seamless passage across wrapped edges.
- **Natural visuals** — textured grass tiles, a wooden frame, a shaded apple with stem and leaf, a snake with eyes, tongue, sheen, and back patterns, plus drop shadows and eating particles.
- **High score persistence** — your best score is saved to `highscore.txt` next to the game.
- **Responsive controls** — up to two queued turns make quick cornering reliable while blocking 180° reversals.
- **Procedural sound effects** — eating, win, and game-over sounds are generated at runtime. If no audio device is available, the game plays silently.
- **Pause & restart** — pause freezes movement and particles; the game also pauses automatically if the window loses focus.
- **Game-over card** — explains that you bit yourself, with final score, best score, and a "NEW BEST!" callout.

## Requirements

- Python 3.8+
- Pygame Community Edition (`pygame-ce`)

## Installation

```bash
cd "snake game"
python -m pip install -r requirements.txt
```

## How to Run

```bash
python snake_game.py
```

## Controls

| Key | Action |
|-----|--------|
| Arrow Keys / WASD | Change direction |
| Space | Pause / resume |
| R | Restart immediately (any time) |
| Q / ESC | Quit |

## Files

- `snake_game.py` — All game code, rendering, particles, and synthesized audio
- `requirements.txt` — Python dependencies
- `README.md` — This file
- `highscore.txt` — Created automatically the first time you set a high score

## License

MIT — free to use, modify, and release publicly.
