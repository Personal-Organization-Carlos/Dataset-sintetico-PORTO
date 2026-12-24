# Dataset sintético PORTO

Gera uma base de imagens sintéticas para medir se um modelo de visão e linguagem preserva a grafia antiga do português. O texto vem das transcrições de referência do [PORTO](https://huggingface.co/datasets/LIACC/PORTO); as imagens são renderizadas aqui, com e sem desfoque.

## Como usar

Requer Python 3.14 e cerca de 2 GB livres.

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python executar.py tudo
```

Cada etapa também roda sozinha, por exemplo `python executar.py planilha`.

| Etapa | O que faz | Saída |
|---|---|---|
| `baixar` | PORTO, dicionários Hunspell e fonte, conferidos por SHA-256 | `dados/` |
| `texto` | extrai as transcrições de referência | `saida/intermediario/` |
| `detectar` | acha palavras fora do dicionário atual e sugere a forma moderna | `saida/intermediario/` |
| `selecionar` | recorta o trecho em volta de cada palavra e escolhe os mais variados | `saida/intermediario/` |
| `planilha` | palavras e correções sugeridas, só para consulta | `saida/palavras_selecionadas.xlsx` |
| `imagens` | imagens com e sem desfoque, em grafia antiga e modernizada | `saida/dataset/` |
| `resumo` | contagens de cada etapa, por livro e por distância | `saida/resumo/` |

## Ajustes

Tudo fica em `config.yaml`. Depois de mudar, rode `executar.py tudo`; o que já foi baixado é reaproveitado.

| Quero mudar | Parâmetro |
|---|---|
| palavras em volta da palavra antiga | `trechos.palavras_antes`, `trechos.palavras_depois` |
| trechos por livro | `amostra.trechos_por_livro`, `amostra.trechos_por_livro_especifico` |
| variedade | `amostra.variedade` (0 a 1), pesos e limites de repetição |
| marcação na planilha | `planilha.distancia_para_marcar` |
| quebra de linha | `imagens.max_caracteres_por_linha` |
| intensidade do desfoque | `imagens.desfoques` (aceita vários valores) |

## Formato da base

`saida/dataset/metadados.csv` tem uma linha por imagem: caminho, livro, ano, `grafia` (antiga ou modernizada), `qualidade` (`legivel` ou `borrada_1.6`, com desfoque de raio 1,6), `texto` impresso e `alvos`, a lista de palavras antigas do trecho com a forma moderna sugerida, as alternativas e as regras. `parametros.json` guarda a configuração usada.

Para usar no projeto Analise-grafia-qwen, copie a pasta `saida/dataset` para `dados/dataset` daquele projeto.

## Limitações

As formas modernas são as sugeridas automaticamente, sem revisão humana. A planilha ajuda a localizar as mais duvidosas, mas editá-la não muda a base.

Em 19 trechos dos dois livros mais antigos, a versão modernizada ainda contém palavras com s longo (ſ). Na maioria delas a letra está no início da palavra: a consulta ao dicionário a converte em S comum, reconhece a palavra como atual e não a trata como alvo.

## Organização

```
config.yaml     ajustes
executar.py     ponto de entrada
src/            uma etapa por arquivo
dados/          material baixado (fora do git)
saida/          base, planilha e resumo
```

## Licenças

PORTO: CC-BY 4.0 (Osório e Lopes Cardoso, 2025). Liberation Serif: SIL OFL. Dicionários: ver o repositório do LibreOffice.
