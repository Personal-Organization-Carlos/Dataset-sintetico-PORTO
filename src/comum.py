"""Caminhos, configuração e leitura/gravação de arquivos usados por todas as etapas."""
import csv, hashlib, json, unicodedata
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / 'dados'
SAIDA = RAIZ / 'saida'
INTERMEDIARIO = SAIDA / 'intermediario'
DATASET = SAIDA / 'dataset'


def config():
    with open(RAIZ / 'config.yaml', encoding='utf-8') as f:
        return yaml.safe_load(f)


def sha256(arquivo):
    with open(arquivo, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def distancia_edicao(a, b):
    """Distância de Levenshtein: menor número de inserções, remoções e trocas de a até b."""
    anterior = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        atual = [i]
        for j, y in enumerate(b, 1):
            atual.append(min(anterior[j] + 1, atual[-1] + 1, anterior[j - 1] + (x != y)))
        anterior = atual
    return anterior[-1]


def ler_csv(arquivo):
    with open(arquivo, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def salvar_csv(arquivo, linhas):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


def ler_json(arquivo):
    with open(arquivo, encoding='utf-8') as f:
        return json.load(f)


def salvar_json(arquivo, dados):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
