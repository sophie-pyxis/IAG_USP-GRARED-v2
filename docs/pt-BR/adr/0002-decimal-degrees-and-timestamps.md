[English](../../adr/0002-decimal-degrees-and-timestamps.md) | **Português**

# 0002: Graus decimais e data com hora completa

**Situação:** aceita | **Arquiteta:** Sophie Pyxis

## Contexto

Graus, minutos e segundos eram somados à mão, e as coordenadas negativas usavam os minutos no lugar dos segundos. As horas não tinham data, então um levantamento que passava da meia-noite UTC voltava no tempo.

## Decisão

Ler graus decimais e a hora local completa, com um fuso UTC declarado.

## Opções recusadas

- Corrigir a fórmula antiga: mantém um formato que convida ao erro.

## Consequências

- Os arquivos antigos precisam ser convertidos uma vez.

## Quando mudar

Quando os arquivos de campo passarem a trazer um fuso por leitura, por exemplo em um levantamento que cruza uma fronteira.
