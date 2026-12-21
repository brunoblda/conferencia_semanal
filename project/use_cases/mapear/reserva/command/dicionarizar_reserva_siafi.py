import re

import pandas as pd

from project.errors.types.sanitize_error import SanitizeError
from project.services.utilities.utils import Utils
from project.use_cases.mapear.grupos_siafi import grupos_siafi
from project.use_cases.mapear.reserva.command.dicionarizar_reserva import (
    DicionarizarReserva,
)


class DicionarizarReservaSiafi(DicionarizarReserva):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, siafi_credito_disponivel_sem_fonte_list: list) -> dict:
        dados = pd.concat(siafi_credito_disponivel_sem_fonte_list, ignore_index=True)
        resultado = {}

        for grupo in grupos_siafi(dados):
            if grupo['pi'] != '-8':
                continue
            codigo_ptres = grupo['ptres']
            if not codigo_ptres or not re.fullmatch(r'\d{6}', codigo_ptres):
                raise SanitizeError('PTRES não localizado para o PI -8.')
            ptres = resultado.setdefault(
                codigo_ptres,
                {'posicao': (grupo['indice'], 0), 'valor': 0, 'naturezas': {}},
            )
            ptres['valor'] = round(
                ptres['valor']
                + self.utils.value_hygienization(dados.iat[grupo['total'], 3]),
                2,
            )
            for indice in grupo['elementos']:
                codigo = dados.iat[indice, 2]
                natureza = ptres['naturezas'].setdefault(
                    codigo, {'posicao': (indice, 2), 'valor': 0}
                )
                natureza['valor'] = round(
                    natureza['valor']
                    + self.utils.value_hygienization(dados.iat[indice, 3]),
                    2,
                )

        if not resultado:
            raise SanitizeError('Nenhuma reserva (PI -8) encontrada no SIAFI.')
        return resultado
