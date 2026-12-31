**English** | [Português](README.pt-BR.md)

![A gravity meter on a hill at night: the Moon pulls at the reading, and a heavy body hides under the rock](docs/img/hero.svg)

# GRARED

Reduction of relative gravity surveys, from meter readings to Bouguer anomalies.

<!-- portfolio:top -->
[![Interactive page](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/interactive-page.svg)](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/)
[![Em português](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/em-portugues.svg)](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/pt/)
[![Tests](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/IAG_USP-GRARED-v2/ci.yml?branch=main&style=for-the-badge&label=tests&labelColor=0b0a09)](https://github.com/sophie-pyxis/IAG_USP-GRARED-v2/actions/workflows/ci.yml)
[![MIT licence](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/mit-licence.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Research project.** Started as an undergraduate research project (PIBIC and PUB) at the Laboratório de Métodos Potenciais, IAG-USP, and rebuilt in 2026 as a tested package. I have 12+ years in data, including research, and have led and hired data teams.

> **Why this repository was rebuilt.** It replaces my original research project. In 2026 I rebuilt the architecture, code, tests and documentation with the standards I learned in practice and now teach as a mentor. The result is a case to study, present and discuss.

**Interactive page: [English](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/) | [Português](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/pt/)**. It has every figure, a simulator and the core code explained line by line. It also opens from `docs/index.html`, with no internet.

## The problem in one minute

A gravity meter on a hill feels everything at once: the height, the latitude, the Moon, its own tired spring, and the rock below. Only the rock is geology. A survey is therefore a loop: read a base, visit the stations, return to the base. GRARED removes the other effects one by one and keeps each one as a column.

The trap is that **the loop always closes**. The drift line passes through both base readings, so the base agrees with itself even when the clock, the height or the density is wrong. In the example, a lost minus sign in the UTC offset costs 0.147 mGal, more than no tide correction at all (0.067 mGal), and the base still closes at 0.000.

![A wrong clock costs more than no tide correction](docs/img/clock.svg)

## Run it

```sh
make up                  # or: python3 tasks.py up
```

You need Python 3.12 or newer. The first run creates a private environment in `.venv` and needs the internet once. After that nothing leaves your computer. There is no account, key or container.

| Command | What it does |
|---|---|
| `python3 tasks.py up` | Reduces the example survey and explains each correction and its uncertainty. Add `--language pt-BR` for Portuguese |
| `python3 tasks.py test` | Runs all tests |
| `python3 tasks.py demo` | Measures the numbers below again and writes `docs/results.json` |
| `python3 tasks.py docs` | Draws the figures and builds the page in both languages |
| `python3 tasks.py lint` | Checks style, types, and that every line of code is explained |

Your own survey, from the command line or from Python:

```sh
pip install .
grared examples/survey.csv --meter 965 --base-gravity 978789.852 --utc-offset -3 --explain
```

```python
import pandas as pd
from grared import Survey, reduce_survey, uncertainty_budget

survey = Survey(meter="965", base_gravity_mgal=978789.852, utc_offset_hours=-3)
data = pd.read_csv("examples/survey.csv")
result = reduce_survey(data, survey)
budget = uncertainty_budget(data, survey)
```

The file needs the columns of [`examples/survey.csv`](examples/survey.csv): times written year first, decimal degrees (south and west negative), and metres.

## From reading to anomaly

![Six corrections turn a dial reading into a Bouguer anomaly](docs/img/chain.svg)

## Results

Largest error in the Bouguer anomaly of the example, for one mistake at a time:

| Mistake | Error, mGal |
|---|---|
| One digit moved in one of three readings | 242.617 |
| Density 2.77 in place of 2.67 g/cm3 | 10.291 |
| Height wrong by 1 m | 0.197 |
| Drift ignored | 0.155 |
| Clock with the wrong sign (UTC+3) | 0.147 |
| Tide ignored | 0.067 |
| 12 September read as 9 December | 0.013 |
| Tripod ignored | 0.001 |

| Question | Answer |
|---|---|
| Did the numbers change? | No. 57 surveys and 400 tide points agree with version 2.0.0 within 1e-9 mGal. Readings above the calibration table are now refused |
| Is the tide right? | It differs from an independent ephemeris by 0.0009 mGal typically and 0.0038 mGal at most, at 400 places and dates |
| How good are the readings? | 0.0829 mGal, measured at 3 places visited twice |
| How sure is the summit? | ±0.16 mGal from all measurements, and ±10.2914 mGal for ±0.1 g/cm³ of density |

![Density adds more doubt than all measurements together](docs/img/budget.svg)

## What changed

| Version | Change | Effect |
|---|---|---|
| 2.1.0 | Readings above 7000 are refused | The old factor was a placeholder, up to 3.40 mGal off at reading 7050 |
| 2.1.0 | Wrong cells, dates, units and clocks are refused or warned about | Many of them used to become numbers |
| 2.1.0 | Uncertainty of every anomaly | There was none |
| 2.0.0 | Wrong normal gravity in the example output | Every anomaly was off by about 2,000 mGal |
| 2.0.0 | Seconds of negative coordinates used the minutes | Position off by up to about one arc minute |
| 2.0.0 | Hours past midnight UTC kept the same day | Wrong tide and drift |

## Decisions

| ADR | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-package-not-notebook.md) | A package with tests, not a notebook | A result that cannot be repeated is not a result |
| [0002](docs/adr/0002-decimal-degrees-and-timestamps.md) | Decimal degrees and full timestamps | The old input format caused two errors |
| [0003](docs/adr/0003-refuse-bad-loops.md) | Refuse a loop that does not close | Drift has no solution without the return to base |
| [0004](docs/adr/0004-refuse-or-warn.md) | Refuse the impossible, warn about the unlikely | A closed loop hides most slips |
| [0005](docs/adr/0005-end-of-the-calibration-table.md) | Stop at the end of the calibration table | The factor of the last row was never measured |
| [0006](docs/adr/0006-keep-the-classic-constants.md) | Keep the classic constants and say what they cost | Old maps stay comparable |
| [0007](docs/adr/0007-uncertainty-by-propagation.md) | Give every anomaly an uncertainty | A number without one invites a contour that is not there |

## Limits

- Simple Bouguer only, with **no terrain correction**. Valleys and neighbouring peaks both make the result too low, most of all on a summit.
- The height datum is yours to check. Satellite receivers give height above the ellipsoid, maps give height above sea level, and every metre between them is worth 0.197 mGal.
- One loop per file and one straight drift line.
- The solid Earth responds to the tide with one fixed factor, and ocean loading is not included.
- Calibration tables cover the 14 meters of the original project. Row 2400 of meter 965 looks 0.10 mGal too low, and meter 915 has a table of ones. Both keep their numbers and give a warning ([0005](docs/adr/0005-end-of-the-calibration-table.md)).
- The default uncertainties are assumptions, written in `Sigma`. Replace them with your own.

## Read the code in this order

1. [`reduction.py`](src/grared/reduction.py): the whole method in one function.
2. [`corrections.py`](src/grared/corrections.py): height, latitude and drift.
3. [`tide.py`](src/grared/tide.py): Moon and Sun.
4. [`calibration.py`](src/grared/calibration.py): from counter to mGal.
5. [`survey.py`](src/grared/survey.py): what is refused, and how it is said.
6. [`uncertainty.py`](src/grared/uncertainty.py): how sure we are.
7. [`synthetic.py`](src/grared/synthetic.py) and [`tests/`](tests): how it is proved.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, the physics step by step, quality attributes with evidence |
| [Decisions](docs/adr) | Context, decision, options refused and consequences |
| [Mentoring guide](docs/mentoring.md) | Questions for engineers and architects, and the same ideas in other repositories |
| [Sources](docs/references.md) | Papers, a dissertation, standards and manuals behind the choices |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## More from this portfolio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-deforestation-monitoring/main/docs/img/hero.svg" width="100%" alt="A satellite scans the edge of a clearing in a forest at night"></a><br><b><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring">Deforestation by municipality</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-promotion-experiment"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-promotion-experiment/main/docs/img/hero.svg" width="100%" alt="Two market stalls at dusk; the busy one loses coins through a hole while a curtain hides the scales"></a><br><b><a href="https://github.com/sophie-pyxis/case-promotion-experiment">Which discount pays?</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/sopa-architecture-formation"><img src="https://raw.githubusercontent.com/sophie-pyxis/sopa-architecture-formation/main/assets/img/trilha.svg" width="100%" alt="A coloured ring with one arc for each of nine career steps, and a staircase from Intern to Director"></a><br><b><a href="https://github.com/sophie-pyxis/sopa-architecture-formation">Sopa Architecture Formation</a></b></td>
</tr></table>

[All projects](https://github.com/sophie-pyxis#featured-projects) · [Website](https://sophie-pyxis.github.io/) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Articles](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis, with the collaboration and guidance of the Laboratório de Métodos Potenciais, Instituto de Astronomia, Geofísica e Ciências Atmosféricas, Universidade de São Paulo (IAG-USP). The tide code is adapted from [LongmanTide](https://github.com/jrleeman/LongmanTide) by John Leeman, under the MIT licence in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
