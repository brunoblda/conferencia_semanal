import pandas as pd

from project.domain.interfaces.mapear.command.dicionarizar_indices import (
    DicionarizarIndices,
)
from project.errors.types.sanitize_error import SanitizeError
from project.services.utilities.utils import Utils
from project.use_cases.mapear.indices_plano_interno import codigo_elemento


class DicionarizarIndicesPiSiafi(DicionarizarIndices):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, dict_indices: dict, plano_interno: list) -> dict:
        dados = pd.concat(plano_interno, ignore_index=True)
        resultado = {}

        for indice, grupo in dict_indices.items():
            codigo_pi = dados.iat[indice, 1]
            if codigo_pi == '-8':
                continue

            total, info_total = next(iter(grupo['totais'][0].items()))
            pi = resultado.setdefault(
                codigo_pi,
                {
                    'indice plano interno': indice,
                    'indice total': total,
                    'valor': 0,
                    'elementos de despesa': {},
                },
            )
            pi['valor'] = round(
                pi['valor'] + self.utils.value_hygienization(dados.iat[total, 3]), 2
            )

            for item in info_total['elementos de despesa']:
                indice_elemento = next(iter(item))
                codigo = codigo_elemento(dados.iat[indice_elemento, 2])
                elemento = pi['elementos de despesa'].setdefault(
                    codigo, {'indice': indice_elemento, 'valor': 0}
                )
                elemento['valor'] = round(
                    elemento['valor']
                    + self.utils.value_hygienization(dados.iat[indice_elemento, 3]),
                    2,
                )

        if not resultado:
            raise SanitizeError('Nenhum plano interno encontrado no SIAFI.')
        return resultado
