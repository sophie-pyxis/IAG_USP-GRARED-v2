# Architecture: GRARED

## Who reads what

Organised as ISO/IEC/IEEE 42010 suggests: a reader, their concern and the view that answers it.

| Reader | Concern | View |
|---|---|---|
| Geophysicist | Which formulas, in which order? | From reading to anomaly |
| Field team | What must I bring back? | Why the loop must close |
| User of the first version | Do my old results change? | What changed from the first version |

### Why the loop must close

![Without the return to base, drift has no answer](img/loop.svg)

## Quality attributes

Names from ISO/IEC 25010. An attribute without evidence is a wish.

| Attribute | How the design gives it | Evidence |
|---|---|---|
| Functional correctness | Regression against the first version | `test_matches_the_first_version` |
| Accuracy | Known gravity at the equator and the pole | `test_normal_gravity_at_the_equator_and_the_pole` |
| Reliability | Bad surveys are refused with a reason | `test_bad_surveys_are_refused` |
| Portability | NumPy and pandas only | `pyproject.toml` |

## Where it sits in an enterprise method

| Document | TOGAF ADM phase |
|---|---|
| README, *In one minute* | A, Architecture Vision |
| Views above | B, C and D, Business, Information Systems and Technology |
| Decision records | E, Opportunities and Solutions |
| CI and tests | G, Implementation Governance |

