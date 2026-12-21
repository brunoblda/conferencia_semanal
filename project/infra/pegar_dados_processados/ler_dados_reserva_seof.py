from project.infra.pegar_dados_processados.extrair_pdf import extrair_linhas_pdf
from project.use_cases.interfaces.pegar_dados_processados.ler_dados import LerDados


class LerDadosReservaSeof(LerDados):
    def execute(self, output_path):
        return extrair_linhas_pdf(output_path)
