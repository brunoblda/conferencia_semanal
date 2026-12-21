import re
from pathlib import Path

import pandas as pd
import pdfplumber
from pdfplumber.utils import extract_text

from project.errors.types.sanitize_error import SanitizeError

_TRACOS = str.maketrans('\u00ad\u2010\u2011\u2013\u2014\u2212', '------')
_VALOR = re.compile(r'-?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}|-')


def normalizar_texto(texto):
    return ' '.join((texto or '').translate(_TRACOS).split())


def validar_camada_texto(caminho, pagina):
    if not any(char['text'].strip() for char in pagina.chars):
        raise SanitizeError(
            f'{Path(caminho).name}, página {pagina.page_number}: PDF sem texto.\n'
            'Exporte o relatório diretamente em PDF.'
        )


def extrair_linhas_pdf(caminho):
    """Extrai descrição e valor de cada linha dos relatórios PI e SEOF."""
    paginas = []
    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            validar_camada_texto(caminho, pagina)
            cabecalho = next(
                (
                    palavra
                    for palavra in pagina.extract_words()
                    if palavra['text'] == 'Plano'
                    and palavra['x0'] > pagina.width * 0.6
                    and palavra['top'] < pagina.height / 2
                ),
                None,
            )
            if cabecalho is None:
                raise SanitizeError(
                    f'Coluna Plano Interno ausente na página {pagina.page_number}.'
                )

            # A divisória da coluna monetária é mais estável que a posição das
            # palavras; o tamanho dos números e das descrições varia a cada mês.
            divisorias = [
                borda['x0']
                for borda in pagina.vertical_edges
                if 0 < cabecalho['x0'] - borda['x0'] < pagina.width * 0.15
            ]
            limite = max(divisorias, default=None)
            if limite is None:
                raise SanitizeError(
                    f'Coluna de valores não localizada na página {pagina.page_number}.'
                )

            linhas = []
            for linha in pagina.extract_text_lines(return_chars=True):
                if linha['top'] <= cabecalho['bottom']:
                    continue
                if re.match(r'^(?:\d{2}/\d{2}/\d{4}|\d{2}:\d{2})\b', linha['text']):
                    continue

                descricao = normalizar_texto(
                    extract_text(
                        [c for c in linha['chars'] if c['x0'] < limite],
                        x_tolerance=1,
                    )
                )
                valor = normalizar_texto(
                    extract_text([c for c in linha['chars'] if c['x0'] >= limite])
                )
                if (
                    descricao
                    in {
                        'ATIVIDADE/PROJETO/ PLANO INTERNO da',
                        'ATIVIDADE/PROJETO/ PLANO INTERNO',
                        'Natureza',
                        'da',
                        'Despesa',
                    }
                    or valor == 'Interno'
                ):
                    continue

                valor = valor.replace(' ', '')
                if valor and not _VALOR.fullmatch(valor):
                    raise SanitizeError(
                        f'Valor inválido na página {pagina.page_number}: {linha["text"]}'
                    )
                if descricao or valor:
                    linhas.append((descricao, valor or None))

            paginas.append(pd.DataFrame(linhas, columns=[0, 1]))

    if not any(pagina[1].notna().any() for pagina in paginas):
        raise SanitizeError('Nenhum valor encontrado no relatório.')
    return paginas


def extrair_tabelas_siafi(caminho):
    """Extrai as quatro colunas do SIAFI pelas células da tabela, inclusive mescladas."""
    paginas = []
    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            validar_camada_texto(caminho, pagina)
            linhas = []
            encontrou_cabecalho = False
            for tabela in pagina.extract_tables():
                coluna_ptres = None
                for linha in tabela:
                    celulas = [normalizar_texto(celula) for celula in linha]
                    if 'PTRES' in celulas and 'PI' in celulas:
                        coluna_ptres = celulas.index('PTRES')
                        encontrou_cabecalho = True
                        continue
                    if coluna_ptres is None:
                        continue
                    campos = celulas[coluna_ptres : coluna_ptres + 4]
                    if len(campos) != 4:
                        raise SanitizeError(
                            f'Colunas do SIAFI ausentes na página {pagina.page_number}.'
                        )
                    ptres, pi, natureza, valor = campos
                    valor = valor.replace(' ', '')
                    if _VALOR.fullmatch(valor):
                        linhas.append((ptres, pi, natureza, valor))
                    elif pi or ptres or natureza:
                        raise SanitizeError(
                            f'Valor inválido no SIAFI (página {pagina.page_number}): '
                            f'{campos}'
                        )
            if not encontrou_cabecalho:
                raise SanitizeError(
                    f'Tabela do SIAFI não localizada na página {pagina.page_number}.'
                )
            paginas.append(pd.DataFrame(linhas, columns=[0, 1, 2, 3]))

    if not any(not pagina.empty for pagina in paginas):
        raise SanitizeError('Nenhum valor encontrado no relatório do SIAFI.')
    return paginas
