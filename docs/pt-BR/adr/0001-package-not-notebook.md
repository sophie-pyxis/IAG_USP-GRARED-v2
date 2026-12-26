[English](../../adr/0001-package-not-notebook.md) | **Português**

# 0001: Um pacote com testes, não um notebook

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

O método vivia em um notebook, com caminhos e parâmetros dentro das células, ao lado de um programa de desktop mais antigo.

## Decisão

Publicar uma função, `reduce_survey`, e uma linha de comando. Os parâmetros são explícitos e cada passo é uma coluna na saída.

## Opções recusadas

- Manter o notebook: fácil de começar e difícil de testar.

## Consequências

- Os resultados podem ser comparados entre versões.
- A interface de desktop deixou de existir.

## Quando mudar

Quando a maioria das pessoas quiser explorar em vez de reduzir. Um notebook pode então chamar o pacote, mas as fórmulas ficam aqui.

## Fontes

- Hinze, W. J. et al. (2005). New standards for reducing gravity data: the North American gravity database. *Geophysics*, 70(4). [Link](https://doi.org/10.1190/1.1988183)
