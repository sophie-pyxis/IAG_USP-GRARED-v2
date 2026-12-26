"""Draw every figure and write the page of this repository.

What it does: places boxes, arrows, bars and lines, and fills them with measured numbers.
Who calls it: `tasks.py docs`; tests/test_documents.py calls it to see that no file is stale.
What it returns: `build` returns a dictionary from path to text; `main` writes it for both languages.

    docs/results.json -> figures() + site() --+--> en-GB: docs/index.html,    docs/img/
                                              +--> pt-BR: docs/pt/index.html, docs/img/pt/
"""

# Lets annotations use modern syntax on every supported version.
from __future__ import annotations

# Results are stored as JSON.
import json

# Bars of very different sizes need a logarithmic scale.
import math

# Stars need places that look random and never change.
import random

# sys gives the exit code when a translation is missing.
import sys

# Paths work the same on all systems.
from pathlib import Path

# The results mix numbers, texts and lists.
from typing import Any

# The language of figures and page.
import words

# The engine that draws and refuses bad layouts.
from figures import BACKGROUND, INK_SOFT, KINDS, LINE, Figure, sequence

# The template of the page.
from page import Page, render

# The repository is the folder above tools/.
ROOT = Path(__file__).resolve().parents[1]
# Address of the repository, used for the links of the page.
REPO = "https://github.com/sophie-pyxis/IAG_USP-GRARED-v2"


# Every number in a figure comes from this file.
def results() -> dict[str, Any]:
    """Return the measured results."""
    # Written by tools/study.py.
    loaded: dict[str, Any] = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
    # Ready for the drawings.
    return loaded


# Mistakes are stored as a list, and the figures ask for them by name.
def cost(data: dict[str, Any], start: str) -> float:
    """Return the error of the mistake whose name begins with these words."""
    # Exactly one name fits; a renamed mistake stops the build here.
    (found,) = [row["error"] for row in data["mistakes"] if row["mistake"].startswith(start)]
    # In mGal, always positive.
    return float(found)


# Lights on curved paths are needed only by the hero.
def dot(path: str, colour: str, seconds: float, delay: float) -> str:
    """Return a light that travels along a path for ever."""
    # The class lets the motion switch hide it.
    start = f'<circle class="dot" r="3.4" fill="{colour}" aria-hidden="true">'
    # A negative start keeps the lights out of step.
    motion = f'dur="{seconds:g}s" begin="-{delay:g}s" repeatCount="indefinite" path="{path}"'
    # SMIL also works in a README, where scripts do not run.
    return f"{start}<animateMotion {motion}/></circle>"


# Colours of the night: top and bottom of each gradient.
SHADES = {
    # The sky is darker at the top.
    "sky": ("#050816", "#24386a"),
    # The Moon is warmer at the bottom.
    "moon": ("#fff7d6", "#e8cf8a"),
    # The heavy body under the hill.
    "body": ("#fb7185", "#9f3450"),
}
# The beds of rock, from the surface down: height at the left, height of the fold, colour.
BEDS = [
    # Soil and weathered rock.
    (300, 128, "#3f5b3a"),
    # Sandstone.
    (316, 116, "#b9814d"),
    # Shale.
    (340, 98, "#7d5a45"),
    # Limestone.
    (364, 80, "#a98f6b"),
    # Old sandstone.
    (390, 60, "#6d4634"),
    # Basement of crystalline rock.
    (418, 40, "#3b2a35"),
]
# Pull lines from the ground to the Moon: start point and bend.
PULLS = [
    # Far to the left of the hill.
    (70, 300, 210, 40),
    # On the slope.
    (160, 262, 300, 20),
    # Beside the meter.
    (240, 196, 380, 24),
    # Behind the geophysicist.
    (400, 196, 480, 70),
    # On the other slope.
    (480, 262, 525, 140),
    # Under the Moon.
    (566, 297, 575, 200),
    # Far to the right.
    (672, 298, 640, 200),
]
# Centre of the Moon, where all pull lines end.
MOON = (590, 92)


