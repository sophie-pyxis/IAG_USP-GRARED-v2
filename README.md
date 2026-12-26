![A survey goes up a hill station by station and back to its base, between the Sun and the Moon](docs/img/hero.svg)

# GRARED

Reduction of relative gravity surveys, from meter readings to Bouguer anomalies.

> **Research project.** Started as an undergraduate research project (PIBIC and PUB) at the Laboratory of Potential Methods, IAG-USP, and rebuilt in 2026 as a tested package. I have 12+ years in data, including research, and have led and hired data teams.

## In one minute

A gravity survey is a loop: read the meter at a base, visit stations and return to the base. GRARED turns those readings into anomalies: calibration, instrument height, Earth tide, drift, latitude, free-air and simple Bouguer. This version keeps the results of the first one and **fixes three errors** listed below.

### From reading to anomaly

![Each correction removes one effect that is not rock](docs/img/chain.svg)

## Decisions

| ADR | Decision | Why |
|---|---|---|
| [0001](docs/adr/0001-package-not-notebook.md) | A package with tests, not a notebook | A result that cannot be repeated is not a result |
| [0002](docs/adr/0002-decimal-degrees-and-timestamps.md) | Decimal degrees and full timestamps | The old input format caused two errors |
| [0003](docs/adr/0003-refuse-bad-loops.md) | Refuse a loop that does not close | Drift has no solution without the return to base |

### The example survey

![Free-air follows the hill, and Bouguer goes the other way](docs/img/profile.svg)

### What changed from the first version

![Three errors were fixed, and a test now guards each one](docs/img/versions.svg)

## Results

The nine readings in `examples/survey.csv` give the same calibrated reading, tide, drift and observed gravity as the first version, within 0.002 mGal.

| Error fixed | Effect |
|---|---|
| Example output had a wrong normal gravity | Every anomaly was off by about 2,000 mGal |
| Seconds of negative coordinates used the minutes | Position off by up to about one arc minute |
| Hours past midnight UTC kept the same day | Wrong tide and drift |

## Run it

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
grared examples/survey.csv --meter 965 --base-gravity 978789.852 --utc-offset -3
pytest
```

## Limits

- Simple Bouguer only, with no terrain correction.
- Linear drift over one loop.
- Calibration tables cover the 14 meters of the original project.
- The formulas are the classic ones of the first version. The revised standards (Hinze et al., 2005) use ellipsoidal heights and a second-order free-air term.

## Study it

| Document | For |
|---|---|
| [Architecture](docs/architecture.md) | Views by reader, C4 levels and quality attributes |
| [Decisions](docs/adr) | Context, decision, options refused and consequences |
| [Mentoring guide](docs/mentoring.md) | Questions for engineers and architects |
| [Sources](docs/references.md) | Papers, theses, books and standards behind the choices |

## Licence and credits

[MIT](LICENSE). Written by Sophie Pyxis, with the collaboration and guidance of the Laboratory of Potential Methods of the Institute of Astronomy, Geophysics and Atmospheric Sciences, University of São Paulo (IAG-USP). The tide code is adapted from [LongmanTide](https://github.com/jrleeman/LongmanTide) by John Leeman, under the MIT licence in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt). Work goes straight to `main` in small commits, and CI checks each one.
