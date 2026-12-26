[English](../../adr/0004-refuse-or-warn.md) | **Português**

# 0004: Recusar o impossível, avisar sobre o improvável

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

A base fecha em 0,000 mGal por construção, então um circuito fechado prova pouco. A versão 2.0.0 aceitava, sem avisar:

| Entrada | O que acontecia |
|---|---|
| `12/09/2017` para 12 de setembro | lido como 9 de dezembro, com a maré daquele dia |
| 2194.86 digitado como 2914.86 em uma das três leituras | a média escondia, e a estação errava em 242,617 mGal |
| latitude -223.767, altitude `inf`, densidade 2670 | um número, ou "não é um número" no resultado |
| UTC+3 no Brasil | anomalias com até 0,147 mGal de erro, e a base ainda fechava |

Quando recusava, não dizia em qual linha.

## Decisão

- Uma entrada que **não pode** estar certa gera `SurveyError`: células vazias ou não numéricas, valores fora dos limites físicos, datas que não começam pelo ano (ISO 8601-1), três leituras que diferem em mais de 1 unidade do contador, um relógio que volta atrás.
- Uma entrada apenas **improvável** gera `SurveyWarning` ao lado do resultado: um fuso UTC a mais de 3,5 h da longitude, uma base com duas posições, uma linha de calibração duvidosa.
- As mensagens sobre uma célula dizem a linha do arquivo. Até dez falhas aparecem de uma vez.
- `SurveyError` é um `ValueError`, então programas escritos para a versão 2.0.0 continuam a capturá-lo.

## Opções recusadas

- Adivinhar o formato da data: certo em alguns arquivos e errado em silêncio nos outros.
- Recusar também o improvável: fusos políticos existem, e um alarme que toca demais acaba desligado.
- Uma biblioteca de esquema: poucas regras em nove colunas não pagam uma dependência.

## Consequências

- Alguns arquivos que a versão 2.0.0 aceitava agora são recusados. A entrada deles estava errada ou ambígua.
- Os limites estão à vista no topo de `src/grared/survey.py`.

## Quando mudar

Quando um levantamento válido for recusado. O limite está então errado, e o levantamento vira um teste.

## Fontes

- ISO 8601-1:2019. *Date and time. Representations for information interchange. Part 1: Basic rules*. [Link](https://www.iso.org/standard/70907.html)
