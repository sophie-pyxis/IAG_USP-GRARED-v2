**English** | [Português](../pt-BR/adr/0006-keep-the-classic-constants.md)

# 0006: Keep the classic constants and say what they cost

**Status:** accepted | **Architect:** Sophie Pyxis

## Context

Three constants are older than the standards of today.

| Constant | Here | Newer value | Effect on the example |
|---|---|---|---|
| Normal gravity at the equator, option `WGS84` | 978032.67714 mGal, the first WGS 84 | 978032.53359 mGal | the same 0.1436 mGal at every station |
| Slab, 2πG | 0.04192, with G = 6.672e-11 | 0.04194, with G = 6.67430e-11 | 0.1040 mGal at the summit, 2,455 m |
| Free air | 0.308596 mGal/m at every latitude and height | a formula with latitude and a second-order term | grows with height; not measured here |

They are classic values and not slips. A shift that is equal at all stations changes no difference between them.

## Decision

Keep the three constants. Write their cost here and in the results, and test the two values of G.

## Options refused

- Change them in silence: maps made with version 2.0.0 would no longer join new ones.
- Add options for the newer values now: nobody has asked, and two ways to be right make a mixed map easy.

## Consequences

- Results of this package can be compared with each other and with the first version.
- To join them with a database that follows Hinze et al. (2005), reduce the readings again with the rules of that database. A constant shift is not enough.

## When to change

When results must join a national or continental database. The new standard then comes as a whole, under a new major version.

## Sources

- Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4), J25-J32. [Link](https://doi.org/10.1190/1.1988183)
- National Imagery and Mapping Agency (1999). *Gravity station data format and anomaly computations*, distributed with USGS Open-File Report 2006-1204. [Link](https://pubs.usgs.gov/of/2006/1204/Gravity/computations.pdf)
- NIST. *CODATA value: Newtonian constant of gravitation*. [Link](https://physics.nist.gov/cgi-bin/cuu/Value?bg)
