from project.domain.interfaces.comparar.comparar_pis import CompararPis
from project.services.types.response_data_comparar_pis import ResponseData
from project.services.utilities.utils import Utils
from project.use_cases.comparar.comparar_valores import comparar_planos


class CompararPiSiafi(CompararPis):
    def __init__(self, utils: Utils):
        self.utils = utils
        self.status = 'sem erro'

    def get_status(self) -> str:
        return self.status

    def update_status(self, status: str) -> None:
        self.status = status

    def execute(self, pi_principal: dict, pi_secundario: dict) -> ResponseData:
        resultado = comparar_planos(
            pi_principal, pi_secundario, self.utils, 'SIAFI', desdobramentos=False
        )
        self.update_status(resultado['status'])
        return resultado
