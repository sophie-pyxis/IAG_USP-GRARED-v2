**English** | [Português](pt-BR/architecture.md)

# Architecture: GRARED

GRARED is a small library with a command line. It has no server, no database and no network. The interesting parts are the order of the physics and what the package refuses to do.

## Who reads what

Organised as ISO/IEC/IEEE 42010 suggests: a reader, their concern and the view that answers it.

| Reader | Concern | View |
|---|---|---|
| Geophysicist | Which formulas, in which order, and how large is each? | [Chain](img/chain.svg), [sizes](img/scale.svg), `src/grared/corrections.py` |
| Field team | What must I bring back? | [The day](img/loop.svg), decision [0003](adr/0003-refuse-bad-loops.md) |
| Reviewer of a map | How sure is this number? | [Budget](img/budget.svg), decision [0007](adr/0007-uncertainty-by-propagation.md) |
| User of an older version | Do my results change? | Decisions [0005](adr/0005-end-of-the-calibration-table.md) and [0006](adr/0006-keep-the-classic-constants.md) |
| Engineer | Where does a change go? | Context and components, below |

## Context

![One file goes in, one table comes out](img/context.svg)

## Components

![The formulas never read a file](img/modules.svg)

Storage and physics are apart only where that pays: `calibration.py` reads one CSV, and `cli.py` reads and writes the files of the user. There are no ports, adapters or plug-ins, because there is one input format and one output format.

## What happens to an input

![Refuse, warn or compute](img/checks.svg)

## The physics, step by step

| Step | Why it exists | Sign | Size in the example, mGal |
|---|---|---|---|
| Calibration | The counter of a spring meter is not in mGal, and each instrument is different | | about 1 % of the reading |
| Tripod | The meter stands above the mark, where gravity is weaker | + | 0.0025 to 0.0037 |
| Tide | Moon and Sun pull the station and bend the Earth under it | + | -0.0453 to 0.1096 |
| Drift | The spring changes during the day, and transport shakes it | - | 0 to 0.1553 |
| Normal gravity | The Earth is wider at the equator, and it spins | - | 33.5050 between stations |
| Free air | A higher station is farther from the centre | + | 7.7149 to 757.6032 |
| Bouguer slab | Rock between sea level and the station pulls too | - | 2.7982 to 274.7793 |
| Terrain | Real hills are not flat slabs | | **not computed**, see the limits in the README |

The drift of the example is 0.1553 mGal in 9.9 hours. The manual of the maker gives less than half a mGal per month for an aged meter, about 0.0069 mGal in the same time. So ageing explains little of the closing error. Jumps during transport are a likely cause, and a straight line can only share them out.

## Quality attributes

Names from ISO/IEC 25010. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Functional correctness | No number changed by accident | `test_golden.py`: 57 surveys and 400 tide points against version 2.0.0, within 1e-9 mGal |
| Functional correctness | The tide is judged by another method | `test_tide.py`: 0.0009 mGal typical and 0.0038 mGal largest difference to astropy, 400 points |
| Functional correctness | A hidden anomaly is found again | `test_a_hidden_anomaly_is_found_again`: any place, height, drift and density, within 1e-6 mGal |
| Reliability | Wrong input stops with its line | `test_input_checks.py` |
| Maintainability | Each formula stands alone | `corrections.py` reads and writes nothing |
| Flexibility | macOS, Linux and Windows, Python 3.12 and 3.15 | CI matrix |
| Security | Nothing leaves the computer | `test_the_wheel_works_alone_and_offline` blocks the network |

Speed is not an attribute here. A loop has tens of readings, and the reduction takes milliseconds.

## At ten times the volume

Many loops can be reduced one after the other, because the tables are read once. The first thing to break is not the computer. It is the method: loops that share stations will disagree, and the answer is a network adjustment, not a faster loop.

## Where it sits in an enterprise method

| Document | TOGAF ADM phase |
|---|---|
| README, *The problem in one minute* | A, Architecture Vision |
| Views above | B, C and D, Business, Information Systems and Technology |
| Decision records | E, Opportunities and Solutions |
| CI and tests | G, Implementation Governance |
