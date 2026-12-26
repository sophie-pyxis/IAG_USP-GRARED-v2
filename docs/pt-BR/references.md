[English](../references.md) | **Português**

# Fontes: GRARED

Cada fonte está aqui porque sustenta uma escolha deste repositório. Todas foram conferidas em 26 de dezembro de 2026. Nos artigos e no livro, título, autoria, ano e DOI foram confirmados no registro da Crossref, não no texto completo.

## Artigos revisados por pares

| Fonte | O que sustenta aqui |
|---|---|
| Longman, I. M. (1959). Formulas for computing the tidal accelerations due to the moon and the sun. *Journal of Geophysical Research*, 64(12), 2351-2355. [DOI](https://doi.org/10.1029/JZ064i012p02351) | As fórmulas de `tide.py` |
| Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4), J25-J32. [DOI](https://doi.org/10.1190/1.1988183) | O padrão mais novo, que este pacote não segue (decisão 0006) |
| LaFehr, T. R. (1991). Standardization in gravity reduction. *Geophysics*, 56(8). [DOI](https://doi.org/10.1190/1.1443137) | Por que uma redução precisa de padrões escritos (decisão 0006) |
| Li, X. e Götze, H.-J. (2001). Ellipsoid, geoid, gravity, geodesy, and geophysics. *Geophysics*, 66(6), 1660-1668. [DOI](https://doi.org/10.1190/1.1487109) | Altitude sobre o elipsoide e sobre o nível do mar, nos limites |
| Moritz, H. (2000). Geodetic Reference System 1980. *Journal of Geodesy*, 74(1), 128-133. [DOI](https://doi.org/10.1007/s001900050278) | A opção `GRS80` |

## Dissertação

| Fonte | O que sustenta aqui |
|---|---|
| Silva, V. C. (2020). *Sistema Gravimétrico de Referência do estado de São Paulo: contribuição ao referencial geodésico*. Dissertação de mestrado, Escola Politécnica, Universidade de São Paulo. [DOI](https://doi.org/10.11606/D.3.2020.tde-05042021-153203) | 50 µGal como precisão de um gravímetro LaCoste and Romberg, usada como padrão em `Sigma`; fuso e tabela de calibração como parâmetros a conferir de novo em levantamentos antigos |

## Livro

| Fonte | O que sustenta aqui |
|---|---|
| Blakely, R. J. (1995). *Potential theory in gravity and magnetic applications*. Cambridge University Press. [DOI](https://doi.org/10.1017/CBO9780511549816) | Teoria da redução gravimétrica |

## Normas

| Fonte | O que sustenta aqui |
|---|---|
| JCGM 100:2008. *Guide to the expression of uncertainty in measurement*. [BIPM](https://www.bipm.org/en/doi/10.59161/jcgm100-2008e) | Propagação de incertezas (decisão 0007) |
| ISO 8601-1:2019. *Date and time. Representations for information interchange. Part 1: Basic rules*. [ISO](https://www.iso.org/standard/70907.html) | O único formato de data aceito (decisão 0004) |
| ISO/IEC/IEEE 42010:2022. *Architecture description*. [ISO](https://www.iso.org/standard/74393.html) | Leitores, preocupações e visões em `architecture.md` |
| ISO/IEC 25010:2023. *Product quality model*. [ISO](https://www.iso.org/standard/78176.html) | Nomes dos atributos de qualidade |

O texto das normas ISO não é gratuito. Título, ano e escopo foram confirmados em resultados de busca que apontam para o catálogo da ISO, não no texto completo.

## Documentação oficial e dados

| Fonte | O que sustenta aqui |
|---|---|
| LaCoste and Romberg (2002). *Instruction manual, model G and D gravity meters*, capítulo 1. [Cópia na Universidade do Havaí](https://ftp.soest.hawaii.edu/pibhmc/Calibration_Manuals/primaryinfo.pdf) | A regra da tabela de calibração, seu exemplo resolvido e a deriva de um aparelho envelhecido |
| National Imagery and Mapping Agency (1999). *Gravity station data format and anomaly computations*, no USGS Open-File Report 2006-1204. [USGS](https://pubs.usgs.gov/of/2006/1204/Gravity/computations.pdf) | As constantes mais novas do WGS 84 (decisão 0006) |
| NIST. *CODATA value: Newtonian constant of gravitation*. [NIST](https://physics.nist.gov/cgi-bin/cuu/Value?bg) | O G de hoje (decisão 0006) |
| Astropy. *Solar System ephemerides*. [Documentação](https://docs.astropy.org/en/stable/coordinates/solarsystem.html) | As posições independentes de Lua e Sol em `tools/make_tide_reference.py` |
| Leeman, J. *LongmanTide*, licença MIT. [Repositório](https://github.com/jrleeman/LongmanTide) | O software do qual o código de maré foi adaptado |

## Prática de arquitetura

| Fonte | O que sustenta aqui |
|---|---|
| Brown, S. *The C4 model for visualising software architecture*. [Site do autor](https://c4model.com) | Níveis das figuras de contexto e componentes |
| The Open Group. *The TOGAF Standard*. [Página oficial](https://www.opengroup.org/togaf) | Fases na última tabela de `architecture.md` |
| Nygard, M. (2011). *Documenting architecture decisions*. [Artigo assinado](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) | Formato dos registros de decisão |
