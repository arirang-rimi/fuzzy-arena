# Fuzzy Arena

A top-down 2D arena shooter in which every enemy decides how to act using a **Mamdani fuzzy inference system written from scratch** in Python, with no fuzzy logic library.

CSE440: Artificial Intelligence, North South University, Fall 2026, by **Rimi Sarker** and **MD Samiur Rahman Himal**. Course instructor: Dr. Md. Sazzad Hossain.

![Game screen with the Fuzzy Inspector open](screenshot.png)

## How the enemy AI works

Each enemy reads three inputs every 0.2 seconds:

| Input | Range | Fuzzy terms |
| --- | --- | --- |
| Enemy health | 0 to 100 | low, medium, high |
| Distance to player | 0 to 700 px | near, medium, far |
| Player health | 0 to 100 | weak, medium, strong |

The inputs go through four Mamdani steps in `fuzzy.py`:

1. **Fuzzification:** triangular and trapezoidal membership functions
2. **Rule evaluation:** 13 IF-THEN rules, AND = min
3. **Aggregation:** max per output term
4. **Defuzzification:** centroid, giving one **aggression** value from 0 to 100

| Aggression | Behaviour |
| --- | --- |
| below 35 | **Flee:** run away and regenerate health |
| 35 to 65 | **Kite:** keep distance and shoot |
| above 65 | **Charge:** rush the player |

Press **Tab** in the game to open the **Fuzzy Inspector**, which shows all four steps live for the enemy nearest your cursor. Press **C** to switch to a hand-written if-else (crisp) controller for comparison.

![Membership functions](membership_functions.png)

## Results

A scripted player played 30 rounds against each controller, using the same random seeds in both modes:

| Measure | Fuzzy | Crisp (if-else) |
| --- | --- | --- |
| Mean survival time | 74.7 s | 84.9 s |
| Time spent fleeing | 18.1% | 11.0% |
| Time spent charging | 28.0% | 23.2% |
| Time spent kiting | 53.9% | 65.7% |

Fuzzy enemies ended the player's run sooner (Welch's t-test, p = 0.003) and used all three behaviours more evenly.

## Run it

```bash
pip install -r requirements.txt
python game.py          # play (use python3 on macOS)
python fuzzy.py         # print sample inferences
python plot_mfs.py      # redraw the membership function figure
```

On Python 3.14, install **pygame-ce** (already in `requirements.txt`), not plain `pygame`, which has no ready-made build for 3.14.

To play without installing anything, open `index.html` in a browser. It's a JavaScript port with the same fuzzy engine, rules and balance.

## Controls

| Key | Action |
| --- | --- |
| W A S D | Move |
| Arrow keys | Shoot in that direction |
| Space or mouse click | Shoot toward the cursor |
| Tab | Show or hide the Fuzzy Inspector |
| C | Switch fuzzy / crisp enemies |
| R | Restart |
| Esc | Quit |

Every finished round is saved to `results.csv` (mode, wave, kills, survival time, behaviour shares).

## Files

| File | What it does |
| --- | --- |
| `fuzzy.py` | Membership functions, the 13 rules and the Mamdani inference engine |
| `game.py` | The pygame game, crisp baseline, Fuzzy Inspector and results logging |
| `plot_mfs.py` | Draws `membership_functions.png` |
| `index.html` | Browser version of the game |
