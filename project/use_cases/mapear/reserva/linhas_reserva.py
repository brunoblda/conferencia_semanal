import re

import pandas as pd

ACAO = re.compile(r'^\d{2}\.\d{3}\.\d{4}\.[A-Z0-9]{4}\.\d{4}')
PO = re.compile(r'^PO\s+([A-Z0-9]{4})(?=\s|-|$)')


def linhas_reserva(dados):
    """Junta descrições que continuam na linha ou página seguinte."""
    linhas = []
    for indice, (descricao, valor) in enumerate(
        dados.itertuples(index=False, name=None)
    ):
        if pd.isna(valor) and not ACAO.match(descricao) and linhas:
            linhas[-1][1] += ' ' + descricao
        else:
            linhas.append([indice, descricao, valor])
    return linhas
