[English](README.md) | **Português**

![Um gravímetro sobre um morro à noite: a Lua puxa a leitura, e um corpo denso se esconde sob a rocha](docs/img/pt/hero.svg)

# GRARED

Redução de levantamentos gravimétricos relativos, da leitura do gravímetro à anomalia Bouguer.

<!-- portfolio:top -->
[![Página interativa](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/pagina-interativa.svg)](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/pt/)
[![In English](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/in-english.svg)](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/)
[![Testes](https://img.shields.io/github/actions/workflow/status/sophie-pyxis/IAG_USP-GRARED-v2/ci.yml?branch=main&style=for-the-badge&label=testes&labelColor=0b0a09)](https://github.com/sophie-pyxis/IAG_USP-GRARED-v2/actions/workflows/ci.yml)
[![Licença MIT](https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/licenca-mit.svg)](LICENSE)

<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">
<!-- /portfolio:top -->

> **Projeto de pesquisa.** Começou como projeto de pesquisa de graduação (PIBIC e PUB) no Laboratório de Métodos Potenciais, IAG-USP, e foi reconstruído em 2026 como um pacote testado. Tenho 12+ anos em dados, incluindo pesquisa, e já liderei e contratei times de dados.

> **Por que este repositório foi refeito.** Ele substitui o meu projeto de pesquisa original. Em 2026, refiz a arquitetura, o código, os testes e a documentação com os padrões que aprendi na prática e que hoje ensino em mentorias. O resultado é um case para estudar, apresentar e discutir.

**Página interativa: [English](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/) | [Português](https://sophie-pyxis.github.io/IAG_USP-GRARED-v2/pt/)**. Ela tem todas as figuras, um simulador e o código principal explicado linha por linha. Também abre a partir de `docs/pt/index.html`, sem internet.

## O problema em um minuto

Um gravímetro sobre um morro sente tudo ao mesmo tempo: a altitude, a latitude, a Lua, a própria mola cansada e a rocha embaixo. Só a rocha é geologia. Por isso um levantamento é um circuito: ler uma base, visitar as estações, voltar à base. O GRARED retira os outros efeitos um a um e guarda cada um em uma coluna.

A armadilha é que **o circuito sempre fecha**. A reta de deriva passa pelas duas leituras da base, então a base concorda consigo mesma ainda que o relógio, a altitude ou a densidade estejam errados. No exemplo, um sinal de menos perdido no fuso UTC custa 0,147 mGal, mais do que não corrigir a maré (0,067 mGal), e a base ainda fecha em 0,000.

![Um relógio errado custa mais do que não corrigir a maré](docs/img/pt/clock.svg)

## Como rodar

```sh
make up                  # ou: python3 tasks.py up
```

É preciso ter Python 3.12 ou mais novo. A primeira execução cria um ambiente privado em `.venv` e usa a internet uma vez. Depois disso nada deixa o seu computador. Não há conta, chave nem contêiner.

| Comando | O que faz |
|---|---|
| `python3 tasks.py up` | Reduz o levantamento de exemplo e explica cada correção e sua incerteza. Acrescente `--language pt-BR` para ler em português |
| `python3 tasks.py test` | Roda todos os testes |
| `python3 tasks.py demo` | Mede de novo os números abaixo e escreve `docs/results.json` |
| `python3 tasks.py docs` | Desenha as figuras e monta a página nos dois idiomas |
| `python3 tasks.py lint` | Confere estilo, tipos e se toda linha de código está explicada |

O seu levantamento, pela linha de comando ou em Python:

```sh
pip install .
grared examples/survey.csv --meter 965 --base-gravity 978789.852 --utc-offset -3 --explain
```

```python
import pandas as pd
from grared import Survey, reduce_survey, uncertainty_budget

survey = Survey(meter="965", base_gravity_mgal=978789.852, utc_offset_hours=-3)
data = pd.read_csv("examples/survey.csv")
result = reduce_survey(data, survey)
budget = uncertainty_budget(data, survey)
```

O arquivo precisa das colunas de [`examples/survey.csv`](examples/survey.csv): horários com o ano primeiro, graus decimais (sul e oeste negativos) e metros.

## Da leitura à anomalia

![Seis correções transformam uma leitura em anomalia Bouguer](docs/img/pt/chain.svg)

## Resultados

Maior erro na anomalia Bouguer do exemplo, com um erro de cada vez:

| Erro cometido | Efeito, mGal |
|---|---|
| Um dígito trocado em uma das três leituras | 242,617 |
| Densidade 2,77 no lugar de 2,67 g/cm3 | 10,291 |
| Altitude errada em 1 m | 0,197 |
| Deriva ignorada | 0,155 |
| Relógio com o sinal trocado (UTC+3) | 0,147 |
| Maré ignorada | 0,067 |
| 12 de setembro lido como 9 de dezembro | 0,013 |
| Tripé ignorado | 0,001 |

| Pergunta | Resposta |
|---|---|
| Os números mudaram? | Não. 57 levantamentos e 400 pontos de maré concordam com a versão 2.0.0 dentro de 1e-9 mGal. Leituras acima da tabela de calibração agora são recusadas |
| A maré está certa? | Ela difere de uma efeméride independente em 0,0009 mGal tipicamente e 0,0038 mGal no máximo, em 400 locais e datas |
| Quão boas são as leituras? | 0,0829 mGal, medidos em 3 locais visitados duas vezes |
| Qual é a certeza no cume? | ±0,16 mGal de todas as medidas, e ±10,2914 mGal para ±0,1 g/cm³ de densidade |

![A densidade traz mais dúvida do que todas as medidas juntas](docs/img/pt/budget.svg)

## O que mudou

| Versão | Mudança | Efeito |
|---|---|---|
| 2.1.0 | Leituras acima de 7000 são recusadas | O fator antigo era provisório, com até 3,40 mGal de erro na leitura 7050 |
| 2.1.0 | Células, datas, unidades e relógios errados são recusados ou geram aviso | Muitos deles viravam números |
| 2.1.0 | Incerteza de cada anomalia | Não havia |
| 2.0.0 | Gravidade normal errada na saída de exemplo | Toda anomalia errava em cerca de 2.000 mGal |
| 2.0.0 | Segundos de coordenadas negativas usavam os minutos | Posição errada em até cerca de um minuto de arco |
| 2.0.0 | Horas depois da meia-noite UTC ficavam no mesmo dia | Maré e deriva erradas |

## Decisões

| ADR | Decisão | Por quê |
|---|---|---|
| [0001](docs/pt-BR/adr/0001-package-not-notebook.md) | Um pacote com testes, não um notebook | Um resultado que não pode ser repetido não é um resultado |
| [0002](docs/pt-BR/adr/0002-decimal-degrees-and-timestamps.md) | Graus decimais e data com hora completa | O formato antigo causou dois erros |
| [0003](docs/pt-BR/adr/0003-refuse-bad-loops.md) | Recusar um circuito que não fecha | Sem a volta à base, a deriva não tem solução |
| [0004](docs/pt-BR/adr/0004-refuse-or-warn.md) | Recusar o impossível, avisar sobre o improvável | Um circuito fechado esconde quase todos os deslizes |
| [0005](docs/pt-BR/adr/0005-end-of-the-calibration-table.md) | Parar no fim da tabela de calibração | O fator da última linha nunca foi medido |
| [0006](docs/pt-BR/adr/0006-keep-the-classic-constants.md) | Manter as constantes clássicas e dizer quanto custam | Os mapas antigos continuam comparáveis |
| [0007](docs/pt-BR/adr/0007-uncertainty-by-propagation.md) | Dar uma incerteza a cada anomalia | Um número sem incerteza convida a uma curva de nível que não existe |

## Limites

- Só Bouguer simples, **sem correção de terreno**. Vales e picos vizinhos deixam o resultado baixo demais, sobretudo em um cume.
- O datum da altitude é seu para conferir. Receptores de satélite dão a altitude sobre o elipsoide, mapas dão a altitude sobre o nível do mar, e cada metro entre os dois vale 0,197 mGal.
- Um circuito por arquivo e uma única reta de deriva.
- A Terra sólida responde à maré com um fator fixo, e a carga oceânica não está incluída.
- As tabelas de calibração cobrem os 14 gravímetros do projeto original. A linha 2400 do gravímetro 965 parece 0,10 mGal baixa demais, e o gravímetro 915 tem uma tabela só de uns. Os dois mantêm seus números e geram um aviso ([0005](docs/pt-BR/adr/0005-end-of-the-calibration-table.md)).
- As incertezas padrão são suposições, escritas em `Sigma`. Troque pelas suas.

## Leia o código nesta ordem

1. [`reduction.py`](src/grared/reduction.py): o método inteiro em uma função.
2. [`corrections.py`](src/grared/corrections.py): altitude, latitude e deriva.
3. [`tide.py`](src/grared/tide.py): Lua e Sol.
4. [`calibration.py`](src/grared/calibration.py): do contador para mGal.
5. [`survey.py`](src/grared/survey.py): o que é recusado, e como isso é dito.
6. [`uncertainty.py`](src/grared/uncertainty.py): qual é a certeza.
7. [`synthetic.py`](src/grared/synthetic.py) e [`tests/`](tests): como tudo é provado.

## Para estudar

| Documento | Para quê |
|---|---|
| [Arquitetura](docs/pt-BR/architecture.md) | Visões por leitor, a física passo a passo, atributos de qualidade com evidência |
| [Decisões](docs/pt-BR/adr) | Contexto, decisão, opções recusadas e consequências |
| [Guia de mentoria](docs/pt-BR/mentoring.md) | Perguntas para engenharia e arquitetura, e as mesmas ideias em outros repositórios |
| [Fontes](docs/pt-BR/references.md) | Artigos, uma dissertação, normas e manuais por trás das escolhas |

<!-- portfolio:bottom -->
<img src="https://raw.githubusercontent.com/sophie-pyxis/sophie-pyxis/main/assets/house/divider.svg" width="100%" alt="">

## Mais deste portfólio

<table><tr>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-deforestation-monitoring/main/docs/img/pt/hero.svg" width="100%" alt="Um satélite varre a borda de uma clareira em uma floresta à noite"></a><br><b><a href="https://github.com/sophie-pyxis/case-deforestation-monitoring/blob/main/README.pt-BR.md">Desmatamento por município</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/case-promotion-experiment/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/case-promotion-experiment/main/docs/img/pt/hero.svg" width="100%" alt="Duas barracas de feira ao anoitecer; a mais cheia perde moedas por um buraco, e uma cortina esconde a balança"></a><br><b><a href="https://github.com/sophie-pyxis/case-promotion-experiment/blob/main/README.pt-BR.md">Qual desconto compensa?</a></b></td>
<td width="33%" valign="top"><a href="https://github.com/sophie-pyxis/sopa-architecture-formation/blob/main/README.pt-BR.md"><img src="https://raw.githubusercontent.com/sophie-pyxis/sopa-architecture-formation/main/assets/img/trilha-pt.svg" width="100%" alt="Um anel colorido com um arco para cada um dos nove degraus de carreira, e uma escada do Estágio à Diretoria"></a><br><b><a href="https://github.com/sophie-pyxis/sopa-architecture-formation/blob/main/README.pt-BR.md">Sopa Architecture Formation</a></b></td>
</tr></table>

[Todos os projetos](https://github.com/sophie-pyxis/sophie-pyxis/blob/main/README.pt-BR.md#projetos-em-destaque) · [Site](https://sophie-pyxis.github.io/?lang=pt) · [LinkedIn](https://www.linkedin.com/in/sophie-pyxis/) · [Artigos](https://dev.to/sophie-pyxis)
<!-- /portfolio:bottom -->

## Licença e créditos

[MIT](LICENSE). Escrito por Sophie Pyxis, com a colaboração e a orientação do Laboratório de Métodos Potenciais, Instituto de Astronomia, Geofísica e Ciências Atmosféricas, Universidade de São Paulo (IAG-USP). O código de maré foi adaptado do [LongmanTide](https://github.com/jrleeman/LongmanTide), de John Leeman, sob a licença MIT em [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
