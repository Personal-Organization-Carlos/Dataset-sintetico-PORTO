"""Etapa 2: lê a transcrição de referência (ground truth) de cada página do PORTO e a divide em parágrafos.

Junta palavras partidas por hífen no fim da linha e troca quebras de linha por espaço.
A grafia e a pontuação não são alteradas, salvo as substituições declaradas no config.yaml.
"""
import re
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .comum import DADOS, INTERMEDIARIO, config, salvar_json

HIFEN_NO_FIM_DA_LINHA = re.compile(r'(\w)-[ \t]*\n[ \t]*(\w)')
COLUNAS = ['corpus', 'book', 'date', 'filename', 'transcription', 'language']


def paragrafos(transcricao, substituicoes):
    for de, para in substituicoes.items():
        transcricao = transcricao.replace(de, para)
    for bloco in re.split(r'\n[ \t]*\n', transcricao.replace('\r\n', '\n')):
        texto = re.sub(r'\s+', ' ', HIFEN_NO_FIM_DA_LINHA.sub(r'\1\2', bloco)).strip()
        if texto:
            yield texto


def executar():
    cfg = config()
    linhas, paginas, outro_idioma = [], 0, 0
    for nome in sorted(cfg['porto']['arquivos']):
        for r in pq.read_table(DADOS / 'porto' / nome, columns=COLUNAS).to_pylist():
            paginas += 1
            if r['language'] != cfg['texto']['idioma']:
                outro_idioma += 1
                continue
            pagina = f"{r['corpus']}_{r['book']}_{r['date']}_{Path(r['filename']).stem}"
            for n, texto in enumerate(paragrafos(r['transcription'] or '', cfg['texto']['substituicoes'])):
                linhas.append(dict(pagina=pagina, paragrafo=n, colecao=r['corpus'], livro=r['book'],
                                   ano=int(r['date']), texto=texto))
    INTERMEDIARIO.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(linhas), INTERMEDIARIO / 'paragrafos.parquet')
    resumo = dict(paginas=paginas, paginas_outro_idioma=outro_idioma, paginas_usadas=paginas - outro_idioma,
                  paragrafos=len(linhas), livros=len({l['livro'] for l in linhas}))
    salvar_json(INTERMEDIARIO / 'resumo_texto.json', resumo)
    print(resumo)
