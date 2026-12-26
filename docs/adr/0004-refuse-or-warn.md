**English** | [Português](../pt-BR/adr/0004-refuse-or-warn.md)

# 0004: Refuse the impossible, warn about the unlikely

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

The base closes at 0.000 mGal by construction, so a closed loop proves little. Version 2.0.0 accepted, without a word:

| Input | What happened |
|---|---|
| `12/09/2017` for 12 September | read as 9 December, with the tide of that day |
| 2194.86 typed as 2914.86 in one of three readings | the mean hid it, and the station was 242.617 mGal off |
| latitude -223.767, height `inf`, density 2670 | a number, or "not a number" in the result |
| UTC+3 in Brazil | anomalies up to 0.147 mGal off, and the base still closed |

When it did refuse, it did not say in which line.

## Decision

- An input that **cannot** be right raises `SurveyError`: empty or non-numeric cells, values outside physical limits, dates that are not written year first (ISO 8601-1), three readings that differ by more than 1 counter unit, a clock that goes back.
- An input that is only **unlikely** gives `SurveyWarning` beside the result: a UTC offset more than 3.5 h away from the longitude, a base with two positions, a doubtful calibration row.
- Messages about a cell name the line of the file. Up to ten faults are reported at once.
- `SurveyError` is a `ValueError`, so programs written for version 2.0.0 still catch it.

## Options refused

- Guess the date format: right for some files and silently wrong for others.
- Refuse the unlikely too: political time zones exist, and an alarm that rings too often is switched off.
- A schema library: a few rules on nine columns do not pay for a dependency.

## Consequences

- Some files that version 2.0.0 accepted are refused now. Their input was wrong or ambiguous.
- The limits are visible at the top of `src/grared/survey.py`.

## When to change

When a valid survey is refused. The limit is then wrong, and the survey becomes a test.

## Sources

- ISO 8601-1:2019. *Date and time. Representations for information interchange. Part 1: Basic rules*. [Link](https://www.iso.org/standard/70907.html)
