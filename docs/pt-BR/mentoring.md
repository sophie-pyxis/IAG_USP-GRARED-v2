[English](../mentoring.md) | **Português**

# Guia de mentoria: GRARED

Leia primeiro o README, responda por conta própria e depois compare com os registros de decisão.

## Engenharia sênior

| Pergunta | O que uma boa resposta contém |
|---|---|
| Por que o circuito precisa fechar, e o que um circuito fechado **não** prova? | Duas leituras de um lugar dão a deriva. A reta passa pelas duas por construção, então um relógio ou uma altitude errada ainda fecha em 0,000 |
| A gravidade normal já errou em 2.000 mGal e ninguém percebeu. Qual teste pega isso? | Um valor conhecido no equador e no polo, não uma comparação do programa com ele mesmo |
| O teste antigo "estações repetidas concordam" não podia falhar. Por quê? | Ele agrupava por nome, e o único nome repetido era o da base, que concorda por construção. A chave certa é o lugar |
| Uma das três leituras tem dois dígitos trocados. Onde você pega o erro? | Antes da média, com um limite bem acima da dispersão real e com a linha na mensagem |

## Principal engineer

| Pergunta | O que uma boa resposta contém |
|---|---|
| Como provar que uma reescrita não mudou um resultado científico? | Valores de referência congelados antes da primeira mudança, em uma grade que chega às bordas, com uma tolerância que tem motivo |
| Valores congelados mantêm vivos os erros antigos. O que mais é preciso? | Um método independente: outra efeméride para a maré, o exemplo do fabricante para a tabela, uma verdade escondida para a cadeia |
| A linha 2400 do gravímetro 965 parece errada em um dígito. Você corrige? | A evidência, a fonte que falta, o custo de estar errado e um aviso que viaja com o resultado |
| Quando um aviso é melhor do que um erro? | Quando a entrada pode estar certa. Avisos demais são ignorados, então cada um precisa de um limite que se possa defender |

## Principal architect

| Pergunta | O que uma boa resposta contém |
|---|---|
| Um padrão mais novo move todas as anomalias em 0,1436 mGal. Você adota? | Quem junta estes mapas com outros, desvio constante contra mudança local, uma data única para todos e dados antigos reduzidos de novo |
| Quem é dono das tabelas de calibração? | Uma pessoa responsável no laboratório, uma fonte para cada número, versões e uma regra para as dúvidas |
| Para onde vai o próximo mês de trabalho: modelo de maré, posicionamento ou densidade? | O balanço de incertezas: 0,0061, 0,0983 e 10,2914 mGal no cume. Depois, a pergunta que o mapa precisa responder |
| Como outro laboratório repetiria este trabalho daqui a dez anos? | Versões travadas, dados ao lado do código, resultados que um comando escreve de novo e limites à vista |

## A mesma ideia em outros repositórios

Leia as duas decisões lado a lado. A ideia é a mesma, e os motivos não.

| Ideia | Aqui | Lá |
|---|---|---|
| Parar, ou seguir com uma marca | [0004](adr/0004-refuse-or-warn.md) | [Lakehouse de bebidas: julgar o lote e cada grupo](https://github.com/sophie-pyxis/case-beverage-sales-lakehouse/blob/main/docs/pt-BR/adr/0008-judge-batch-and-group.md) |
| Provar com uma fonte publicada | [0005](adr/0005-end-of-the-calibration-table.md) | [Desmatamento: um código de projeção publicado e uma checagem de lugar](https://github.com/sophie-pyxis/case-deforestation-monitoring/blob/main/docs/pt-BR/adr/0004-published-projection-code.md) |
| Um padrão muda a partir de um dia | [0006](adr/0006-keep-the-classic-constants.md) | [ADR Hub: aprovação e efeito são duas datas](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/pt-BR/adr/0008-two-dates.md) |

**Compare.** Escreva a mudança para o padrão mais novo como uma decisão com data de início, como faz o ADR Hub. Que mapas você calcularia de novo, e quais deixaria?

Que nível cada decisão teria na sua empresa, e quem aprovaria? O [guia de decisão](https://github.com/sophie-pyxis/adr_hub/blob/main/docs/pt-BR/decision-guide.md) do ADR Hub ajuda a responder.

O curso gratuito [Sopa Architecture Formation](https://sophie-pyxis.github.io/sopa-architecture-formation/pt/#casos) mostra as aulas que usam este repositório.
