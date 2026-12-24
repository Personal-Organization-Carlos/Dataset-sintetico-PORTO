"""Etapa 5: planilha de consulta com as palavras selecionadas e a correção sugerida.

Serve só para visualização: editar a planilha não muda a base. As palavras cuja distância até a sugestão
atinge config.planilha.distancia_para_marcar recebem "SIM" na coluna "marcada" e aparecem primeiro.
"""
import collections

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .comum import INTERMEDIARIO, SAIDA, config, ler_csv, ler_json

COLUNAS = [('marcada', 10), ('palavra', 22), ('sugestao', 22), ('distancia', 11), ('alternativas', 34), ('regras', 34),
           ('vezes_na_base', 15), ('livros', 22), ('exemplo', 80)]


def executar():
    limite = config()['planilha']['distancia_para_marcar']
    grafias = {g['antiga']: g for g in ler_csv(INTERMEDIARIO / 'grafias_antigas.csv')}
    usos = collections.defaultdict(list)
    for t in ler_json(INTERMEDIARIO / 'trechos.json'):
        for a in t['alvos']:
            usos[a['antiga'].lower()].append(t)

    linhas = []
    for palavra, ts in usos.items():
        g, d = grafias[palavra], int(grafias[palavra]['distancia'])
        linhas.append(('SIM' if d >= limite else '', palavra, g['sugestao'], d, g['alternativas'], g['regras'],
                       len(ts), ', '.join(sorted({t['livro'] for t in ts})), ts[0]['texto_antigo']))
    linhas.sort(key=lambda l: (l[0] == '', -l[3], l[1]))

    wb = Workbook()
    aba = wb.active
    aba.title = 'palavras'
    aba.append([nome for nome, _ in COLUNAS])
    for l in linhas:
        aba.append(l)
    for celula in aba[1]:
        celula.font = Font(bold=True, color='FFFFFF')
        celula.fill = PatternFill('solid', fgColor='44546A')
        celula.alignment = Alignment(horizontal='center')
    destaque = PatternFill('solid', fgColor='FFE699')
    for linha in aba.iter_rows(min_row=2):
        if linha[0].value:
            for celula in linha:
                celula.fill = destaque
    for i, (_, largura) in enumerate(COLUNAS, 1):
        aba.column_dimensions[get_column_letter(i)].width = largura
    aba.freeze_panes = 'D2'
    aba.auto_filter.ref = aba.dimensions
    wb.save(SAIDA / 'palavras_selecionadas.xlsx')
    print(f"{len(linhas)} palavras, {sum(bool(l[0]) for l in linhas)} marcadas (distância >= {limite})")
