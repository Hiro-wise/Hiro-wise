"""Auto-balance the roster by simulating many matches.

Method
  1. Round robin: every pair of fighters plays N matches with different
     seeds (spawn corner alternates every seed, so neither side is favoured).
  2. Each fighter's overall win rate w is measured.
  3. Its damage multiplier is nudged: power *= (0.5 / w) ** gain, with the gain shrinking each pass.
  4. A global damage scale is nudged so the median fight lasts ~TARGET s.
  5. Repeat, average the last 5 iterates (cancels noise), then validate with a larger, fresh set of seeds and write
     BALANCE.md plus ballfight/tuned.py.

Usage: python3 balance.py [--iters 12] [--n 100] [--final 400] [--target 30]
"""
import argparse
import itertools
import math
import os
import statistics
from multiprocessing import Pool

from ballfight.roster import ROSTER
from ballfight.sim import run_match

KEYS = list(ROSTER)


def _job(args):
    a, b, seeds, power, g = args
    out = []
    for s in seeds:
        w, t, hp = run_match(a, b, s, power, g)
        out.append((w, t, hp))
    return a, b, out


def round_robin(power, g, n, seed0, pool):
    jobs = [(a, b, range(seed0, seed0 + n), power, g) for a, b in itertools.combinations(KEYS, 2)]
    wins = {k: 0 for k in KEYS}
    games = {k: 0 for k in KEYS}
    pair = {}
    durs = []
    for a, b, res in pool.imap_unordered(_job, jobs):
        wa = sum(1 for w, _, _ in res if w == a)
        wb = sum(1 for w, _, _ in res if w == b)
        pair[(a, b)] = wa / n
        pair[(b, a)] = wb / n
        wins[a] += wa
        wins[b] += wb
        games[a] += n
        games[b] += n
        durs += [t for _, t, _ in res]
    wr = {k: wins[k] / games[k] for k in KEYS}
    return wr, pair, durs


def _update(power, g, wr, med, gain, target):
    power = dict(power)
    for k in KEYS:
        f = (0.5 / max(0.05, wr[k])) ** gain
        power[k] *= max(0.75, min(1.33, f))
    # keep the average power at 1.0 and put the scale into g
    mean = sum(power.values()) / len(power)
    for k in KEYS:
        power[k] /= mean
    g *= mean * max(0.8, min(1.25, (med / target) ** 0.7))
    return power, g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=12)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--final", type=int, default=400)
    ap.add_argument("--target", type=float, default=30.0)
    ap.add_argument("--resume", action="store_true", help="start from ballfight/tuned.py, only validate + correct")
    args = ap.parse_args()

    power = {k: 1.0 for k in KEYS}
    g = 1.6
    hist = []
    if args.resume:
        from ballfight.tuned import POWER, GLOBAL_DMG
        power, g = dict(POWER), GLOBAL_DMG
        args.iters = 0
    with Pool(os.cpu_count()) as pool:
        for it in range(args.iters):
            wr, _, durs = round_robin(power, g, args.n, 1000 * (it + 1), pool)
            med = statistics.median(durs)
            spread = max(wr.values()) - min(wr.values())
            print(f"iter {it:2d}  g={g:.2f}  median={med:5.1f}s  spread={spread:.3f}  " +
                  " ".join(f"{k[:4]}={wr[k]:.2f}" for k in KEYS), flush=True)
            gain = 0.15 + 0.5 * (1 - it / args.iters)  # damped: big steps first, fine steps later
            power, g = _update(power, g, wr, med, gain, args.target)
            hist.append((dict(power), g))

        # average the last few iterates to cancel sampling noise
        if hist:
            tail = hist[-5:]
            power = {k: statistics.mean(p[k] for p, _ in tail) for k in KEYS}
            g = statistics.mean(gg for _, gg in tail)

        # Validate on fresh seeds. Win rate jumps at damage "breakpoints" (the number of
        # hits needed to take 100 HP), so correct in small steps and keep the best config.
        best = None
        for v in range(6):
            wr, pair, durs = round_robin(power, g, args.final, 10_000_000 + v * 100_000, pool)
            dev = max(abs(w - 0.5) for w in wr.values())
            print(f"validate {v}: dev={dev:.3f} " + " ".join(f"{k[:4]}={wr[k]:.3f}" for k in KEYS), flush=True)
            if best is None or dev < best[0]:
                best = (dev, dict(power), g, wr, pair, durs)
            if dev <= 0.04:
                break
            power, g = _update(power, g, wr, statistics.median(durs), 0.12, args.target)
        _, power, g, wr, pair, durs = best

    med = statistics.median(durs)
    with open(os.path.join("ballfight", "tuned.py"), "w") as fh:
        fh.write("# Written by balance.py. Do not edit by hand.\n")
        fh.write(f"GLOBAL_DMG = {g:.4f}\n")
        fh.write("POWER = {\n")
        for k in KEYS:
            fh.write(f"    {k!r}: {power[k]:.4f},\n")
        fh.write("}\n")
        fh.write("# Validated win rate of row fighter vs column fighter\n")
        fh.write("MATCHUPS = {\n")
        for (a, b), w in sorted(pair.items()):
            fh.write(f"    ({a!r}, {b!r}): {w:.3f},\n")
        fh.write("}\n")

    n_total = args.final * (len(KEYS) - 1)
    lines = ["# Balance report", "",
             f"Validation: {args.final} matches per pair, {len(KEYS)} fighters, "
             f"{args.final * len(KEYS) * (len(KEYS) - 1) // 2} matches total on fresh seeds.",
             f"Median fight length: **{med:.1f}s** "
             f"(10th to 90th percentile {sorted(durs)[len(durs) // 10]:.1f}s to "
             f"{sorted(durs)[len(durs) * 9 // 10]:.1f}s). Global damage scale {g:.3f}.", "",
             "## Overall win rate", "",
             "| Fighter | Win rate | 95% margin | Damage multiplier | Worst matchup | Best matchup |",
             "|---|---|---|---|---|---|"]
    for k in sorted(KEYS, key=lambda k: -wr[k]):
        moe = 1.96 * math.sqrt(wr[k] * (1 - wr[k]) / n_total)
        opp = [o for o in KEYS if o != k]
        worst = min(opp, key=lambda o: pair[(k, o)])
        best = max(opp, key=lambda o: pair[(k, o)])
        lines.append(f"| {ROSTER[k]['name']} | {wr[k] * 100:.1f}% | ±{moe * 100:.1f} | "
                     f"x{power[k] * g:.2f} | {ROSTER[worst]['name']} {pair[(k, worst)] * 100:.0f}% | "
                     f"{ROSTER[best]['name']} {pair[(k, best)] * 100:.0f}% |")
    lines += ["", "## Matchup matrix (row's win % against column)", "",
              "| | " + " | ".join(ROSTER[k]["name"][:4] for k in KEYS) + " |",
              "|---" * (len(KEYS) + 1) + "|"]
    for a in KEYS:
        row = [ROSTER[a]["name"]]
        for b in KEYS:
            row.append("-" if a == b else f"{pair[(a, b)] * 100:.0f}")
        lines.append("| " + " | ".join(row) + " |")
    with open("BALANCE.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
