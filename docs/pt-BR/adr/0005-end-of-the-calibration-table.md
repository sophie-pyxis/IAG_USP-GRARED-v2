[English](../../adr/0005-end-of-the-calibration-table.md) | **Português**

# 0005: Parar no fim da tabela de calibração

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Cada tabela tem uma linha a cada 100 unidades do contador, de 0 a 7000. A regra é: valor da linha, mais o resto da leitura vezes o fator da linha. A linha 7000 fecha a escala. Ela tem valor, mas seu fator é 1,0 nas 14 tabelas, enquanto o fator medido logo antes fica entre 1,00448 e 1,06795 (o gravímetro 915 só tem uns).

A versão 2.0.0 aceitava leituras acima de 7000 e abaixo de 7100, e usava esse 1,0.

## Prova

O manual do fabricante (LaCoste and Romberg, modelos G e D, página 1-8) mostra parte de uma tabela. Nela, cada valor acumulado é o anterior mais 100 vezes o fator de intervalo anterior. Um fator pertence ao intervalo **depois** da sua linha, e nenhum intervalo vem depois da última. O teste `test_the_rule_gives_the_worked_example_of_the_maker` repete o exemplo daquela página.

## Números antigos e novos

Leitura 7050, em mGal:

| Gravímetro | Versão 2.0.0 | Com o último fator medido | Diferença | Versão 2.1.0 |
|---|---|---|---|---|
| 257 | 7533,58 | 7536,98 | 3,40 | recusada |
| 372 | 7526,48 | 7529,79 | 3,31 | recusada |
| 454 | 7422,41 | 7425,14 | 2,73 | recusada |
| 41 | 7353,66 | 7355,64 | 1,98 | recusada |
| 602 | 7322,25 | 7324,19 | 1,94 | recusada |
| 11 | 7288,92 | 7290,37 | 1,45 | recusada |
| 622 | 7195,85 | 7196,86 | 1,01 | recusada |
| 613 | 7180,09 | 7180,99 | 0,90 | recusada |
| 913 | 7191,34 | 7192,22 | 0,88 | recusada |
| 914 | 7174,76 | 7175,52 | 0,76 | recusada |
| 674 | 7144,75 | 7145,37 | 0,62 | recusada |
| 965 | 7126,59 | 7127,00 | 0,41 | recusada |
| 996 | 7092,14 | 7092,36 | 0,22 | recusada |
| 915 | 7050,00 | 7050,00 | 0,00 | recusada |

## Decisão

Aceitar leituras até 7000, o último valor tabelado. Recusar tudo o que passa disso.

## Duas dúvidas que mantêm seus números

- **Gravímetro 965, linha 2400.** Em 978 de 980 passos, as tabelas obedecem à regra do fabricante dentro de 0,02 mGal. As duas exceções se encontram nessa linha: seu valor é 2423,47, e os dois vizinhos pedem cerca de 2423,57. Um dígito errado é provável, mas a folha do fabricante não estava disponível. O número fica, e leituras de 2400 a 2499 geram um aviso. Nenhuma leitura do exemplo cai ali.
- **Gravímetro 915.** Todos os seus fatores são 1. Pode ser um ajuste real ou uma tabela vazia. Os números ficam, com um aviso.

## Opções recusadas

- Continuar com o último fator medido: um palpite melhor, e ainda um palpite.
- Corrigir a linha 2400 pelos vizinhos: plausível, e sem prova de uma fonte independente.

## Consequências

- Uma leitura acima de 7000 para a redução e mostra sua linha.
- Leituras de 0 a 7000 dão os mesmos números de antes.

## Quando mudar

Quando a folha original de um gravímetro for encontrada. A tabela é então corrigida, com a folha como fonte e os dois números lado a lado.

## Fontes

- LaCoste and Romberg (2002). *Instruction manual, model G and D gravity meters*, capítulo 1. [Link](https://ftp.soest.hawaii.edu/pibhmc/Calibration_Manuals/primaryinfo.pdf)
