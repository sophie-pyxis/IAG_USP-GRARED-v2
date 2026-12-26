**English** | [Português](pt-BR/references.md)

# Sources: GRARED

Each source is here because it supports a choice in this repository. All were checked on 26 December 2026. For papers and the book, title, authors, year and DOI were confirmed in the Crossref record, not in the full text.

## Peer-reviewed papers

| Source | What it supports here |
|---|---|
| Longman, I. M. (1959). Formulas for computing the tidal accelerations due to the moon and the sun. *Journal of Geophysical Research*, 64(12), 2351-2355. [DOI](https://doi.org/10.1029/JZ064i012p02351) | The formulas of `tide.py` |
| Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4), J25-J32. [DOI](https://doi.org/10.1190/1.1988183) | The newer standard that this package does not follow (decision 0006) |
| LaFehr, T. R. (1991). Standardization in gravity reduction. *Geophysics*, 56(8). [DOI](https://doi.org/10.1190/1.1443137) | Why a reduction needs written standards (decision 0006) |
| Li, X. and Götze, H.-J. (2001). Ellipsoid, geoid, gravity, geodesy, and geophysics. *Geophysics*, 66(6), 1660-1668. [DOI](https://doi.org/10.1190/1.1487109) | Height above the ellipsoid against height above sea level, in the limits |
| Moritz, H. (2000). Geodetic Reference System 1980. *Journal of Geodesy*, 74(1), 128-133. [DOI](https://doi.org/10.1007/s001900050278) | The option `GRS80` |

## Dissertation

| Source | What it supports here |
|---|---|
| Silva, V. C. (2020). *Sistema Gravimétrico de Referência do estado de São Paulo: contribuição ao referencial geodésico*. Master's dissertation, Escola Politécnica, Universidade de São Paulo. [DOI](https://doi.org/10.11606/D.3.2020.tde-05042021-153203) | 50 µGal as the precision of a LaCoste and Romberg meter, used as the default in `Sigma`; time zone and calibration table as parameters to check again in old surveys |

## Book

| Source | What it supports here |
|---|---|
| Blakely, R. J. (1995). *Potential theory in gravity and magnetic applications*. Cambridge University Press. [DOI](https://doi.org/10.1017/CBO9780511549816) | Theory of gravity reduction |

## Standards

| Source | What it supports here |
|---|---|
| JCGM 100:2008. *Guide to the expression of uncertainty in measurement*. [BIPM](https://www.bipm.org/en/doi/10.59161/jcgm100-2008e) | Propagation of uncertainty (decision 0007) |
| ISO 8601-1:2019. *Date and time. Representations for information interchange. Part 1: Basic rules*. [ISO](https://www.iso.org/standard/70907.html) | The only date format accepted (decision 0004) |
| ISO/IEC/IEEE 42010:2022. *Architecture description*. [ISO](https://www.iso.org/standard/74393.html) | Readers, concerns and views in `architecture.md` |
| ISO/IEC 25010:2023. *Product quality model*. [ISO](https://www.iso.org/standard/78176.html) | Names of the quality attributes |

The text of the ISO standards is not free. Title, year and scope were confirmed through search results that point to the catalogue of ISO, not in the full text.

## Official documentation and data

| Source | What it supports here |
|---|---|
| LaCoste and Romberg (2002). *Instruction manual, model G and D gravity meters*, chapter 1. [Copy at the University of Hawaii](https://ftp.soest.hawaii.edu/pibhmc/Calibration_Manuals/primaryinfo.pdf) | The rule of the calibration table, its worked example, and the drift of an aged meter |
| National Imagery and Mapping Agency (1999). *Gravity station data format and anomaly computations*, in USGS Open-File Report 2006-1204. [USGS](https://pubs.usgs.gov/of/2006/1204/Gravity/computations.pdf) | The newer WGS 84 constants (decision 0006) |
| NIST. *CODATA value: Newtonian constant of gravitation*. [NIST](https://physics.nist.gov/cgi-bin/cuu/Value?bg) | The G of today (decision 0006) |
| Astropy. *Solar System ephemerides*. [Documentation](https://docs.astropy.org/en/stable/coordinates/solarsystem.html) | The independent places of Moon and Sun in `tools/make_tide_reference.py` |
| Leeman, J. *LongmanTide*, MIT licence. [Repository](https://github.com/jrleeman/LongmanTide) | The software from which the tide code is adapted |

## Architecture practice

| Source | What it supports here |
|---|---|
| Brown, S. *The C4 model for visualising software architecture*. [Site of the author](https://c4model.com) | Levels of the context and component figures |
| The Open Group. *The TOGAF Standard*. [Official page](https://www.opengroup.org/togaf) | Phases in the last table of `architecture.md` |
| Nygard, M. (2011). *Documenting architecture decisions*. [Signed article](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | Format of the decision records |
