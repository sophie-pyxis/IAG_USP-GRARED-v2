[English](../../adr/0007-uncertainty-by-propagation.md) | **Português**

# 0007: Dar uma incerteza a cada anomalia, por propagação

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Quatro decimais em uma tabela parecem exatos. Quem lê não consegue separar uma anomalia real de 0,3 mGal do ruído.

## Decisão

`uncertainty_budget` leva um sigma de cada entrada pela inclinação da redução e soma as fontes independentes como quadrados (GUM, JCGM 100:2008).

Uma única leitura conta em três momentos. Em uma fração *f* do circuito, a gravidade é `base + c - (1 - f) c_first - f c_last`, então seu erro cresce por `sqrt(1 + (1 - f)² + f²)`: 1,22 no meio do circuito e 1,41 perto das pontas.

A dispersão das leituras é **medida** quando há locais visitados duas vezes. No exemplo, três locais dão 0,0829 mGal. Isso é oito vezes o último dígito do aparelho, então o transporte é uma causa mais provável do que a leitura. Os outros valores padrão são suposições e estão escritos ao lado de seus nomes em `Sigma`.

## Prova

`tests/test_uncertainty.py` move cada entrada, roda a redução inteira de novo e encontra as mesmas inclinações. Outro teste soma um ruído conhecido a 200 levantamentos inventados e o recupera.

## Opções recusadas

- Monte Carlo dentro do pacote: mais lento, e não diz qual entrada melhorar. A fórmula é linear em quase toda parte.
- Não mostrar incerteza: honesto só se quem lê já souber.

## Consequências

- No cume, a densidade vale 10,2914 mGal para ±0,1 g/cm³, e todas as entradas medidas juntas valem 0,16 mGal.
- A densidade é uma escolha sobre a geologia. Ela tem coluna própria, para que se possa deixá-la de fora.
- Um relógio errado não entra no balanço, porque é um erro e não uma dispersão. A decisão 0004 cuida dele.

## Quando mudar

Quando os levantamentos forem ajustados em rede. A matriz de covariância do ajuste substitui então este balanço.

## Fontes

- JCGM (2008). *Evaluation of measurement data. Guide to the expression of uncertainty in measurement*, JCGM 100:2008. [Link](https://www.bipm.org/en/doi/10.59161/jcgm100-2008e)
