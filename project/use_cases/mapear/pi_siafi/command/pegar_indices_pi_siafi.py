import pandas as pd

from project.domain.interfaces.mapear.command.pegar_indices import PegarIndices
from project.services.utilities.utils import Utils
from project.use_cases.mapear.grupos_siafi import grupos_siafi


class PegarIndicesPiSiafi(PegarIndices):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, plano_interno: list) -> dict:
        dados = pd.concat(plano_interno, ignore_index=True)
        return {
            grupo['indice']: {
                'column': 1,
                'totais': [
                    {
                        grupo['total']: {
                            'column': 2,
                            'elementos de despesa': [
                                {indice: {'column': 2}} for indice in grupo['elementos']
                            ],
                        }
                    }
                ],
            }
            for grupo in grupos_siafi(dados)
        }
