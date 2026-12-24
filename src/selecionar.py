"""Etapa 4: recorta trechos em volta das grafias antigas e escolhe os mais variados de cada livro.

Cada trecho tem N palavras antes e N depois da palavra antiga (config.trechos). A cada rodada, cada livro
recebe o trecho com mais grafias e tipos de mudança ainda não usados (config.amostra). O texto modernizado
é o mesmo trecho com cada palavra antiga trocada pela forma moderna sugerida.
"""
import collections, random, re, unicodedata

import pyarrow.parquet as pq
from fontTools.ttLib import TTFont

from .comum import DADOS, INTERMEDIARIO, config, ler_csv, salvar_json


def igualar_maiusculas(modelo, palavra):
    if len(modelo) > 1 and modelo.isupper():
        return palavra.upper()
    return palavra[:1].upper() + palavra[1:] if modelo[:1].isupper() else palavra


def recortar(texto, inicio, tc):
    """(início, fim) do trecho em volta da palavra que começa em `inicio`, ou None se faltar contexto."""
    palavras = [m.span() for m in re.finditer(r'\S+', texto)]
    k = next(i for i, (a, b) in enumerate(palavras) if a <= inicio < b)
    i, j = k - tc['palavras_antes'], k + tc['palavras_depois']
    if tc['exigir_contexto_completo'] and (i < 0 or j >= len(palavras)):
        return None
    return palavras[max(0, i)][0], palavras[min(len(palavras) - 1, j)][1]


def montar_trechos(cfg):
    """Todos os trechos possíveis, por livro."""
    caracteres = TTFont(DADOS / 'fonte' / cfg['fonte']['arquivo']).getBestCmap()
    pars = {(p['pagina'], p['paragrafo']): p
            for p in pq.read_table(INTERMEDIARIO / 'paragrafos.parquet').to_pylist()}
    por_paragrafo = collections.defaultdict(list)
    for o in pq.read_table(INTERMEDIARIO / 'ocorrencias.parquet').to_pylist():
        por_paragrafo[o['pagina'], o['paragrafo']].append(o)

    trechos, descartes = collections.defaultdict(list), collections.Counter()
    for id_par, ocorrencias in sorted(por_paragrafo.items()):
        p = pars[id_par]
        for o in ocorrencias:
            corte = recortar(p['texto'], o['inicio'], cfg['trechos'])
            if corte is None:
                descartes['sem_contexto'] += 1
                continue
            a, b = corte
            texto = p['texto'][a:b]
            if any((c != ' ' and ord(c) not in caracteres) or unicodedata.combining(c) for c in texto):
                descartes['caractere_ausente_na_fonte'] += 1
                continue
            alvos = [x for x in ocorrencias if a <= x['inicio'] and x['fim'] <= b]
            trechos[p['livro']].append(dict(paragrafo=p, inicio=a, texto=texto, principal=o['antiga'], alvos=alvos))
    return trechos, descartes


def escolher(trechos, grafias, am, semente):
    """Rodadas entre os livros; em cada uma, o livro recebe o trecho de maior pontuação de variedade."""
    sorteio = random.Random(semente)
    usadas = collections.Counter()              # grafia -> trechos da base em que aparece
    escolhidos = {livro: [] for livro in sorted(trechos)}
    estado = {livro: dict(paginas=collections.Counter(), principais=collections.Counter(), regras=set(), ids=set())
              for livro in trechos}
    principais_total = collections.Counter()
    meta = {livro: am['trechos_por_livro_especifico'].get(livro, am['trechos_por_livro']) for livro in trechos}

    def regras_de(t):
        return {r for x in t['alvos'] for r in grafias[x['antiga']]['regras'].split('+')}

    for rodada in range(max(meta.values())):
        for livro in escolhidos:
            if rodada >= meta[livro]:
                continue
            e = estado[livro]
            livres = [i for i, t in enumerate(trechos[livro]) if i not in e['ids']
                      and e['paginas'][t['paragrafo']['pagina']] < am['max_por_pagina']
                      and e['principais'][t['principal']] < am['max_mesma_grafia_por_livro']
                      and principais_total[t['principal']] < am['max_mesma_grafia_total']]
            if not livres:
                continue
            if sorteio.random() < am['variedade']:
                def pontos(i):
                    t = trechos[livro][i]
                    novas = sum(usadas[g] == 0 for g in {x['antiga'] for x in t['alvos']})
                    return (am['peso_grafia_nova'] * novas + am['peso_regra_nova'] * len(regras_de(t) - e['regras']),
                            sorteio.random())
                i = max(livres, key=pontos)
            else:
                i = sorteio.choice(livres)
            t = trechos[livro][i]
            escolhidos[livro].append(t)
            e['ids'].add(i)
            e['paginas'][t['paragrafo']['pagina']] += 1
            e['principais'][t['principal']] += 1
            e['regras'] |= regras_de(t)
            principais_total[t['principal']] += 1
            usadas.update({x['antiga'] for x in t['alvos']})
    return escolhidos, meta


def modernizar(t, grafias):
    """Troca cada palavra antiga do trecho pela sugestão. Devolve o texto modernizado e a lista de alvos."""
    texto, alvos = t['texto'], []
    for x in sorted(t['alvos'], key=lambda x: -x['inicio']):    # do fim para o início, para não deslocar posições
        g = grafias[x['antiga']]
        nova = igualar_maiusculas(x['forma'], g['sugestao'])
        a, b = x['inicio'] - t['inicio'], x['fim'] - t['inicio']
        texto = texto[:a] + nova + texto[b:]
        alternativas = [igualar_maiusculas(x['forma'], s) for s in g['alternativas'].split(' | ') if s]
        alvos.append(dict(antiga=x['forma'], moderna=nova, alternativas=alternativas, regras=g['regras']))
    return texto, alvos[::-1]


def executar():
    cfg = config()
    grafias = {g['antiga']: g for g in ler_csv(INTERMEDIARIO / 'grafias_antigas.csv')}
    possiveis, descartes = montar_trechos(cfg)
    desconhecidos = set(cfg['amostra']['trechos_por_livro_especifico']) - set(possiveis)
    if desconhecidos:
        raise SystemExit(f'config.yaml: livro inexistente {sorted(desconhecidos)}. Disponíveis: {sorted(possiveis)}')
    escolhidos, meta = escolher(possiveis, grafias, cfg['amostra'], cfg['semente'])

    saida = []
    for livro, ts in escolhidos.items():
        if len(ts) < meta[livro]:
            print(f'  aviso: {livro} tem só {len(ts)} de {meta[livro]} trechos dentro dos limites do config.yaml')
        for n, t in enumerate(ts, 1):
            moderno, alvos = modernizar(t, grafias)
            p = t['paragrafo']
            saida.append(dict(id=f"{re.sub(r'[^A-Za-z0-9]', '', livro)}-{n:03d}", livro=livro, ano=p['ano'],
                              colecao=p['colecao'], pagina=p['pagina'], texto_antigo=t['texto'],
                              texto_moderno=moderno, alvos=alvos))
    salvar_json(INTERMEDIARIO / 'trechos.json', saida)
    resumo = dict(trechos_possiveis=sum(map(len, possiveis.values())), descartes=dict(descartes), trechos=len(saida),
                  alvos=sum(len(t['alvos']) for t in saida),
                  grafias_distintas=len({a['antiga'].lower() for t in saida for a in t['alvos']}))
    salvar_json(INTERMEDIARIO / 'resumo_selecao.json', resumo)
    print(resumo)
