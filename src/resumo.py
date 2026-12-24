"""Etapa 7: resume a construção da base em tabelas CSV (saida/resumo/).

  quantidades.csv   volume de dados em cada etapa e contagens sobre a base final
  por_livro.csv     trechos, palavras-alvo e grafias distintas de cada livro
  distancias.csv    distância de edição entre a grafia antiga e a sugestão
  imagens.csv       imagens por qualidade e grafia
"""
import collections

from .comum import DATASET, INTERMEDIARIO, SAIDA, config, ler_csv, ler_json, salvar_csv, sem_acento
from .lexico import LETRAS

RESUMO = SAIDA / 'resumo'


def executar():
    limite = config()['planilha']['distancia_para_marcar']
    texto, det, sel = (ler_json(INTERMEDIARIO / f'resumo_{n}.json') for n in ('texto', 'deteccao', 'selecao'))
    trechos = ler_json(INTERMEDIARIO / 'trechos.json')
    grafias = {g['antiga']: g for g in ler_csv(INTERMEDIARIO / 'grafias_antigas.csv')}
    imagens = ler_csv(DATASET / 'metadados.csv')
    usadas = {a['antiga'].lower() for t in trechos for a in t['alvos']}

    distancias = collections.Counter(int(grafias[g]['distancia']) for g in usadas)
    salvar_csv(RESUMO / 'distancias.csv', [dict(distancia=d, grafias=n, marcada='sim' if d >= limite else 'não')
                                           for d, n in sorted(distancias.items())])

    por_livro = collections.defaultdict(list)
    for t in trechos:
        por_livro[t['ano'], t['livro'], t['colecao']].append(t)
    salvar_csv(RESUMO / 'por_livro.csv', [
        dict(livro=livro, ano=ano, colecao=colecao, trechos=len(ts), alvos=sum(len(t['alvos']) for t in ts),
             grafias_distintas=len({a['antiga'].lower() for t in ts for a in t['alvos']}))
        for (ano, livro, colecao), ts in sorted(por_livro.items())])

    contagem = collections.Counter((i['qualidade'], i['grafia']) for i in imagens)
    salvar_csv(RESUMO / 'imagens.csv', [dict(qualidade=q, grafia=g, imagens=n) for (q, g), n in contagem.items()])

    # Casos em que uma das alternativas difere da sugestão só pelo acento
    so_acento = sum(any(sem_acento(a) == sem_acento(grafias[g]['sugestao'])
                        for a in grafias[g]['alternativas'].split(' | ')) for g in usadas)
    # Palavras com s longo que restaram na versão modernizada, por trecho
    residuais = [[p for p in LETRAS.findall(t['texto_moderno']) if 'ſ' in p] for t in trechos]
    quantidades = dict(
        paginas=texto['paginas'], paginas_usadas=texto['paginas_usadas'],
        paginas_outro_idioma=texto['paginas_outro_idioma'], paragrafos=texto['paragrafos'],
        palavras=det['palavras'], formas_distintas=det['formas_distintas'],
        fora_do_dicionario=det['fora_do_dicionario'], grafias_antigas=det['grafias_antigas'],
        ocorrencias_antigas=det['ocorrencias_antigas'], trechos_possiveis=sel['trechos_possiveis'],
        descartes_sem_contexto=sel['descartes'].get('sem_contexto', 0),
        descartes_caractere_ausente_na_fonte=sel['descartes'].get('caractere_ausente_na_fonte', 0),
        trechos=len(trechos), alvos=sel['alvos'], grafias_distintas=sel['grafias_distintas'], imagens=len(imagens),
        grafias_marcadas=sum(n for d, n in distancias.items() if d >= limite),
        grafias_com_alternativa=sum(bool(grafias[g]['alternativas']) for g in usadas),
        grafias_com_alternativa_so_no_acento=so_acento,
        trechos_modernizados_com_s_longo=sum(map(bool, residuais)),
        palavras_modernizadas_com_s_longo=sum(map(len, residuais)),
        palavras_modernizadas_iniciadas_por_s_longo=sum(p[0] == 'ſ' for r in residuais for p in r))
    salvar_csv(RESUMO / 'quantidades.csv', [dict(quantidade=k, valor=v) for k, v in quantidades.items()])
    print(f'resumo em {RESUMO}')
