"""Etapa 1: baixa o PORTO, os dicionários Hunspell e a fonte, e confere o SHA-256 de cada arquivo.

O que já está em dados/ e confere não é baixado de novo.
"""
import shutil, tarfile, urllib.request
from concurrent.futures import ThreadPoolExecutor

from .comum import DADOS, config, sha256


def baixar(url, destino, hash_esperado):
    if destino.exists() and sha256(destino) == hash_esperado:
        print(f'  já existe: {destino.name}', flush=True)
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + '.parcial')
    print(f'  baixando:  {destino.name}', flush=True)
    with urllib.request.urlopen(url, timeout=120) as resposta, open(parcial, 'wb') as f:
        shutil.copyfileobj(resposta, f, 1 << 20)
    if (obtido := sha256(parcial)) != hash_esperado:
        raise SystemExit(f'{destino.name}: SHA-256 diferente do config.yaml (obtido {obtido})')
    parcial.replace(destino)


def executar():
    cfg = config()
    porto, lexico, fonte = cfg['porto'], cfg['lexico'], cfg['fonte']

    print('PORTO (cerca de 1,5 GB)', flush=True)
    base = f"https://huggingface.co/datasets/{porto['repositorio']}/resolve/{porto['revisao']}/data"
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda item: baixar(f'{base}/{item[0]}', DADOS / 'porto' / item[0], item[1]),
                      porto['arquivos'].items()))

    print('Dicionários Hunspell', flush=True)
    for caminho, h in lexico['arquivos'].items():
        baixar(f"{lexico['url_base']}/{caminho}", DADOS / 'lexico' / caminho.split('/')[-1], h)

    print('Fonte tipográfica', flush=True)
    ttf = DADOS / 'fonte' / fonte['arquivo']
    if not (ttf.exists() and sha256(ttf) == fonte['sha256']):
        pacote = DADOS / 'fonte' / fonte['url'].rsplit('/', 1)[1]
        baixar(fonte['url'], pacote, fonte['sha256_pacote'])
        with tarfile.open(pacote) as t:
            t.extract(fonte['arquivo'], DADOS / 'fonte', filter='data')
