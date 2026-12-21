from project.domain.interfaces.mapear.command.dicionarizar_indices import (
    DicionarizarIndices,
)
from project.services.utilities.utils import Utils
from project.use_cases.mapear.indices_plano_interno import dicionarizar_indices


class DicionarizarIndicesPiSeof(DicionarizarIndices):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, dict_indices: dict, plano_interno: list) -> dict:
        return dicionarizar_indices(dict_indices, plano_interno, self.utils, seof=True)