# The sky is drawn first, so that everything else covers it.
def _sky(figure: Figure, chance: random.Random) -> None:
    """Draw stars, the Moon with its glow, and the far mountains."""
    # The sky fills the whole scene; the ground is painted over it.
    figure.raw('<rect x="12" width="736" height="466" fill="url(#hero-sky)"/>')
    # Enough stars for a dark place far from the city.
    for index in range(85):
        # Stars stay above the hills.
        x, y = chance.uniform(20, 740), chance.uniform(8, 215)
        # Most stars are small.
        size = chance.choice((0.8, 0.8, 1.1, 1.6))
        # Each one twinkles at its own time.
        style = f"animation-delay:-{chance.uniform(0, 4):.1f}s"
        # One star in three has the class, because a sky where all blink is restless.
        light = f'class="twinkle" style="{style}"' if index % 3 == 0 else ""
        # A plain point of light.
        figure.raw(f'<circle {light} cx="{x:.0f}" cy="{y:.0f}" r="{size}" fill="#e6edff" opacity=".85"/>')
    # Three rings of light around the Moon, wide and faint first.
    for radius, strength in ((120, 0.05), (88, 0.08), (64, 0.13)):
        # The rings are still, because the lights on the lines already move.
        figure.raw(f'<circle cx="{MOON[0]}" cy="{MOON[1]}" r="{radius}" fill="#fde68a" opacity="{strength}"/>')
    # The Moon itself.
    figure.raw(f'<circle cx="{MOON[0]}" cy="{MOON[1]}" r="44" fill="url(#hero-moon)"/>')
    # Its seas, as soft patches.
    for x, y, radius in ((574, 80, 10), (600, 74, 7), (604, 102, 11), (580, 110, 6), (590, 92, 4)):
        # Low contrast keeps the disc quiet.
        figure.raw(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="#b99f5e" opacity=".45"/>')
    # Mountains far away close the horizon.
    ridge = "M12 262L92 214 150 244 236 190 316 240 420 206 520 250 610 212 690 246 748 222V466H12z"
    # Dark blue, as distant mountains look at night.
    figure.raw(f'<path d="{ridge}" fill="#16223f"/>')


# The ground is what the survey is about, so it takes half of the picture.
def _rock(figure: Figure, chance: random.Random) -> None:
    """Draw the folded beds and the heavy body that the survey looks for."""
    # Each bed covers the lower part of the one before.
    for left, fold, colour in BEDS:
        # The hill is the top of a fold, so every bed follows its shape.
        top = left - fold
        # A smooth curve up to the crest and down again.
        shape = f"M12 {left}C120 {left} 190 {top} 300 {top}S480 {left + 6} 748 {left - 4}V466H12z"
        # A thin light edge separates the beds.
        figure.raw(f'<path d="{shape}" fill="{colour}" stroke="#f2e3c6" stroke-opacity=".22" stroke-width="1.2"/>')
    # Short strokes give the basement a texture.
    for _ in range(70):
        # Only at the bottom, where the rock is oldest.
        x, y = chance.uniform(30, 730), chance.uniform(426, 460)
        # They follow the beds.
        figure.raw(f'<path d="M{x:.0f} {y:.0f}l{chance.uniform(5, 14):.0f} -1" stroke="#f2e3c6" stroke-opacity=".16"/>')
    # The pull of the heavy body, as rings around it.
    for radius in (92, 72, 52):
        # An open ring, flat like the body.
        ring = f'<ellipse class="breathe" cx="312" cy="376" rx="{radius}" ry="{radius * 0.56:g}" fill="none" '
        # The same red as the body.
        figure.raw(f'{ring}stroke="#fda4af" stroke-opacity=".7" stroke-width="1.6" stroke-dasharray="3 6"/>')
    # An irregular shape, because no ore body is a perfect ball.
    body = "M276 374c6-22 32-28 52-20s30 22 20 38-38 18-56 8-20-10-16-26z"
    # Bright enough to be found under the beds.
    figure.raw(f'<path d="{body}" fill="url(#hero-body)" stroke="#ffd5dc" stroke-opacity=".5"/>')


# The people and the instrument come last, in front of everything.
def _crew(figure: Figure) -> None:
    """Draw the meter on its tripod and the geophysicist who reads it."""
    # The legs of the tripod stand on the crest of the hill.
    figure.raw(
        '<path d="M284 176L300 146 316 174M300 146V176" stroke="#d7dee3" stroke-width="3.4" fill="none" stroke-linecap="round"/>'
    )
    # The box of the meter.
    figure.raw(
        '<rect x="279" y="104" width="42" height="44" rx="7" fill="#10181c" stroke="#6ee7b7" stroke-width="2.6"/>'
    )
    # The spring is a zigzag, as in a textbook, and it moves slowly as with the tide.
    figure.raw(
        '<g class="float"><path d="M300 112l-6 3 12 4-12 4 12 4-6 3" fill="none" stroke="#6ee7b7" stroke-width="2"/>'
    )
    # The mass hangs at its end.
    figure.raw('<circle cx="300" cy="136" r="5" fill="#facc15"/></g>')
    # The person who reads the dial, seen from the side.
    figure.raw(
        '<path d="M350 182l5-28 6-18 11 2 4 22 1 24h-8l-4-20-6 19z" fill="#1d2b4d" stroke="#a9bbe0" stroke-width="1.4"/>'
    )
    # The arm reaches for the meter.
    figure.raw('<path d="M364 146l-18 6-20-12" stroke="#a9bbe0" stroke-width="4" fill="none" stroke-linecap="round"/>')
    # The head with a helmet.
    figure.raw('<circle cx="365" cy="126" r="8.6" fill="#1d2b4d" stroke="#a9bbe0" stroke-width="1.4"/>')
    # The beam of the headlamp falls on the dial.
    figure.raw('<path class="breathe" d="M357 124L323 106V146z" fill="#fff7d6" opacity=".34"/>')
    # The lamp is a small bright point.
    figure.raw('<circle cx="357" cy="124" r="2.8" fill="#fff7d6"/>')


# The scene of this repository.
def hero() -> Figure:
    """Draw a gravity meter on a hill at night, with the Moon pulling at the rock."""
    # The title is the only text of the scene.
    figure = Figure(
        # File name and prefix of the ids.
        "hero",
        # The subject of the whole repository.
        "The Moon moves the reading and the rock hides under the hill: only one of them is geology",
        # Kind of figure, for the key.
        "Scene",
        # How to read it.
        "Yellow lights follow the pull of the Moon. The red body is the heavy rock that the survey looks for.",
        # For people who do not see the picture.
        "Night over a hill of layered rock. A gravity meter on a tripod stands at the top beside a geophysicist with a headlamp. "
        # The second half of the description.
        "Curved lines rise from the ground to a large Moon. A heavy red body glows deep under the hill.",
        # Room for sky and rock.
        height=470,
    )
    # One gradient per entry of the table above, with a name that no other figure uses.
    gradients = "".join(
        # Two colours, from top to bottom.
        f'<linearGradient id="hero-{name}" x2="0" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
        # The table keeps the colours in one place.
        for name, (a, b) in SHADES.items()
    )
    # The scene has round corners like the boxes of the other figures.
    clip = '<clipPath id="hero-clip"><rect x="12" y="0" width="736" height="466" rx="16"/></clipPath>'
    # Everything below is drawn inside the clip.
    figure.raw(f'<defs>{gradients}{clip}</defs><g clip-path="url(#hero-clip)">')
    # A fixed seed gives the same sky on every computer.
    chance = random.Random(1959)
    # From back to front: sky first.
    _sky(figure, chance)
    # Then the ground.
    _rock(figure, chance)
    # Then the pull lines, over the rock and behind the people.
    for index, (x, y, bend_x, bend_y) in enumerate(PULLS):
        # Direction from the last bend to the centre of the Moon.
        angle = math.atan2(MOON[1] - bend_y, MOON[0] - bend_x)
        # Stop at the edge of the disc, 48 units from its centre.
        end_x, end_y = MOON[0] - 48 * math.cos(angle), MOON[1] - 48 * math.sin(angle)
        # One bend gives a calm curve.
        path = f"M{x} {y}Q{bend_x} {bend_y} {end_x:.0f} {end_y:.0f}"
        # A faint line that is always there.
        figure.raw(f'<path d="{path}" fill="none" stroke="#fde68a" stroke-opacity=".42" stroke-width="1.6"/>')
        # Two lights per line, half a journey apart.
        for half in (0.0, 4.5):
            # The lights rise from the rock to the Moon.
            figure.raw(dot(path, "#fff1b8", 9, index * 1.3 + half))
    # Last the people and the instrument.
    _crew(figure)
    # End of the clip.
    figure.raw("</g>")
    # Ready to be written.
    return figure


# The whole method in one figure, with the numbers of the highest station.
def chain(data: dict[str, Any]) -> Figure:
    """Draw the corrections as a flow from the dial to the anomaly."""
    # Sizes at the summit.
    size = {name: values["summit"] for name, values in data["sizes"].items()}
    # The title carries the answer of the example.
    figure = Figure(
        # File name.
        "chain",
        # The finding with its number.
        f"Six corrections turn a dial reading into a Bouguer anomaly of −{abs(size['bouguer_anomaly']):.1f} mGal",
        # Kind of figure.
        "Data flow",
        # How to read it.
        "From top to bottom. Each step removes one effect that is not rock. Numbers are for the summit, 2,455 m high.",
        # The whole content in words.
        "Dial reading, calibration table, then tripod, tide and drift give observed gravity. Normal gravity and free air "
        # Second half of the description.
        "give the free-air anomaly. The rock slab gives the Bouguer anomaly.",
        # Room for six rows.
        height=640,
    )
    # The reading comes from a person and an instrument.
    figure.box("dial", 40, 0, 300, 66, "source", "Dial of the meter", "three readings, counter units", icon="file")
    # The table belongs to one instrument.
    figure.box("table", 40, 114, 300, 66, "core", "Calibration table", "counter units become mGal", icon="chart")
    # Three small effects of instrument and sky.
    figure.box(
        "small",
        40,
        228,
        300,
        84,
        "core",
        "Tripod, tide and drift",
        "effects of the instrument, the Moon and the day",
        icon="clock",
    )
    # The first value that has a meaning outside this survey.
    figure.box(
        "observed",
        40,
        360,
        300,
        66,
        "data",
        "Observed gravity",
        f"{size['observed_gravity']:,.3f} mGal",
        icon="database",
    )
    # Latitude and height.
    figure.box(
        "smooth",
        420,
        360,
        300,
        66,
        "core",
        "Smooth Earth and free air",
        "latitude and height are removed",
        icon="globe",
    )
    # The first anomaly.
    figure.box(
        "fa", 420, 474, 300, 66, "gold", "Free-air anomaly", f"+{size['free_air_anomaly']:.3f} mGal", icon="graph"
    )
    # The second anomaly closes the chain on the left.
    figure.box(
        "ba",
        40,
        566,
        300,
        66,
        "gold",
        "Bouguer anomaly",
        f"−{abs(size['bouguer_anomaly']):.3f} mGal",
        icon="layers",
        focus=True,
    )
    # Counter units go into the table.
    figure.arrow("dial", "table", "1,761.40 units")
    # Relative values come out.
    figure.arrow("table", "small", "1,778.172 mGal")
    # The three small effects with their signs.
    small = f"+{size['tripod_correction']:.3f}  +{size['tide']:.3f}  −{size['drift']:.3f} mGal"
    # Tied to the base value.
    figure.arrow("small", "observed", small)
    # The largest numbers of the chain.
    figure.arrow("observed", "smooth", "", out="right", into="left")
    # Free air is added, normal gravity is taken away.
    figure.arrow("smooth", "fa", f"+{size['free_air_correction']:.1f} −{size['normal_gravity']:,.1f}", side="left")
    # The slab is the last step.
    figure.arrow("fa", "ba", f"−{size['bouguer_correction']:.1f} mGal", out="left", into="top")
    # Ready to be written.
    return figure


# Sizes that differ by five powers of ten need a scale in powers of ten.
def scale(data: dict[str, Any]) -> Figure:
    """Draw the size of each correction on a logarithmic scale."""
    # Sizes over the whole survey.
    size = data["sizes"]
    # Difference between stations is what matters for normal gravity.
    latitude = size["normal_gravity"]["high"] - size["normal_gravity"]["low"]
    # Name, value and kind, largest first.
    rows = [
        # Height is by far the largest effect.
        ("Free air", size["free_air_correction"]["high"], "core"),
        # Rock takes back a third.
        ("Rock slab", size["bouguer_correction"]["high"], "source"),
        # Half a degree of latitude.
        ("Latitude, between stations", latitude, "app"),
        # The closing error of the loop.
        ("Drift", size["drift"]["high"], "risk"),
        # Moon and Sun.
        ("Tide", size["tide"]["high"], "gold"),
        # Millimetres of tripod.
        ("Tripod", size["tripod_correction"]["high"], "data"),
    ]
    # The title carries both ends of the scale.
    figure = Figure(
        # File name.
        "scale",
        # The finding.
        f"The corrections go from {rows[-1][1]:.3f} to {rows[0][1]:.0f} mGal, so no single check can guard them all",
        # Kind of figure.
        "Chart of measured results",
        # The scale must be explained, because equal steps are not equal amounts.
        "Each vertical line is ten times the one before. Largest value of each correction in the example survey.",
        # The numbers in words.
        "Largest corrections in mGal: " + ", ".join(f"{name} {value:.3f}" for name, value, _ in rows) + ".",
        # Six bars and an axis.
        height=290,
    )
    # The plot starts after the names and leaves room for the numbers.
    left, width = 210.0, 440.0

    # Powers of ten become equal steps.
    def place(value: float) -> float:
        """Return the horizontal position of a size between 0.001 and 1,000 mGal."""
        # Six powers of ten over the whole width.
        return left + width * (math.log10(value) + 3) / 6

    # One line per power of ten.
    for power in range(-3, 4):
        # Position of the line.
        x = place(10.0**power)
        # Quiet lines behind the bars.
        figure.raw(f'<path d="M{x:g} 0V232" stroke="{LINE}"/>', behind=True)
        # The value under the line.
        figure.text(x, 252, f"{10.0**power:,g}", 13, INK_SOFT, anchor="middle")
    # What the axis measures.
    figure.text(left + width / 2, 278, "mGal, each step is ten times larger", 13, INK_SOFT, anchor="middle")
    # One bar per correction.
    for index, (name, value, kind) in enumerate(rows):
        # Rows are 38 units apart.
        y = 8 + 38 * index
        # The name on the left.
        figure.text(20, y + 17, name, 13.5, INK_SOFT)
        # The bar goes from the left edge to the value.
        shape = f'x="{left:g}" y="{y}" width="{place(value) - left:.1f}" height="24" rx="5"'
        # Its light changes slowly, its length never.
        figure.raw(f'<rect class="breathe" {shape} fill="{KINDS[kind]}" fill-opacity=".85"/>')
        # The number at the end of the bar.
        figure.text(place(value) + 8, y + 17, f"{value:.3f}", 13.5, bold=True)
    # Ready to be written.
    return figure


# A ring marks something that was measured; a line only joins measurements.
def ring(figure: Figure, x: float, y: float, kind: str) -> None:
    """Draw one measured point."""
    # The dark middle keeps the line behind it visible.
    figure.raw(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{BACKGROUND}" stroke="{KINDS[kind]}" stroke-width="2.4"/>'
    )


# The trap of the subject, as two curves.
def clock(data: dict[str, Any]) -> Figure:
    """Draw the tide of the survey day with the right and with the wrong clock."""
    # Two errors from the study.
    wrong, none = cost(data, "Clock with"), cost(data, "Tide ignored")
    # The title compares them.
    figure = Figure(
        # File name.
        "clock",
        # The finding.
        f"A wrong clock costs {wrong:.3f} mGal, more than no tide correction at all ({none:.3f} mGal)",
        # Kind of figure.
        "Chart of measured results",
        # The rings are the nine readings.
        "Gold is the tide of the survey day. Dashed red is what UTC+3 in place of UTC−3 gives. Rings are the readings.",
        # The curves in words.
        "The tide correction at the base goes from about minus 0.05 to plus 0.11 mGal on 12 September 2017. With the "
        # Second half of the description.
        "wrong sign of the offset the same wave arrives six hours late.",
        # Plot, axis and legend.
        height=350,
    )
    # Plot area and ranges.
    x, y, w, h, low, high = 70.0, 40.0, 660.0, 230.0, -0.06, 0.13
    # Marks across, every four hours.
    across = [(hour / 24, f"{hour:02d}:00") for hour in range(0, 25, 4)]
    # Marks upwards, every 0.03 mGal.
    upwards = [((value - low) / (high - low), f"{value:+.2f}") for value in (-0.06, -0.03, 0.0, 0.03, 0.06, 0.09, 0.12)]
    # Grid and names of the axes.
    figure.axes(x, y, w, h, across, upwards, "local time on 12 September 2017", "tide correction, mGal")
    # The right curve and the late one.
    for column, kind, dashed in ((1, "gold", False), (2, "risk", True)):
        # Points of this curve.
        points = [(row[0], row[column]) for row in data["tide_day"]]
        # Drawn on the common scale.
        figure.line(x, y, w, h, points, kind, (0, 24), (low, high), dashed)
    # The readings sit close to the gold curve, because the stations are near the base.
    for row in data["profile"]:
        # The first reading was at half past nine.
        hour = 9.5 + row["minutes"] / 60
        # Position on the common scale.
        ring(figure, x + w * hour / 24, y + h - (row["tide"] - low) / (high - low) * h, "gold")
    # Names beside the curves need no legend box.
    figure.text(100, 100, "wrong clock, UTC+3", 13.5, KINDS["risk"], bold=True)
    # The right one, where the curve is alone.
    figure.text(330, 62, "right clock, UTC−3", 13.5, KINDS["gold"], bold=True)
    # Ready to be written.
    return figure


# Two runs side by side, equal where people look and different where they do not.
def trap(data: dict[str, Any]) -> Figure:
    """Draw the same survey with the right and with the wrong clock."""
    # The error that the loop does not show.
    wrong = cost(data, "Clock with")
    # The title is the lesson.
    figure = Figure(
        # File name.
        "trap",
        # The finding.
        f"The loop closes at {data['wrong_clock_closure']:.3f} mGal even when the clock is wrong",
        # Kind of figure.
        "Before and after",
        # Where to look.
        "Same readings, two clocks. Compare the third row, which people check, with the last row, which nobody sees.",
        # The columns in words.
        "With UTC minus 3 the base closes at zero and the map is right. With UTC plus 3 the base also closes at zero, but "
        # Second half of the description.
        f"the anomalies are wrong by up to {wrong:.3f} mGal.",
        # Four rows.
        height=430,
    )
    # Left edge, name, offset, kind and end of the story of each column.
    columns = [
        # The right survey.
        (30, "Right", "UTC−3", "control", "Map is right", "no error from the clock"),
        # The survey with the lost sign.
        (400, "Wrong", "UTC+3", "risk", "Map is wrong", f"largest error {wrong:.3f} mGal"),
    ]
    # The two stories have the same shape.
    for x, name, offset, kind, end, detail in columns:
        # The clock is the only difference.
        figure.box(f"{name}1", x, 0, 330, 64, kind, f"Clock: {offset}", "typed by hand", icon="clock")
        # The tide follows the clock.
        figure.box(f"{name}2", x, 112, 330, 64, "core", "Tide for that hour", "Longman formulas", icon="globe")
        # The line absorbs whatever both base readings show.
        figure.box(
            f"{name}3", x, 224, 330, 74, "data", "Drift line through the base", "base closes at 0.000 mGal", icon="tick"
        )
        # The result.
        figure.box(f"{name}4", x, 346, 330, 74, kind, end, detail, icon="warning" if name == "Wrong" else "shield")
        # Hours go into the formulas.
        figure.arrow(f"{name}1", f"{name}2", "universal time")
        # The tide goes into the readings.
        figure.arrow(f"{name}2", f"{name}3", "added to each reading")
        # The check passes in both.
        figure.arrow(f"{name}3", f"{name}4", "check passed")
    # Ready to be written.
    return figure


# The survey as a geophysicist looks at it.
def profile(data: dict[str, Any]) -> Figure:
    """Draw both anomalies against the height of the station."""
    # The way up: base to summit, without repeated places.
    rows = data["profile"][:5]
    # First and last station, for the text.
    first, last = rows[0], rows[-1]
    # The title says what the two curves show together.
    figure = Figure(
        # File name.
        "profile",
        # The finding.
        "Free air climbs with the hill and Bouguer falls, as over a mountain with a deep and light root",
        # Kind of figure.
        "Chart of measured results",
        # What the two lines are.
        "Each ring is a station on the way up. Mint is the free-air anomaly, gold is the simple Bouguer anomaly.",
        # The numbers of the first curve in words.
        f"Free-air anomaly from {first['free_air_anomaly']:.0f} to {last['free_air_anomaly']:.0f} mGal, "
        # The numbers of the second curve.
        f"Bouguer anomaly from {first['bouguer_anomaly']:.0f} to {last['bouguer_anomaly']:.0f} mGal, between 25 and 2,455 m.",
        # Plot and axis.
        height=360,
    )
    # Plot area.
    x, y, w, h = 70.0, 40.0, 660.0, 250.0
    # Marks across, every 500 metres.
    across = [(height / 2500, f"{height:,}") for height in range(0, 2501, 500)]
    # Marks upwards, every 50 mGal.
    upwards = [((value + 150) / 300, f"{value:+d}" if value else "0") for value in range(-150, 151, 50)]
    # Grid and names of the axes.
    figure.axes(x, y, w, h, across, upwards, "height of the station, m", "anomaly, mGal")
    # One line per anomaly.
    for column, kind in (("free_air_anomaly", "core"), ("bouguer_anomaly", "gold")):
        # Height across, anomaly upwards.
        points = [(row["altitude_m"], row[column]) for row in rows]
        # Drawn on the common scale.
        figure.line(x, y, w, h, points, kind, (0, 2500), (-150, 150))
        # The measured stations.
        for height, value in points:
            # Position on the common scale.
            ring(figure, x + w * height / 2500, y + h - (value + 150) / 300 * h, kind)
    # Names beside the curves need no legend box.
    figure.text(430, 100, "free air", 14, KINDS["core"], bold=True)
    # Over the gold curve there is room.
    figure.text(430, 250, "Bouguer", 14, KINDS["gold"], bold=True)
    # Ready to be written.
    return figure


# Where the next hour of work should go.
def budget(data: dict[str, Any]) -> Figure:
    """Draw the shares of the uncertainty at the summit, without the density."""
    # Shares in mGal, one sigma.
    share = data["budget"]
    # Density is a choice and not a measurement, so the title tells it and no bar draws it.
    names = [
        # Measured at places visited twice.
        ("reading", "Readings, three moments", "risk"),
        # Half a metre of height.
        ("altitude_bouguer", "Height, 0.5 m", "core"),
        # One part in ten thousand.
        ("calibration", "Calibration, 1 in 10,000", "app"),
        # The known value of the base.
        ("base", "Gravity at the base", "data"),
        # Eleven metres to the north.
        ("latitude", "Latitude, 11 m", "external"),
        # What the model does not know about oceans.
        ("tide", "Tide model", "gold"),
        # Two millimetres of tripod.
        ("instrument_height", "Tripod, 2 mm", "source"),
    ]
    # Everything that was measured, as the root of the sum of squares.
    measured = math.sqrt(sum(share[name] ** 2 for name, _, _ in names))
    # The title gives both facts.
    figure = Figure(
        # File name.
        "budget",
        # The finding.
        f"Density adds {share['density']:.1f} mGal of doubt at the summit; all measurements together add {measured:.2f}",
        # Kind of figure.
        "Chart of the error budget",
        # What a bar is.
        "One bar per measured input: its share of one sigma of the Bouguer anomaly, in mGal. Density, ±0.1 g/cm³, is off this scale.",
        # The numbers in words.
        "Shares in mGal: " + ", ".join(f"{label} {share[name]:.3f}" for name, label, _ in names) + ".",
        # Seven bars.
        height=246,
    )
    # Label, value, shown text and colour of each bar.
    rows = [(label, float(share[name]), f"{share[name]:.3f}", kind) for name, label, kind in names]
    # The engine starts all bars at zero.
    figure.bars(20, 4, 720, rows, label_width=210)
    # Ready to be written.
    return figure


# The numerical decision of this version.
def table_end(data: dict[str, Any]) -> Figure:
    """Draw what version 2.0.0 did above the calibration table, and what happens now."""
    # The meter with the largest error comes first.
    worst = data["beyond_table"][0]
    # The title carries the size of the error.
    figure = Figure(
        # File name.
        "table_end",
        # The finding.
        f"Past the end of its table, version 2.0.0 used an invented factor: about {worst['error']:.1f} mGal off, without a word",
        # Kind of figure.
        "Failure and recovery",
        # Which path is which.
        "Follow a reading of 7050 on both sides. The table of every meter ends at 7000.",
        # The first path in words.
        f"Before: reading 7050 of meter {worst['meter']} took the placeholder factor 1.0 and gave {worst['old']:,.2f} mGal. "
        # The second path in words.
        f"The last measured factor would give {worst['likely']:,.2f}. Now the reading is refused.",
        # Four rows.
        height=430,
    )
    # The input is the same for both.
    figure.box(
        "reading", 230, 0, 300, 64, "source", "Reading 7050", f"meter {worst['meter']}, table ends at 7000", icon="file"
    )
    # The old path on the left.
    figure.box(
        "old", 30, 122, 320, 74, "risk", "Version 2.0.0", "last row has factor 1.0, only a placeholder", icon="warning"
    )
    # The new path on the right.
    figure.box("new", 410, 122, 320, 74, "control", "Version 2.1.0", "no measured factor, no number", icon="shield")
    # What the old one printed.
    figure.box(
        "value", 30, 244, 320, 64, "data", f"{worst['old']:,.2f} mGal", "looks like any other result", icon="chart"
    )
    # What the new one says.
    figure.box(
        "refused", 410, 244, 320, 64, "gold", "Refused, with its line", "outside the calibration range", icon="tick"
    )
    # The consequence of the old path.
    figure.box(
        "map",
        30,
        356,
        320,
        64,
        "risk",
        "A step in the map",
        f"{worst['likely']:,.2f} with the last factor",
        icon="graph",
    )
    # The way out of the new path.
    figure.box("reset", 410, 356, 320, 64, "app", "Ask for the maker's sheet", "it may have more rows", icon="retry")
    # Both paths start at the same reading.
    figure.arrow("reading", "old", out="left", into="top")
    # The other side.
    figure.arrow("reading", "new", out="right", into="top")
    # The old path goes on in silence.
    figure.arrow("old", "value", "no warning", kind="risk")
    # And reaches the map.
    figure.arrow("value", "map", kind="risk")
    # The new path stops.
    figure.arrow("new", "refused", "SurveyError")
    # And tells what to do.
    figure.arrow("refused", "reset")
    # Ready to be written.
    return figure


# Three answers are possible for any input.
def checks() -> Figure:
    """Draw how an input becomes a refusal, a warning or a result."""
    # The title is the rule.
    figure = Figure(
        # File name.
        "checks",
        # The finding.
        "An impossible input stops the work, and an unlikely one gets a warning beside the result",
        # Kind of figure.
        "Decision",
        # How to walk through it.
        "Start at the top. The red box ends without a number, the gold box ends with one.",
        # The questions in words.
        "Three questions: is every cell possible, does the loop close, is anything unlikely. The first two lead to a "
        # Second half of the description.
        "refusal with line numbers, the third to a warning.",
        # Four rows.
        height=440,
    )
    # The file as it came from the field.
    figure.box("file", 30, 0, 330, 60, "source", "Survey file", "one line per reading", icon="file")
    # Cells: empty, text, limits, dates, three readings.
    figure.box(
        "cells",
        30,
        116,
        330,
        74,
        "control",
        "Is every cell possible?",
        "numbers, units, dates, readings that agree",
        icon="shield",
    )
    # The loop: order and return to base.
    figure.box(
        "loop", 30, 246, 330, 74, "control", "Does the loop close?", "time order, same base at both ends", icon="retry"
    )
    # Things that are strange but possible.
    figure.box(
        "odd", 30, 374, 330, 62, "control", "Is something unlikely?", "clock, base, doubtful table row", icon="clock"
    )
    # The end without a number.
    figure.box(
        "refuse",
        480,
        116,
        250,
        204,
        "risk",
        "SurveyError",
        "names each line and the reason, up to ten at once; no result is written",
        icon="warning",
    )
    # The end with a number; the words tell both cases.
    figure.box("result", 480, 374, 250, 62, "gold", "Result", "clean, or with SurveyWarning", icon="tick")
    # The table is read as it is.
    figure.arrow("file", "cells", "nothing is guessed")
    # Good cells go on.
    figure.arrow("cells", "loop", "yes")
    # A good loop goes on.
    figure.arrow("loop", "odd", "yes")
    # Bad cells stop.
    figure.arrow("cells", "refuse", "no", out="right", into="left", in_at=37 / 204, kind="risk")
    # A bad loop stops too.
    figure.arrow("loop", "refuse", "no", out="right", into="left", in_at=167 / 204, kind="risk")
    # Both answers of the last question lead to a result.
    figure.arrow("odd", "result", "yes or no", out="right", into="left")
    # Ready to be written.
    return figure


# What the crew does during the day.
def loop(data: dict[str, Any]) -> Figure:
    """Draw the day of a survey as a sequence of visits."""
    # Facts of the example day.
    day = data["loop"]
    # The title explains why the crew drives back.
    figure = Figure(
        # File name.
        "loop",
        # The finding.
        f"The second visit to the base is what reveals {day['closing_error']:.3f} mGal of drift",
        # Kind of figure.
        "Sequence",
        # How to read it.
        "Time runs downwards. Solid arrows are visits, dashed arrows are readings that come back.",
        # The day in words.
        f"The crew reads the base, visits the stations, returns to the base after {day['hours']:.1f} hours, and gives all "
        # Second half of the description.
        "readings to GRARED, which shares the closing error along the day.",
        # Eight rows.
        height=460,
    )
    # Four columns, from the people to the program.
    actors = [
        ("crew", "Crew and meter", "person"),
        ("base", "Base", "data"),
        ("hill", "Stations", "source"),
        ("code", "GRARED", "core"),
    ]
    # One row per event, in time order.
    events = [
        # The day starts at the known mark.
        ("crew", "base", "09:30, first visit", ""),
        # Three readings of the dial.
        ("base", "crew", "dial 2381.74", "reply"),
        # Up and down the hill.
        ("crew", "hill", "seven readings on the hill", ""),
        # Some places are read twice.
        ("hill", "crew", "three places read twice", "reply"),
        # The visit that people like to skip.
        ("crew", "base", "19:23, second visit", ""),
        # The dial shows another number at the same mark.
        ("base", "crew", "dial 2381.77", "reply"),
        # One file per loop.
        ("crew", "code", "survey.csv", ""),
        # The line between both visits.
        ("code", "code", "share drift by time", "core"),
    ]
    # Columns and rows become the drawing.
    sequence(figure, actors, events)
    # Ready to be written.
    return figure


# Who uses the package and what it depends on.
def context() -> Figure:
    """Draw the people and things around the package."""
    # The title says what is not needed.
    figure = Figure(
        # File name.
        "context",
        # The finding.
        "One file goes in, one table comes out, and nothing leaves the computer",
        # Kind of figure.
        "Context (C4, level 1)",
        # Colours by kind.
        "Pink is a person, orange comes from the field, mint is this package, blue holds data, grey is outside.",
        # The neighbours in words.
        "A geophysicist gives a survey file and parameters to GRARED and receives a table. The calibration tables of 14 "
        # Second half of the description.
        "meters are inside the package. Maps are drawn in another program.",
        # Three rows.
        height=400,
    )
    # The boundary of the computer.
    figure.frame(20, 110, 720, 170, "Your computer, no network", "external")
    # The person who asks.
    figure.box("person", 260, 0, 240, 64, "person", "Geophysicist", "knows the base and the clock", icon="person")
    # The package.
    figure.box(
        "grared", 260, 160, 240, 84, "core", "GRARED", "command line and Python function", icon="code", focus=True
    )
    # The input.
    figure.box("csv", 40, 166, 150, 72, "source", "Survey file", "CSV", icon="file")
    # The knowledge about the instruments.
    figure.box("tables", 570, 166, 150, 72, "data", "14 tables", "one per meter", icon="database")
    # What happens afterwards.
    figure.box("map", 260, 330, 240, 64, "external", "Map or model", "another program", icon="globe")
    # The parameters are typed.
    figure.arrow("person", "grared", "meter, gravity, UTC offset", label_shift=-28)
    # The file is read.
    figure.arrow("csv", "grared", out="right", into="left")
    # The table is part of the package.
    figure.arrow("tables", "grared", out="left", into="right")
    # The result is a plain table.
    figure.arrow("grared", "map", "table", label_shift=20)
    # Ready to be written.
    return figure


# The modules, for the reader of the code.
def modules() -> Figure:
    """Draw the files of the package and who calls whom."""
    # The title is the design rule.
    figure = Figure(
        # File name.
        "modules",
        # The finding.
        "The formulas never read a file, so each one can be tested with three numbers",
        # Kind of figure.
        "Components (C4, level 3)",
        # What an arrow means here.
        "Arrows go from the caller to what it uses. Violet talks to people, lime checks, mint computes, blue holds data.",
        # The files in words.
        "The command line calls reduction and uncertainty. Reduction calls survey for the checks, then calibration, "
        # Second half of the description.
        "tide and corrections. Calibration reads the tables.",
        # Four rows.
        height=440,
    )
    # Everything that another program can import.
    figure.frame(12, 76, 736, 358, "Usable from Python", "external")
    # The entry for people.
    figure.box("cli", 200, 0, 220, 60, "app", "cli.py", "options, table, messages", icon="window")
    # The budget uses the reduction.
    figure.box("uncertainty", 500, 130, 230, 66, "core", "uncertainty.py", "how sure are we?", icon="chart")
    # The order of the steps.
    figure.box(
        "reduction", 200, 130, 220, 66, "core", "reduction.py", "the order of the steps", icon="graph", focus=True
    )
    # Input checks.
    figure.box("survey", 30, 252, 160, 74, "control", "survey.py", "every cell checked", icon="shield")
    # The instrument.
    figure.box("calibration", 210, 252, 170, 74, "core", "calibration.py", "counter to mGal", icon="key")
    # The Moon.
    figure.box("tide", 400, 252, 150, 74, "core", "tide.py", "Moon and Sun", icon="globe")
    # The Earth.
    figure.box("corrections", 566, 252, 172, 74, "core", "corrections.py", "height and latitude", icon="layers")
    # The only file that is read.
    figure.box("csv", 195, 370, 200, 54, "data", "calibration.csv", icon="database")
    # People start here.
    figure.arrow("cli", "reduction", "reduce", side="left")
    # Only with --explain.
    figure.arrow("cli", "uncertainty", "with --explain", out="right", into="top", dashed=True)
    # The budget starts from a finished reduction.
    figure.arrow("uncertainty", "reduction", out="left", into="right")
    # First the checks.
    figure.arrow("reduction", "survey", via=224, out_at=0.2)
    # Then the instrument.
    figure.arrow("reduction", "calibration", via=224, out_at=0.43)
    # Then the sky.
    figure.arrow("reduction", "tide", via=234, out_at=0.7)
    # Then the Earth.
    figure.arrow("reduction", "corrections", via=214, out_at=0.9)
    # The table is read once.
    figure.arrow("calibration", "csv")
    # Ready to be written.
    return figure


# All drawings by name, so that a test can compare them with the files.
def figures(data: dict[str, Any]) -> dict[str, str]:
    """Return every figure as SVG text."""
    # Scene first, then the results.
    drawn = [hero(), chain(data), scale(data), clock(data), trap(data), profile(data), budget(data), table_end(data)]
    # Figures about the design come after the results.
    drawn += [checks(), loop(data), context(), modules()]
    # The check for bad layouts runs inside svg().
    return {figure.name: figure.svg() for figure in drawn}


# Figures in reading order, with what to take from each one.
CAPTIONS = [
    # The method.
    ("chain", "The method in one figure. The last number is the only one that speaks about rock."),
    # The sizes.
    ("scale", "Height dominates. A small error in a large correction is worse than forgetting a small one."),
    # The field day.
    ("loop", "Without the second visit nobody could tell drift from geology."),
    # The trap as curves.
    ("clock", "The wrong clock moves the wave by six hours. Where the right tide rises, the wrong one still falls."),
    # The trap as a check that passes.
    (
        "trap",
        "The drift line passes through both base readings by construction, so closing proves nothing about the clock.",
    ),
    # The result.
    ("profile", "Both curves come from the same readings. Terrain is not corrected, and on a summit that matters."),
    # The uncertainty.
    (
        "budget",
        "The next hour of work should go to repeated readings and to height. The density needs a geological argument.",
    ),
    # The defect.
    ("table_end", "The numerical decision of this version. No number inside the tables changed."),
    # The rules for inputs.
    ("checks", "Refuse what cannot be right, warn about what is strange, and never guess."),
    # The outside view.
    ("context", "The package needs no server, account or key."),
    # The inside view.
    ("modules", "Checks, instrument, sky and Earth each have their own file."),
]
# Decisions: number, choice, reason and file.
DECISIONS = [
    # The founding decision.
    (
        "0001",
        "A package with tests, not a notebook.",
        "A result that cannot be repeated is not a result.",
        "0001-package-not-notebook",
    ),
    # The input format.
    (
        "0002",
        "Decimal degrees and full timestamps.",
        "The old format caused two errors.",
        "0002-decimal-degrees-and-timestamps",
    ),
    # The loop.
    (
        "0003",
        "Refuse a loop that does not close.",
        "Drift has no solution without the return to base.",
        "0003-refuse-bad-loops",
    ),
    # The reading of the input.
    (
        "0004",
        "Refuse the impossible, warn about the unlikely.",
        "A closed loop hides most slips.",
        "0004-refuse-or-warn",
    ),
    # The end of the table.
    (
        "0005",
        "Stop at the end of the calibration table.",
        "The factor of the last row was never measured.",
        "0005-end-of-the-calibration-table",
    ),
    # The constants.
    (
        "0006",
        "Keep the classic constants and say what they cost.",
        "Old maps stay comparable.",
        "0006-keep-the-classic-constants",
    ),
    # The uncertainty.
    (
        "0007",
        "Give every anomaly an uncertainty.",
        "A number without one invites a contour that is not there.",
        "0007-uncertainty-by-propagation",
    ),
]
# What the reader must know before using the numbers.
LIMITS = [
    # The largest missing correction.
    "No terrain correction. Valleys and neighbouring peaks both make the simple Bouguer anomaly too low, most of all on a summit like the one in the example.",
    # The height.
    "The height datum is the reader's responsibility. Satellite receivers give height above the ellipsoid, maps give height above sea level, and every metre between them is worth 0.197 mGal.",
    # The loop.
    "One loop per file and one straight drift line. Networks with several bases need a least-squares adjustment.",
    # The tide.
    "The tide has a fixed response of the solid Earth and no ocean loading, which matters near the coast.",
    # The table.
    "Row 2400 of meter 965 looks 0.10 mGal too low, and meter 915 has a table of ones. Both keep their numbers and give a warning, because the sheets of the maker were not available.",
    # The budget.
    "The default uncertainties are assumptions. Replace them with your own.",
]
# Source files in reading order; checks and command line are read on GitHub, because they hold no physics.
CODE = ["reduction", "corrections", "tide", "calibration", "uncertainty"]


# The text of the page, with numbers from the results.
def site(data: dict[str, Any]) -> str:
    """Return the whole page as HTML."""
    # Short names for the numbers that the text needs.
    wrong, none, tide = cost(data, "Clock with"), cost(data, "Tide ignored"), data["tide"]
    # Headline numbers: value, meaning and source.
    numbers = [
        # The trap.
        (
            f"{wrong:.3f} mGal",
            "error of a lost minus sign in the UTC offset, while the loop closes at 0.000",
            "docs/results.json",
        ),
        # The proof of the tide.
        (
            f"{tide['typical']:.4f} mGal",
            f"typical difference to an independent ephemeris, {tide['points']} places and dates",
            "tests/test_tide.py",
        ),
        # The rule of the field.
        (
            f"{data['constants']['per_metre']:.3f} mGal",
            "effect of one metre of height on the Bouguer anomaly",
            "tests/test_reduction.py",
        ),
        # The promise of the rewrite.
        ("57 surveys", "give the same numbers as version 2.0.0", "tests/test_golden.py"),
    ]
    # One row per mistake, largest first, as in the file.
    mistakes = [[row["mistake"], f"{row['error']:.3f}"] for row in data["mistakes"]]
    # One row per meter; version 2.1.0 refuses all of them.
    ends = [
        [row["meter"], f"{row['old']:.2f}", f"{row['likely']:.2f}", f"{row['error']:.2f}"]
        for row in data["beyond_table"]
    ]
    # Caption, column names and rows of both tables.
    tables = [
        # What each mistake costs.
        (
            "One mistake at a time: largest error in the Bouguer anomaly of the example",
            ["Mistake", "Error, mGal"],
            mistakes,
        ),
        # What the old end of the table cost.
        (
            "Reading 7050, above the calibration table, in mGal",
            ["Meter", "Version 2.0.0", "With the last factor", "Difference"],
            ends,
        ),
    ]
    # Problem and answer for a reader with one minute.
    lead = (
        # What the package does.
        "Reduction of relative gravity surveys, from meter readings to Bouguer anomalies. A survey can close perfectly and "
        # The lesson with its number.
        f"still be wrong: a lost minus sign in the clock moves the example by {wrong:.3f} mGal, more than ignoring the Moon "
        # The comparison that surprises.
        f"({none:.3f} mGal). This page shows each correction, its size and its doubt."
    )
    # The template joins everything.
    page = Page(
        # Name at the top.
        title="GRARED",
        # Text under the name.
        lead=lead,
        # Link at the top.
        repo=REPO,
        # Opening scene.
        hero="hero",
        # Cards with the headline numbers.
        numbers=numbers,
        # Figures with captions.
        figures=CAPTIONS,
        # Paths from the root of the repository.
        code=[f"src/grared/{name}.py" for name in CODE],
        # Both result tables.
        results=tables,
        # Limits in plain sight.
        limits=LIMITS,
        # Links go to the records on GitHub.
        decisions=[
            (number, choice, why, f"{REPO}/blob/main/docs/adr/{file}.md") for number, choice, why, file in DECISIONS
        ],
        # Title over the simulator.
        simulator_title="Try to fool the loop",
    )
    # One HTML text.
    return render(page)


# Files and texts in one dictionary, so that a test can compare them with the disk.
def build(data: dict[str, Any]) -> dict[Path, str]:
    """Return the text of every figure and of the page in the current language."""
    # Drawing also checks the layout, in both languages.
    files = {words.figures_folder() / f"{name}.svg": drawing for name, drawing in figures(data).items()}
    # The page reads the figures from the disk.
    for path, drawing in files.items():
        # The folder of the second language may be new.
        path.parent.mkdir(parents=True, exist_ok=True)
        # A file that is right already is left alone, so that a test on fresh files writes nothing.
        if not path.is_file() or path.read_text(encoding="utf-8") != drawing:
            # The same line ends on every system.
            path.write_text(drawing, encoding="utf-8", newline="\n")
    # The page comes last.
    return files | {words.page_file(): site(data)}


# The command line version, used by the docs task.
def main() -> int:
    """Write figures and page in both languages, and list what has no translation."""
    # Numbers first.
    data = results()
    # English is the default, Portuguese the second language.
    for code in words.LANGUAGES:
        # Everything inside the block uses this language.
        with words.language(code):
            # Figures and page of this language.
            for path, text in build(data).items():
                # The folder of the second page may be new.
                path.parent.mkdir(parents=True, exist_ok=True)
                # The same line ends on every system.
                path.write_text(text, encoding="utf-8", newline="\n")
    # Texts without a translation are printed as a dictionary, ready to be filled.
    if words.missing:
        # The order is the order of the page.
        print(json.dumps(dict.fromkeys(words.missing, ""), indent=2, ensure_ascii=False))
        # A half-translated page is a fault.
        return 1
    # A word for the person who waits.
    print("Written: docs/index.html, docs/pt/index.html and their figures")
    # Both languages are complete.
    return 0


# Runs only as a script, never on import.
if __name__ == "__main__":
    # The exit code reaches the CI.
    sys.exit(main())
