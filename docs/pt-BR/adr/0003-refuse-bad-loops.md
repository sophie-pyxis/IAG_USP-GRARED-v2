[English](../../adr/0003-refuse-bad-loops.md) | **Português**

# 0003: Recusar um circuito que não fecha

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

O programa dividia pelo tempo da última leitura, qualquer que fosse a estação.

## Decisão

Parar quando a última estação não é a primeira, quando os horários estão fora de ordem ou quando uma leitura está fora da tabela de calibração.

## Opções recusadas

- Avisar e continuar: o mapa errado é impresso do mesmo jeito.

## Consequências

- Um circuito por arquivo. Redes com várias bases pedem um ajuste por mínimos quadrados, que está fora do escopo.

## Quando mudar

Quando um levantamento tiver várias bases ou vários circuitos. Um ajuste por mínimos quadrados da rede inteira substitui então a reta.

## Fontes

- Blakely, R. J. (1995). *Potential theory in gravity and magnetic applications*. Cambridge University Press. [Link](https://doi.org/10.1017/CBO9780511549816)
