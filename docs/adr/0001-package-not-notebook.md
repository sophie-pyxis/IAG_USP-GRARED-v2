**English** | [Português](../pt-BR/adr/0001-package-not-notebook.md)

# 0001: A package with tests, not a notebook

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

The method lived in a notebook with paths and parameters in the cells, next to an older desktop program.

## Decision

Publish one function, `reduce_survey`, and a command line. Parameters are explicit and every step is a column in the output.

## Options refused

- Keep the notebook: easy to start and hard to test.

## Consequences

- Results can be compared between versions.
- The desktop interface is gone.

## When to change

When most readers want to explore and not to reduce. A notebook may then call the package, but the formulas stay here.

## Sources

- Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4). [Link](https://doi.org/10.1190/1.1988183)
