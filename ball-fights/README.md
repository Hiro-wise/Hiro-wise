# Anime Ball Clash: 2D vector ball fight generator

This tool generates vertical (1080x1920, 60 fps) anime ball fight videos with sound, ready to post on TikTok, Shorts or Reels.

Two anime-styled ball fighters bounce around a neon arena. Each has a unique ability that scales during the fight. The physics are deterministic, so every fight comes from a seed and a pair of fighters can be replayed exactly. The roster is balanced by simulating thousands of matches (see [BALANCE.md](BALANCE.md)).

Research and design notes: [RESEARCH.md](RESEARCH.md).

## Quick start

```bash
pip install pycairo numpy          # ffmpeg must be on PATH
python3 render_fight.py --list     # show the roster
python3 render_fight.py kaen yomi --seed 7 -o out/kaen_vs_yomi.mp4
python3 render_fight.py --random   # random matchup + random seed
python3 balance.py                 # re-tune after changing any fighter
```

The same fighters with the same seed always give the same fight, so a good seed can be replayed.

## Roster

![Roster](docs/roster.png)

All characters are original designs built on familiar anime archetypes. All fighters have 100 HP and the same size.

| Fighter | Archetype | Weapon / ability | What scales |
|---|---|---|---|
| KAEN, Blazing Blade | Hot-headed swordsman | Katana | Damage grows with every hit (the blade glows hotter) |
| RAIKO, Thunder Fang | Lightning ninja | Kunai, lightning dash every 3.5 s | Spin speed per hit |
| YUKINA, Frost Shrine Maiden | Ice priestess | Ice staff slows on hit, 3 ice shards every 4.5 s | Controls the enemy |
| GORO, Iron Fist Monk | Bare-knuckle monk | No weapon: body slams, dash every 2.5 s | Damage +1 and speed +5% per slam |
| YOMI, Shadow Reaper | Reaper | Scythe | +1 permanent poison stack per hit |
| HOSHI, Starfall Archer | Idol archer | Bow, volleys every second, keeps distance | +1 arrow per 3 arrow hits |
| TETSUO, Steel Bastion | Tank | Shield blocks blades and projectiles and bashes | Shield gets wider with every block |
| KOHAKU, Nine-Tail Trickster | Fox spirit | War fan, teleports behind the enemy and slashes every 3.2 s | Guaranteed damage |
| RYUJIN, Dragon Caller | Summoner | Homing dragon fireball with area explosion | Burst damage |
| KAIZEN, Wheel of Adaptation | Stoic adaptor | Heavy hammer | Resists each damage type more every time it's hit |

## Rules

- Balls bounce elastically and keep their speed. Weapons orbit and hit on contact, with a 0.35 s cooldown and knockback.
- When two weapons meet they **clash**: both spins reverse and sparks fly. Blades destroy arrows and shards, and they set fireballs off early.
- **Anti-stall:** after 40 s the arena closes in, and after 60 s damage ramps up. At 120 s the fighter with more HP wins.

## Files

- `ballfight/roster.py`: fighter data (names, colours, stats, ability text)
- `ballfight/sim.py`: physics and abilities (headless, deterministic)
- `ballfight/art.py`: vector art for fighters, weapons and projectiles (pycairo)
- `ballfight/render.py`: HUD, effects, hit-stop, intro and KO card, video encoding
- `ballfight/audio.py`: synthesised sound effects (no samples or licences needed)
- `ballfight/tuned.py`: balance multipliers written by `balance.py`
- `balance.py`: round-robin auto-balancer that writes `BALANCE.md`
