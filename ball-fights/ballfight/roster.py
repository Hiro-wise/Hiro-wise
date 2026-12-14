"""The roster: 10 original anime-styled ball fighters.

Every fighter has 100 HP, the same radius and one signature mechanic that
*scales during the fight* (the hook that keeps short-form fight videos
watchable: you can see the comeback building).

Numbers here are the tuned values produced by balance.py. `power` is a
per-fighter damage multiplier that the balancer adjusts; the effective
damage shown on cards is base damage x power.
"""

ROSTER = {
    "kaen": dict(
        name="KAEN", title="Blazing Blade",
        color=(0.93, 0.22, 0.18), color2=(1.0, 0.62, 0.15),
        skin=(1.0, 0.86, 0.74), hair=(0.85, 0.12, 0.1), hair_style="spiky",
        eye=(0.95, 0.35, 0.1),
        speed=380, mass=1.0, weapon="katana", wlen=92, dmg=3.5, spin=4.2,
        ability="Katana. Damage grows with every hit.",
    ),
    "raiko": dict(
        name="RAIKO", title="Thunder Fang",
        color=(1.0, 0.82, 0.1), color2=(0.55, 0.35, 1.0),
        skin=(1.0, 0.87, 0.76), hair=(1.0, 0.86, 0.2), hair_style="messy",
        eye=(0.4, 0.3, 1.0),
        speed=430, mass=0.9, weapon="kunai", wlen=66, dmg=4.0, spin=6.5,
        ability="Kunai. Every hit: spins faster. Lightning dash every 3.5s.",
    ),
    "yukina": dict(
        name="YUKINA", title="Frost Shrine Maiden",
        color=(0.45, 0.82, 1.0), color2=(0.85, 0.97, 1.0),
        skin=(1.0, 0.9, 0.84), hair=(0.92, 0.96, 1.0), hair_style="long",
        eye=(0.2, 0.6, 1.0),
        speed=360, mass=1.0, weapon="staff", wlen=82, dmg=3.5, spin=3.8,
        ability="Ice staff chills on hit (slow). Ice shards every 4.5s.",
    ),
    "goro": dict(
        name="GORO", title="Iron Fist Monk",
        color=(1.0, 0.55, 0.12), color2=(0.95, 0.85, 0.3),
        skin=(0.93, 0.72, 0.55), hair=(0.25, 0.18, 0.12), hair_style="bald",
        eye=(0.35, 0.2, 0.1),
        speed=400, mass=1.6, weapon=None, wlen=0, dmg=6.0, spin=0,
        ability="No weapon. Body slams. Every hit: faster and harder.",
    ),
    "yomi": dict(
        name="YOMI", title="Shadow Reaper",
        color=(0.55, 0.22, 0.85), color2=(0.2, 0.9, 0.5),
        skin=(0.92, 0.86, 0.9), hair=(0.18, 0.1, 0.28), hair_style="hood",
        eye=(0.85, 0.1, 0.35),
        speed=380, mass=1.0, weapon="scythe", wlen=96, dmg=2.0, spin=3.5,
        ability="Scythe. Every hit: +1 poison stack (forever).",
    ),
    "hoshi": dict(
        name="HOSHI", title="Starfall Archer",
        color=(1.0, 0.45, 0.72), color2=(1.0, 0.9, 0.4),
        skin=(1.0, 0.88, 0.8), hair=(1.0, 0.55, 0.78), hair_style="twintails",
        eye=(0.95, 0.3, 0.6),
        speed=380, mass=0.9, weapon="bow", wlen=44, dmg=1.8, spin=3.0,
        ability="Bow. Every 3 arrow hits: +1 arrow per volley.",
    ),
    "tetsuo": dict(
        name="TETSUO", title="Steel Bastion",
        color=(0.55, 0.62, 0.72), color2=(0.3, 0.8, 1.0),
        skin=(0.9, 0.75, 0.62), hair=(0.22, 0.25, 0.3), hair_style="flattop",
        eye=(0.2, 0.6, 0.9),
        speed=340, mass=2.0, weapon="shield", wlen=45, dmg=4.0, spin=2.5,
        ability="Shield blocks blades and shots. Every block: bigger shield.",
    ),
    "kohaku": dict(
        name="KOHAKU", title="Nine-Tail Trickster",
        color=(1.0, 0.6, 0.2), color2=(1.0, 0.95, 0.85),
        skin=(1.0, 0.88, 0.78), hair=(0.98, 0.62, 0.22), hair_style="foxears",
        eye=(0.95, 0.75, 0.1),
        speed=400, mass=0.9, weapon="fan", wlen=58, dmg=3.0, spin=5.0,
        ability="War fan. Blinks behind the enemy and slashes every 3.2s.",
    ),
    "ryujin": dict(
        name="RYUJIN", title="Dragon Caller",
        color=(0.15, 0.72, 0.45), color2=(1.0, 0.45, 0.1),
        skin=(0.98, 0.85, 0.72), hair=(0.1, 0.4, 0.3), hair_style="horns",
        eye=(1.0, 0.55, 0.0),
        speed=360, mass=1.1, weapon="claw", wlen=46, dmg=2.0, spin=3.0,
        ability="Homing dragon fireball every 3.2s. Explodes in an area.",
    ),
    "kaizen": dict(
        name="KAIZEN", title="Wheel of Adaptation",
        color=(0.95, 0.95, 0.98), color2=(1.0, 0.8, 0.2),
        skin=(0.97, 0.93, 0.9), hair=(0.95, 0.95, 1.0), hair_style="wheel",
        eye=(0.9, 0.7, 0.1),
        speed=340, mass=1.4, weapon="hammer", wlen=86, dmg=6.0, spin=2.6,
        ability="Heavy hammer. Adapts: each hit of a type hurts it less.",
    ),
}

# Per-fighter damage multiplier, written by balance.py.
POWER = {k: 1.0 for k in ROSTER}

try:  # tuned values, if the balancer has been run
    from .tuned import POWER as _TUNED, GLOBAL_DMG as _G
    POWER.update(_TUNED)
    GLOBAL_DMG = _G
except ImportError:
    GLOBAL_DMG = 1.0
