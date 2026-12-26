[English](../architecture.md) | **Português**

# Arquitetura: GRARED

O GRARED é uma biblioteca pequena com uma linha de comando. Não tem servidor, banco de dados nem rede. O que interessa é a ordem da física e o que o pacote se recusa a fazer.

## Quem lê o quê

Organizado como sugere a ISO/IEC/IEEE 42010: quem lê, sua preocupação e a visão que responde.

| Quem lê | Preocupação | Visão |
|---|---|---|
| Geofísica | Quais fórmulas, em que ordem, e de que tamanho? | [Cadeia](../img/pt/chain.svg), [tamanhos](../img/pt/scale.svg), `src/grared/corrections.py` |
| Equipe de campo | O que preciso trazer de volta? | [O dia](../img/pt/loop.svg), decisão [0003](adr/0003-refuse-bad-loops.md) |
| Revisão de um mapa | Qual é a certeza deste número? | [Balanço](../img/pt/budget.svg), decisão [0007](adr/0007-uncertainty-by-propagation.md) |
| Quem usa uma versão antiga | Meus resultados mudam? | Decisões [0005](adr/0005-end-of-the-calibration-table.md) e [0006](adr/0006-keep-the-classic-constants.md) |
| Engenharia | Onde entra uma mudança? | Contexto e componentes, abaixo |

## Contexto

![Entra um arquivo, sai uma tabela](../img/pt/context.svg)

## Componentes

![As fórmulas nunca leem um arquivo](../img/pt/modules.svg)

Armazenamento e física ficam separados só onde isso compensa: `calibration.py` lê um CSV, e `cli.py` lê e escreve os arquivos de quem usa. Não há portas, adaptadores nem plug-ins, porque há um formato de entrada e um de saída.

## O que acontece com uma entrada

![Recusar, avisar ou calcular](../img/pt/checks.svg)

## A física, passo a passo

| Passo | Por que existe | Sinal | Tamanho no exemplo, mGal |
|---|---|---|---|
| Calibração | O contador de um gravímetro de mola não está em mGal, e cada aparelho é diferente | | cerca de 1 % da leitura |
| Tripé | O aparelho fica acima do marco, onde a gravidade é menor | + | 0,0025 a 0,0037 |
| Maré | Lua e Sol puxam a estação e deformam a Terra sob ela | + | -0,0453 a 0,1096 |
| Deriva | A mola muda durante o dia, e o transporte a sacode | - | 0 a 0,1553 |
| Gravidade normal | A Terra é mais larga no equador e gira | - | 33,5050 entre estações |
| Ar livre | Uma estação mais alta fica mais longe do centro | + | 7,7149 a 757,6032 |
| Placa de Bouguer | A rocha entre o nível do mar e a estação também puxa | - | 2,7982 a 274,7793 |
| Terreno | Morros reais não são placas planas | | **não calculado**, veja os limites no README |

A deriva do exemplo é de 0,1553 mGal em 9,9 horas. O manual do fabricante dá menos de meio mGal por mês para um aparelho já envelhecido, cerca de 0,0069 mGal no mesmo tempo. Portanto, o envelhecimento explica pouco do erro de fechamento. Saltos no transporte são uma causa provável, e uma reta só consegue reparti-los.

## Atributos de qualidade

Nomes da ISO/IEC 25010. Um atributo sem evidência é um desejo.

| Atributo | Como o desenho o garante | Evidência |
|---|---|---|
| Correção funcional | Nenhum número mudou por acidente | `test_golden.py`: 57 levantamentos e 400 pontos de maré contra a versão 2.0.0, dentro de 1e-9 mGal |
| Correção funcional | A maré é julgada por outro método | `test_tide.py`: 0,0009 mGal de diferença típica e 0,0038 mGal de maior diferença para o astropy, 400 pontos |
| Correção funcional | Uma anomalia escondida é reencontrada | `test_a_hidden_anomaly_is_found_again`: qualquer lugar, altitude, deriva e densidade, dentro de 1e-6 mGal |
| Confiabilidade | Entrada errada para, e mostra a linha | `test_input_checks.py` |
| Manutenibilidade | Cada fórmula existe sozinha | `corrections.py` não lê nem escreve nada |
| Flexibilidade | macOS, Linux e Windows, Python 3.12 e 3.15 | matriz do CI |
| Segurança | Nada deixa o computador | `test_the_wheel_works_alone_and_offline` bloqueia a rede |

Velocidade não é um atributo aqui. Um circuito tem dezenas de leituras, e a redução leva milissegundos.

## Com dez vezes o volume

Muitos circuitos podem ser reduzidos um depois do outro, porque as tabelas são lidas uma vez. A primeira coisa a quebrar não é o computador. É o método: circuitos que compartilham estações vão discordar, e a resposta é um ajuste de rede, não um laço mais rápido.

## Onde isso entra em um método corporativo

| Documento | Fase do TOGAF ADM |
|---|---|
| README, *O problema em um minuto* | A, Visão de Arquitetura |
| Visões acima | B, C e D, Negócio, Sistemas de Informação e Tecnologia |
| Registros de decisão | E, Oportunidades e Soluções |
| CI e testes | G, Governança da Implementação |
