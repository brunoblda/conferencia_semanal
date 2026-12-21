from project.domain.interfaces.comparar.comparar_reservas import CompararReservas
from project.services.types.response_data_comparar_reservas import ResponseData
from project.services.utilities.utils import Utils
from project.use_cases.comparar.comparar_valores import CompararValores, pares
from project.use_cases.mapear.indices_plano_interno import codigo_elemento


class CompararReservaPiSiafi(CompararReservas):
    def __init__(self, utils: Utils):
        self.utils = utils
        self.status = 'sem erro'

    def get_status(self) -> str:
        return self.status

    def update_status(self, status: str) -> None:
        self.status = status

    def execute(self, reserva_principal: dict, reserva_secundaria: dict) -> ResponseData:
        por_ptres = {}
        for acao in reserva_principal.values():
            for po in acao['POs'].values():
                for codigo, dados_ptres in po['PTRES'].items():
                    ptres = por_ptres.setdefault(codigo, {'valor': 0, 'naturezas': {}})
                    ptres['valor'] = round(ptres['valor'] + dados_ptres['valor'], 2)
                    for natureza, dados in dados_ptres['naturezas'].items():
                        codigo_natureza = natureza.replace('.', '')[:6]
                        valores = ptres['naturezas'].setdefault(
                            codigo_natureza, {'valor': 0}
                        )
                        valores['valor'] = round(valores['valor'] + dados['valor'], 2)

        relatorio = CompararValores(self.utils, 'SIAFI', reserva=True)
        for codigo, pi, siafi in pares(por_ptres, reserva_secundaria):
            relatorio.adicionar(codigo, '', pi.get('valor'), siafi.get('valor'))
            for natureza, dados_pi, dados_siafi in pares(
                pi.get('naturezas', {}), siafi.get('naturezas', {})
            ):
                relatorio.adicionar(
                    codigo,
                    codigo_elemento(natureza) + '.00',
                    dados_pi.get('valor'),
                    dados_siafi.get('valor'),
                )

        self.update_status(relatorio.status)
        return relatorio.resultado()
