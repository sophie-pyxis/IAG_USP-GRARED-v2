**English** | [Português](../pt-BR/adr/0007-uncertainty-by-propagation.md)

# 0007: Give every anomaly an uncertainty, by propagation

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Four decimals in a table look exact. A reader cannot tell a real anomaly of 0.3 mGal from noise.

## Decision

`uncertainty_budget` sends one sigma of each input through the slope of the reduction, and adds independent sources as squares (GUM, JCGM 100:2008).

A single reading counts at three moments. At a share *f* of the loop, gravity is `base + c - (1 - f) c_first - f c_last`, so its error grows by `sqrt(1 + (1 - f)² + f²)`: 1.22 in the middle of the loop and 1.41 near its ends.

The scatter of the readings is **measured** when places are visited twice. In the example, three places give 0.0829 mGal. That is eight times the last digit of the dial, so transport is a more likely reason than reading. The other defaults are assumptions and are written beside their names in `Sigma`.

## Proof

`tests/test_uncertainty.py` moves each input, runs the whole reduction again, and finds the same slopes. Another test adds known noise to 200 invented surveys and gets it back.

## Options refused

- Monte Carlo inside the package: slower, and it does not say which input to improve. The formula is linear almost everywhere.
- Print no uncertainty: honest only if the reader already knows.

## Consequences

- At the summit the density is worth 10.2914 mGal for ±0.1 g/cm³, and all measured inputs together 0.16 mGal.
- Density is a choice about geology. It has its own column, so that a reader can leave it out.
- A wrong clock is not in the budget, because it is a mistake and not a scatter. Decision 0004 deals with it.

## When to change

When surveys are adjusted as a network. The covariance matrix of the adjustment then replaces this budget.

## Sources

- JCGM (2008). *Evaluation of measurement data. Guide to the expression of uncertainty in measurement*, JCGM 100:2008. [Link](https://www.bipm.org/en/doi/10.59161/jcgm100-2008e)
