[English](../../adr/0006-keep-the-classic-constants.md) | **Português**

# 0006: Manter as constantes clássicas e dizer quanto custam

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Três constantes são mais antigas do que os padrões de hoje.

| Constante | Aqui | Valor mais novo | Efeito no exemplo |
|---|---|---|---|
| Gravidade normal no equador, opção `WGS84` | 978032,67714 mGal, o primeiro WGS 84 | 978032,53359 mGal | os mesmos 0,1436 mGal em toda estação |
| Placa, 2πG | 0,04192, com G = 6,672e-11 | 0,04194, com G = 6,67430e-11 | 0,1040 mGal no cume, a 2.455 m |
| Ar livre | 0,308596 mGal/m em toda latitude e altitude | uma fórmula com latitude e termo de segunda ordem | cresce com a altitude; não medido aqui |

São valores clássicos, não deslizes. Um desvio igual em todas as estações não muda nenhuma diferença entre elas.

## Decisão

Manter as três constantes. Escrever seu custo aqui e nos resultados, e testar os dois valores de G.

## Opções recusadas

- Trocar em silêncio: mapas feitos com a versão 2.0.0 deixariam de encaixar com os novos.
- Oferecer já os valores mais novos como opção: ninguém pediu, e dois jeitos de estar certo facilitam um mapa misturado.

## Consequências

- Os resultados deste pacote podem ser comparados entre si e com a primeira versão.
- Para juntá-los a um banco de dados que segue Hinze et al. (2005), reduza as leituras de novo com as regras desse banco. Um desvio constante não basta.

## Quando mudar

Quando os resultados precisarem entrar em um banco de dados nacional ou continental. O padrão novo vem então por inteiro, em uma nova versão principal.

## Fontes

- Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4), J25-J32. [Link](https://doi.org/10.1190/1.1988183)
- National Imagery and Mapping Agency (1999). *Gravity station data format and anomaly computations*, distribuído com o USGS Open-File Report 2006-1204. [Link](https://pubs.usgs.gov/of/2006/1204/Gravity/computations.pdf)
- NIST. *CODATA value: Newtonian constant of gravitation*. [Link](https://physics.nist.gov/cgi-bin/cuu/Value?bg)
