"""Etapa 6: gera as imagens de cada trecho e o arquivo metadados.csv.

Cada trecho vira imagens da grafia antiga e da modernizada, legíveis e com cada desfoque do config.yaml.
As duas grafias usam as mesmas quebras de linha e o mesmo tamanho de imagem; só as palavras trocadas mudam.
"""
import json, shutil

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .comum import DADOS, DATASET, INTERMEDIARIO, config, ler_json, salvar_csv, salvar_json


def quebrar_linhas(antigo, moderno, maximo):
    """Quebra os dois textos nas mesmas posições, sem passar de `maximo` caracteres em nenhum deles."""
    pares = list(zip(antigo.split(' '), moderno.split(' '), strict=True))
    linhas = [[pares[0]]]
    for par in pares[1:]:
        candidata = linhas[-1] + [par]
        if max(len(' '.join(p[v] for p in candidata)) for v in (0, 1)) > maximo:
            linhas.append([par])
        else:
            linhas[-1] = candidata
    return [[' '.join(p[v] for p in l) for l in linhas] for v in (0, 1)]


def executar():
    cfg = config()
    ic = cfg['imagens']
    fonte = ImageFont.truetype(str(DADOS / 'fonte' / cfg['fonte']['arquivo']), ic['tamanho_fonte_px'])
    ascendente, descendente = fonte.getmetrics()
    altura_linha, margem = ascendente + descendente + ic['entrelinha_px'], ic['margem_px']
    qualidades = [('legivel', 0)] + [(f'borrada_{r}', r) for r in ic['desfoques']]

    if DATASET.exists():                        # gerado por esta etapa; refeito por inteiro
        shutil.rmtree(DATASET)
    registros = []
    for t in ler_json(INTERMEDIARIO / 'trechos.json'):
        antigas, modernas = quebrar_linhas(t['texto_antigo'], t['texto_moderno'], ic['max_caracteres_por_linha'])
        largura = int(max(fonte.getlength(l) for l in antigas + modernas)) + 1 + 2 * margem
        altura = altura_linha * len(antigas) - ic['entrelinha_px'] + 2 * margem
        for grafia, linhas in (('antiga', antigas), ('modernizada', modernas)):
            limpa = Image.new('L', (largura, altura), 255)
            desenho = ImageDraw.Draw(limpa)
            for n, linha in enumerate(linhas):
                desenho.text((margem, margem + ascendente + n * altura_linha), linha, fill=0, font=fonte, anchor='ls')
            for qualidade, raio in qualidades:
                caminho = f"imagens/{grafia}/{qualidade}/{t['id']}.png"
                (DATASET / caminho).parent.mkdir(parents=True, exist_ok=True)
                (limpa.filter(ImageFilter.GaussianBlur(raio)) if raio else limpa).save(DATASET / caminho)
                registros.append(dict(imagem=caminho, id=t['id'], livro=t['livro'], ano=t['ano'], colecao=t['colecao'],
                                      pagina=t['pagina'], grafia=grafia, qualidade=qualidade, desfoque=raio,
                                      texto='\n'.join(linhas), alvos=json.dumps(t['alvos'], ensure_ascii=False)))
    salvar_csv(DATASET / 'metadados.csv', registros)
    salvar_json(DATASET / 'parametros.json', cfg)
    print(f'{len(registros)} imagens em {DATASET}')
