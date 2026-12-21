import re

import pandas as pd

from project.errors.types.sanitize_error import SanitizeError

CODIGO_PI = re.compile(
    r'^(\d{1,2}-?[A-Z][A-Z0-9]*(?:[- ][A-Z0-9]+)*|'
    r'[A-Z]{2,}[A-Z0-9]*(?:-[A-Z0-9]+)+)(?=\s+-\s+|$)'
)
ELEMENTO_PI = re.compile(r'(?<![\d.])([34]\.\d\.\d{2}\.\d{2})\.\d{2}(?![\d.])')
ELEMENTO_SEOF = re.compile(r'^([34]\d{5})(?=\s|-|$)')
DESDOBRAMENTO = re.compile(r'^\d{2}\.\d{2}\.\d{2}(?![\d.])')
LIMITE_PI = re.compile(
    r'^(?:\d{2}\.\d{3}\.\d{4}\.[A-Z0-9]{4}\.\d{4}|PO\s+[A-Z0-9]{4}\b)'
)
LIMITE_SEOF = re.compile(r'^\d{6}\s*-')
SUBTOTAL = re.compile(
    r'^(?:Pessoal e Encargos Sociais|Outras Despesas Correntes|Investimentos)'
    r'(?:\s+[34]\.\d\.\d{2}\.\d{2}\.\d{2})?$',
    re.IGNORECASE,
)


def codigo_elemento(codigo):
    """Converte a natureza de seis dígitos para a representação usada no PI."""
    return f'{codigo[0]}.{codigo[1]}.{codigo[2:4]}.{codigo[4:6]}'


def pegar_indices(plano_interno, pattern_elemento, pattern_limite):
    dados = pd.concat(plano_interno, ignore_index=True)
    indices = {}
    pi_atual = None
    elemento_atual = None

    for indice, (descricao, valor) in enumerate(
        dados.itertuples(index=False, name=None)
    ):
        if pattern_limite.match(descricao) and not pattern_elemento.match(descricao):
            pi_atual = elemento_atual = None
            continue
        if pd.isna(valor):
            continue
        if SUBTOTAL.fullmatch(descricao):
            elemento_atual = None
            continue

        if CODIGO_PI.match(descricao):
            pi_atual = {'column': 0, 'elementos de despesa': []}
            indices[indice] = pi_atual
            elemento_atual = None
        elif pi_atual is not None and DESDOBRAMENTO.match(descricao):
            if elemento_atual is None:
                raise SanitizeError(
                    f'Desdobramento sem elemento de despesa: {descricao}'
                )
            elemento_atual['desdobramentos de elemento de despesa'].append({
                indice: {'column': 0}
            })
        elif pi_atual is not None and pattern_elemento.search(descricao):
            elemento_atual = {'column': 0, 'desdobramentos de elemento de despesa': []}
            pi_atual['elementos de despesa'].append({indice: elemento_atual})

    if not indices:
        raise SanitizeError('Nenhum código de plano interno encontrado.')
    return indices


def dicionarizar_indices(indices, plano_interno, utils, seof=False):
    dados = pd.concat(plano_interno, ignore_index=True)
    resultado = {}
    pattern_elemento = ELEMENTO_SEOF if seof else ELEMENTO_PI

    for indice_pi, info_pi in indices.items():
        codigo_pi = CODIGO_PI.match(dados.iat[indice_pi, 0]).group(1)
        pi = resultado.setdefault(
            codigo_pi, {'indice': indice_pi, 'valor': 0, 'elementos de despesa': {}}
        )
        pi['valor'] = round(
            pi['valor'] + utils.value_hygienization(dados.iat[indice_pi, 1]), 2
        )

        for item in info_pi['elementos de despesa']:
            indice_elemento, info_elemento = next(iter(item.items()))
            codigo = pattern_elemento.search(dados.iat[indice_elemento, 0]).group(1)
            if seof:
                codigo = codigo_elemento(codigo)
            elemento = pi['elementos de despesa'].setdefault(
                codigo,
                {'indice': indice_elemento, 'valor': 0, 'desdobramentos de despesa': {}},
            )
            elemento['valor'] = round(
                elemento['valor']
                + utils.value_hygienization(dados.iat[indice_elemento, 1]),
                2,
            )

            for item_desdobramento in info_elemento[
                'desdobramentos de elemento de despesa'
            ]:
                indice = next(iter(item_desdobramento))
                codigo = DESDOBRAMENTO.match(dados.iat[indice, 0]).group()
                desdobramento = elemento['desdobramentos de despesa'].setdefault(
                    codigo, {'indice': [] if seof else indice, 'valor': 0}
                )
                if seof:
                    desdobramento['indice'].append(indice)
                desdobramento['valor'] = round(
                    desdobramento['valor']
                    + utils.value_hygienization(dados.iat[indice, 1]),
                    2,
                )
    return resultado
