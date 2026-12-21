from project.infra.pegar_dados_processados.extrair_pdf import extrair_tabelas_siafi
from project.use_cases.interfaces.pegar_dados_processados.ler_dados import LerDados


class LerDadosReservaSiafi(LerDados):
    def execute(self, output_path):
        return extrair_tabelas_siafi(output_path)
