# Ball fight research notes

## What the two reference videos show

I looked at stills taken every 3 to 4 seconds (I can't hear audio, so sound isn't covered here).

**Clip 1 (44 s, 576x1024 vertical, 30 fps).** It's TikTok footage with the header "GAME: ANIME BALL FIGHTS".
- A square arena is centred in a vertical frame. A glowing purple line splits the arena into a "Day" half (sun rays) and a "Night" half (darker). This suggests the zones give buffs.
- Three or more ball fighters have anime hair. HP is a big number printed on each ball. Not every fighter starts at the same HP (100 vs 50).
- Weapons swing around the balls: a moon-halberd and a dark chain-spear. One fire explosion takes out a big chunk (-50). White dashed arrows show where a ball is about to launch.
- Red damage numbers pop up (-6, -4.8), and a small HP bar appears over a ball when it's hit. The clip ends on "ROUND FINISHED".

**Clip 2 (77 s).** This is a 1v1 where both fighters start at 100.
- One fighter is a white-haired ball with a blue magic-circle shield and a staff. The other has a brown crown or wing shape.
- Abilities include a purple lightning bolt, a white beam, green "+1" heal popups, and an **"Adapted: X (50%)"** callout. That last one is an adaptation mechanic: the fighter takes less damage from a source the more often it's hit by it.
- It's a slow attrition fight that comes down to single-digit HP. Long, close finishes keep people watching.

## The wider format

- **Weapon Ball Battles (Earclacks, TikTok, from July 2025)** made the format popular. Two circles bounce around a box, each with a spinning weapon, and **every weapon gets stronger with each hit**:
  - the sword gains damage, the dagger gains spin speed and the bow gains arrows;
  - the spear gets longer, the shield gets wider and the scythe adds poison.

  Fans went on to make their own "underground leagues", crossovers and "training arc" edits. ([Know Your Meme](https://knowyourmeme.com/memes/weapon-ball-battles-earclacks))
- **Roblox "Ball vs Ball"** plays best of three in a walled square arena, and balls use their abilities automatically. Ball families (Ball, Explosion, Flyer) play differently. Matchups work like rock-paper-scissors: ranged beats melee, arena-prep beats ranged and melee beats arena-prep. ([games.gg guide](https://games.gg/roblox/guides/roblox-ball-vs-ball-beginners-guide/))
- **Roblox "Anime Ball"** is a different genre: a Blade-Ball-style dodgeball with anime abilities. ([Sportskeeda](https://sportskeeda.com/roblox-news/roblox-anime-ball-how-play-gamepasses))
- Mobile apps like "Weapon Ball Fight" and "Ball Clash - Video Creator" exist only to generate these clips, which shows there's demand for a generator. ([App Store](https://apps.apple.com/app/id6749248257), [App Store](https://apps.apple.com/us/app/-/id6744844060))

## How the fights work (the mechanics we copied as *mechanics*, not art)

| Mechanic | Typical rule | Our version |
|---|---|---|
| Movement | Constant-speed bouncing, no friction | Speed eases back to each fighter's base speed after knockback. Walls reflect with a tiny random angle so a fight can never get stuck in a loop. |
| Body collision | Elastic bounce | Mass-weighted elastic bounce. Only the monk deals damage with it. |
| Weapon hit | A spinning weapon touches the enemy body | The weapon is a line from the ball outward. A hit deals damage, knocks the enemy back and starts a 0.35 s cooldown. |
| Clash / parry | Two weapons meet, both spins reverse | The same, plus sparks, a "clang" and a short hit-stop. |
| Scaling | Each hit makes the weapon stronger | Every fighter has one visible stat that grows, shown live under the arena. |
| HP | 100, damage as floating numbers | Matches that. A delayed white "chip" bar shows the damage taken. |
| Ending | Last ball alive | Adds anti-stall: after 40 s the arena closes in, and after 60 s damage ramps up. |

## What keeps these watchable (and what the renderer does about it)

1. **The hook comes in the first second.** A "KAEN vs YOMI" slam is followed by "FIGHT!" within 1.4 s.
2. **You can read the comeback building.** The live scaling stat ("DMG 12.5", "POISON x8") is in big text.
3. **Hits feel heavy.** Each hit gets a hit-stop of a few frozen frames, screen shake, a white flash, sparks and pop-in damage numbers.
4. **The sound is ASMR-like.** Bounces, clangs and booms are synthesised, so there are no licensing issues.
5. **Fights are close.** The balancer targets a 50% win rate for every fighter and a median fight of about 30 s.
6. **The ending is clear.** A K.O. freeze is followed by a winner card showing the HP left and the time.
7. **It suits vertical video.** The frame is 1080x1920 and the bottom ~250 px are left clear for TikTok and Shorts buttons.
