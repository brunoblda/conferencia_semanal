from project.domain.interfaces.mapear.command.pegar_indices import PegarIndices
from project.services.utilities.utils import Utils
from project.use_cases.mapear.indices_plano_interno import (
    ELEMENTO_SEOF,
    LIMITE_SEOF,
    pegar_indices,
)


class PegarIndicesPiSeof(PegarIndices):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, plano_interno: list) -> dict:
        return pegar_indices(plano_interno, ELEMENTO_SEOF, LIMITE_SEOF)
