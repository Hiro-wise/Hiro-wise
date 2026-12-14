"""Render one fight to a vertical MP4.

  python3 render_fight.py kaen yomi --seed 3 -o out/kaen_vs_yomi.mp4
  python3 render_fight.py --random -o out/random.mp4   (close matchups only)
  python3 render_fight.py --list
"""
import argparse
import os
import random

from ballfight.roster import ROSTER
from ballfight.render import Renderer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a", nargs="?")
    ap.add_argument("b", nargs="?")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--random", action="store_true")
    ap.add_argument("--title", default="ANIME BALL CLASH")
    ap.add_argument("--no-sound", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--close", action="store_true",
                    help="search seeds for a nail-biter (winner ends at <=25 HP, 18-40 s fight)")
    ap.add_argument("-o", "--out", default=None)
    args = ap.parse_args()
    if args.list:
        for k, v in ROSTER.items():
            print(f"{k:8s} {v['name']:8s} {v['title']:22s} {v['ability']}")
        return
    rng = random.Random()
    a, b = args.a, args.b
    if args.random or not (a and b):
        # only pick matchups that are close (30-70% in the validated balance table)
        try:
            from ballfight.tuned import MATCHUPS
            fair = [p for p, w in MATCHUPS.items() if 0.30 <= w <= 0.70]
        except ImportError:
            fair = []
        a, b = rng.choice(fair) if fair else rng.sample(list(ROSTER), 2)
    seed = args.seed if args.seed is not None else rng.randrange(1_000_000)
    if args.close and args.seed is None:
        from ballfight.sim import run_match
        for _ in range(500):
            w, t, hp = run_match(a, b, seed)
            if w and hp <= 25 and 18 <= t <= 40:
                break
            seed = rng.randrange(1_000_000)
    out = args.out or f"out/{a}_vs_{b}_{seed}.mp4"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    info = Renderer(a, b, seed, title=args.title, sound=not args.no_sound).render(out)
    print(f"{out}: {a} vs {b} seed {seed} -> {info}")


if __name__ == "__main__":
    main()
