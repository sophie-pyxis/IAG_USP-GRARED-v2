**English** | [Português](../pt-BR/adr/0003-refuse-bad-loops.md)

# 0003: Refuse a loop that does not close

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

The program divided by the time of the last reading, whatever the station was.

## Decision

Stop when the last station is not the first, when times are out of order, or when a reading is outside the calibration table.

## Options refused

- Warn and continue: the wrong map is printed anyway.

## Consequences

- One loop per file. Networks with several bases need a least-squares adjustment, which is out of scope.

## When to change

When a survey has several bases or several loops. A least-squares adjustment of the whole network then replaces the straight line.

## Sources

- Blakely, R. J. (1995). *Potential theory in gravity and magnetic applications*. Cambridge University Press. [Link](https://doi.org/10.1017/CBO9780511549816)
