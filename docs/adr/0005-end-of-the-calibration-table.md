**English** | [Português](../pt-BR/adr/0005-end-of-the-calibration-table.md)

# 0005: Stop at the end of the calibration table

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Each table has one row per 100 counter units, from 0 to 7000. The rule is: value of the row, plus the rest of the reading times the factor of the row. The row 7000 closes the scale. It has a value, but its factor is 1.0 in all 14 tables, while the measured factor just before it lies between 1.00448 and 1.06795 (meter 915 has only ones).

Version 2.0.0 accepted readings above 7000 and below 7100, and used that 1.0.

## Proof

The manual of the maker (LaCoste and Romberg, models G and D, page 1-8) prints part of a table. There, each cumulative value is the one before plus 100 times the interval factor before it. A factor belongs to the interval **after** its row, and no interval follows the last row. The test `test_the_rule_gives_the_worked_example_of_the_maker` repeats the example of that page.

## Old and new numbers

Reading 7050, in mGal:

| Meter | Version 2.0.0 | With the last measured factor | Difference | Version 2.1.0 |
|---|---|---|---|---|
| 257 | 7533.58 | 7536.98 | 3.40 | refused |
| 372 | 7526.48 | 7529.79 | 3.31 | refused |
| 454 | 7422.41 | 7425.14 | 2.73 | refused |
| 41 | 7353.66 | 7355.64 | 1.98 | refused |
| 602 | 7322.25 | 7324.19 | 1.94 | refused |
| 11 | 7288.92 | 7290.37 | 1.45 | refused |
| 622 | 7195.85 | 7196.86 | 1.01 | refused |
| 613 | 7180.09 | 7180.99 | 0.90 | refused |
| 913 | 7191.34 | 7192.22 | 0.88 | refused |
| 914 | 7174.76 | 7175.52 | 0.76 | refused |
| 674 | 7144.75 | 7145.37 | 0.62 | refused |
| 965 | 7126.59 | 7127.00 | 0.41 | refused |
| 996 | 7092.14 | 7092.36 | 0.22 | refused |
| 915 | 7050.00 | 7050.00 | 0.00 | refused |

## Decision

Accept readings up to 7000, the last tabulated value. Refuse anything above it.

## Two doubts that keep their numbers

- **Meter 965, row 2400.** In 978 of 980 steps the tables obey the rule of the maker within 0.02 mGal. The two exceptions meet at this row: its value is 2423.47, and both neighbours ask for about 2423.57. One wrong digit is likely, but the sheet of the maker was not available. The number stays, and readings from 2400 to 2499 give a warning. No reading of the example falls there.
- **Meter 915.** All its factors are 1. This may be a real setting or an empty table. The numbers stay, with a warning.

## Options refused

- Go on with the last measured factor: a better guess, and still a guess.
- Correct row 2400 from its neighbours: plausible, and not proved by an independent source.

## Consequences

- A reading above 7000 stops the reduction with its line.
- Readings from 0 to 7000 give the same numbers as before.

## When to change

When the original sheet of a meter is found. The table is then corrected, with the sheet as the source and both numbers side by side.

## Sources

- LaCoste and Romberg (2002). *Instruction manual, model G and D gravity meters*, chapter 1. [Link](https://ftp.soest.hawaii.edu/pibhmc/Calibration_Manuals/primaryinfo.pdf)
