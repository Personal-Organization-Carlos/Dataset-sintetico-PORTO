"""Léxico Hunspell: expansão das formas flexionadas e regras de atualização ortográfica.

A consulta do spylls (~1 ms) é lenta para milhões de variantes. Por isso as formas de cada
dicionário são geradas uma vez a partir do .dic/.aff (sufixos em até 2 níveis, prefixos e
combinação prefixo+sufixo). Toda palavra-candidata e toda forma moderna escolhida são depois
confirmadas pela consulta oficial do spylls, que é a referência.
"""
import re
from functools import lru_cache

from spylls.hunspell import Dictionary

from .comum import DADOS, sem_acento

LETRAS = re.compile(r'[^\W\d_]+')


@lru_cache(maxsize=None)
def dicionario(lang):
    return Dictionary.from_files(str(DADOS / 'lexico' / lang))


def _gerar(regra, w, sufixo=True):
    if not regra.cond_regexp.search(w):
        return None
    if sufixo:
        return (w[:len(w) - len(regra.strip)] if regra.strip else w) + regra.add
    return regra.add + w[len(regra.strip):]


def formas(lang):
    """Gera (com repetições) as formas da língua, em minúsculas."""
    d = dicionario(lang)
    S, P, proibida = d.aff.SFX, d.aff.PFX, d.aff.FORBIDDENWORD

    def sufixos(radical, flags, nivel=2):
        for f in flags:
            for s in S.get(f, ()):
                w = _gerar(s, radical)
                if w is None:
                    continue
                yield w, s
                if nivel > 1 and s.flags:
                    for w2, _ in sufixos(w, s.flags, nivel - 1):
                        yield w2, None

    for palavra in d.dic.words:
        r, fl = palavra.stem, palavra.flags
        if proibida and proibida in fl:
            continue
        yield r.lower()
        sf = list(sufixos(r, fl))
        for w, _ in sf:
            yield w.lower()
        for f in fl:
            for p in P.get(f, ()):
                pw = _gerar(p, r, False)
                if pw is None:
                    continue
                yield pw.lower()
                if p.crossproduct:
                    for w, s in sf:
                        if s is not None and s.crossproduct:
                            x = _gerar(p, w, False)
                            if x:
                                yield x.lower()


def chave(w):
    return w if w.isascii() else sem_acento(w)


def existe(w, langs):
    """Consulta oficial do Hunspell, em minúsculas e com inicial maiúscula (nomes próprios).

    Falha conhecida: capitalize() converte o ſ inicial em S, e palavras como "ſe" são aceitas como atuais.
    """
    return any(dicionario(l).lookup(x) for l in langs for x in {w, w.capitalize()})


class Regras:
    def __init__(self, regras, profundidade):
        self.regras = []                        # (nome, expressão regular da forma antiga, forma moderna)
        for nome, regra in regras.items():
            antiga, moderna = regra.split(' → ')
            self.regras.append((nome, re.compile(antiga), moderna))
        self.profundidade = profundidade

    def variantes(self, w):
        """{variante: (nº de regras, nomes das regras)} com o menor caminho até cada variante."""
        vistos, fila = {w: (0, ())}, [w]
        for n in range(1, self.profundidade + 1):
            nova = []
            for v in fila:
                caminho = vistos[v][1]
                for nome, p, s in self.regras:
                    for m in p.finditer(v):
                        x = v[:m.start()] + m.expand(s) + v[m.end():]
                        if x and x not in vistos:
                            vistos[x] = (n, caminho + (nome,))
                            nova.append(x)
            fila = nova
        del vistos[w]
        return vistos
