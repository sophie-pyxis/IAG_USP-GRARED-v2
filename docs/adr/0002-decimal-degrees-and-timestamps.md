**English** | [Português](../pt-BR/adr/0002-decimal-degrees-and-timestamps.md)

# 0002: Decimal degrees and full timestamps

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Degrees, minutes and seconds were summed by hand, and negative coordinates used minutes in place of seconds. Hours had no date, so a survey past midnight UTC went back in time.

## Decision

Read decimal degrees and a local timestamp with a declared UTC offset.

## Options refused

- Fix the old formula: keeps a format that invites the error.

## Consequences

- Old files must be converted once.

## When to change

When field files start to arrive with one time zone per reading, for example from a survey that crosses a border.
