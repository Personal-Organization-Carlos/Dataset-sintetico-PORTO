"""Etapa 3: encontra as palavras em grafia antiga e sugere a forma moderna.

Uma palavra é tratada como grafia antiga quando:
  1. não existe nos dicionários de validação (pt_BR e pt_PT), nem difere de uma palavra deles só por acento;
  2. as regras de atualização do config.yaml a transformam em uma palavra do dicionário pt_BR.
Entre várias formas possíveis, prefere a que não exige acrescentar acento e a que usa menos regras.
As demais ficam registradas como alternativas.
As formas_fixas do config.yaml são acrescentadas sem passar por esses critérios.
"""
import collections

import pyarrow as pa
import pyarrow.parquet as pq

from .comum import INTERMEDIARIO, config, distancia_edicao, salvar_csv, salvar_json
from .lexico import LETRAS, Regras, chave, existe, formas

MAX_ALTERNATIVAS = 3


def fora_do_dicionario(palavras, dc, idiomas):
    """Palavras ausentes de todos os dicionários, mesmo ignorando acentos."""
    chaves = {chave(p) for p in palavras}
    conhecidas, chaves_conhecidas = set(), set()
    for idioma in idiomas:
        for f in formas(idioma):
            if f in palavras:
                conhecidas.add(f)
            if (k := chave(f)) in chaves:
                chaves_conhecidas.add(k)

    def tamanho_ok(p):
        return len(p) >= dc['tamanho_minimo'] or any(c in p for c in dc['sem_tamanho_minimo_se_contem'])
    return sorted(p for p in palavras - conhecidas if tamanho_ok(p) and chave(p) not in chaves_conhecidas)


def sugerir_por_regras(palavras, dc, lx):
    """{palavra antiga: (sugestão, alternativas, regras usadas)}"""
    regras = Regras(dc['regras'], dc['profundidade_regras'])
    variantes = {p: regras.variantes(p) for p in palavras}
    chaves = {chave(v) for vs in variantes.values() for v in vs}
    modernas = collections.defaultdict(set)     # forma sem acento -> palavras do pt_BR
    for f in formas(lx['norma_moderna']):
        if (k := chave(f)) in chaves:
            modernas[k].add(f)

    sugestoes = {}
    for p in palavras:
        opcoes = {}                             # moderna -> ((precisou de acento, nº de regras, moderna), regras)
        for v, (n, nomes) in variantes[p].items():
            for m in modernas.get(chave(v), ()):
                ordem = (m != v, n, m)
                if m not in opcoes or ordem < opcoes[m][0]:
                    opcoes[m] = (ordem, nomes)
        validas = []
        for m, (_, nomes) in sorted(opcoes.items(), key=lambda o: o[1][0]):
            if existe(m, [lx['norma_moderna']]):
                validas.append((m, nomes))
                if len(validas) > MAX_ALTERNATIVAS:
                    break
        if validas and not existe(p, lx['validacao']):
            sugestoes[p] = (validas[0][0], [m for m, _ in validas[1:]], '+'.join(validas[0][1]))
    return sugestoes


def executar():
    cfg = config()
    dc, lx = cfg['deteccao'], cfg['lexico']
    pars = pq.read_table(INTERMEDIARIO / 'paragrafos.parquet').to_pylist()
    ocorrencias = [(p, m.start(), m.end(), m.group()) for p in pars for m in LETRAS.finditer(p['texto'])]
    palavras = {o[3].lower() for o in ocorrencias}

    fora = fora_do_dicionario(palavras, dc, lx['validacao'])
    sugestoes = sugerir_por_regras(fora, dc, lx)
    sugestoes |= {antiga: (moderna, [], 'forma_fixa') for antiga, moderna in dc['formas_fixas'].items()}

    achadas = [dict(pagina=p['pagina'], paragrafo=p['paragrafo'], inicio=a, fim=b, forma=f, antiga=f.lower())
               for p, a, b, f in ocorrencias if f.lower() in sugestoes]
    contagem = collections.Counter(o['antiga'] for o in achadas)
    grafias = [dict(antiga=a, sugestao=m, alternativas=' | '.join(alt), regras=r,
                    distancia=distancia_edicao(a, m), ocorrencias=contagem[a])
               for a, (m, alt, r) in sorted(sugestoes.items()) if contagem[a]]
    salvar_csv(INTERMEDIARIO / 'grafias_antigas.csv', grafias)
    pq.write_table(pa.Table.from_pylist(achadas), INTERMEDIARIO / 'ocorrencias.parquet')
    resumo = dict(palavras=len(ocorrencias), formas_distintas=len(palavras), fora_do_dicionario=len(fora),
                  grafias_antigas=len(grafias), ocorrencias_antigas=len(achadas))
    salvar_json(INTERMEDIARIO / 'resumo_deteccao.json', resumo)
    print(resumo)
