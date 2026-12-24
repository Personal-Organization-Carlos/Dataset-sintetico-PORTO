"""Gera a base sintética a partir do PORTO.

    python executar.py tudo         todas as etapas, em ordem
    python executar.py <etapa>      uma etapa só

Etapas:
    baixar        PORTO, dicionários e fonte                  -> dados/
    texto         extrai as transcrições                      -> saida/intermediario/
    detectar      acha grafias antigas e sugere a moderna     -> saida/intermediario/
    selecionar    recorta e escolhe os trechos                -> saida/intermediario/
    planilha      palavras e sugestões, para consulta         -> saida/palavras_selecionadas.xlsx
    imagens       imagens com e sem desfoque                  -> saida/dataset/
    resumo        contagens de cada etapa e da base           -> saida/resumo/

Os ajustes ficam em config.yaml.
"""
import importlib, sys

ETAPAS = {'baixar': 'baixar', 'texto': 'extrair_texto', 'detectar': 'detectar', 'selecionar': 'selecionar',
          'planilha': 'planilha', 'imagens': 'gerar_imagens', 'resumo': 'resumo'}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 2 or sys.argv[1] not in (*ETAPAS, 'tudo'):
        raise SystemExit(__doc__)
    for etapa in ETAPAS if sys.argv[1] == 'tudo' else [sys.argv[1]]:
        print(f'== {etapa}', flush=True)
        importlib.import_module(f'src.{ETAPAS[etapa]}').executar()


if __name__ == '__main__':
    main()
