class CompararValores:
    """Monta as linhas de divergência e acompanha o status da conferência."""

    def __init__(self, utils, fonte, reserva=False):
        self.utils = utils
        self.status = 'sem erro'
        self.largura_codigo = 7 if reserva else 15
        self.largura_item = 25 if reserva else 17
        codigo = 'PTRES' if reserva else 'PLANO INTERNO'
        valor = 'RESERVA' if reserva else 'VALOR'
        colunas = (
            codigo,
            'ELEMENTO - ITEM',
            f'{valor} PI',
            f'{valor} {fonte}',
            f'DIF.: PI - {fonte}',
        )
        larguras = (self.largura_codigo, self.largura_item, 15, 15, 17)
        self.response = (
            '|'
            + '|'.join(
                f'{coluna:^{largura}}' for coluna, largura in zip(colunas, larguras)
            )
            + '|\n'
        )
        self.response += '|' + '|'.join('-' * largura for largura in larguras) + '|\n'

    def adicionar(self, codigo, item, valor_pi, valor_secundario):
        if valor_pi == valor_secundario:
            return

        valor_pi_texto = '' if valor_pi is None else f'{valor_pi:,.2f}'
        valor_secundario_texto = (
            '' if valor_secundario is None else f'{valor_secundario:,.2f}'
        )
        if valor_pi is None or valor_secundario is None:
            diferenca = 'Não encontrado'
            if valor_pi or valor_secundario:
                self.status = 'com erro'
        else:
            diferenca = f'{valor_pi - valor_secundario:,.2f}'
            self.status = 'com erro'

        valores = self.utils.replace_commas_and_dots(
            f'{valor_pi_texto:^15}|{valor_secundario_texto:^15}|{diferenca:^17}|\n'
        )
        self.response += (
            f'|{codigo:^{self.largura_codigo}}|{item:^{self.largura_item}}|' + valores
        )

    def resultado(self):
        return {'response': self.response, 'status': self.status}


def pares(principal, secundario):
    """Percorre as chaves de ambas as fontes na ordem dos relatórios."""
    for chave in dict.fromkeys((*principal, *secundario)):
        yield chave, principal.get(chave, {}), secundario.get(chave, {})


def comparar_planos(principal, secundario, utils, fonte, desdobramentos=False):
    relatorio = CompararValores(utils, fonte)
    for codigo, pi, outro_pi in pares(principal, secundario):
        relatorio.adicionar(codigo, '', pi.get('valor'), outro_pi.get('valor'))
        for elemento, dados, outros_dados in pares(
            pi.get('elementos de despesa', {}), outro_pi.get('elementos de despesa', {})
        ):
            relatorio.adicionar(
                codigo, elemento, dados.get('valor'), outros_dados.get('valor')
            )
            if desdobramentos:
                for item, valores, outros_valores in pares(
                    dados.get('desdobramentos de despesa', {}),
                    outros_dados.get('desdobramentos de despesa', {}),
                ):
                    relatorio.adicionar(
                        codigo,
                        elemento + item[2:],
                        valores.get('valor'),
                        outros_valores.get('valor'),
                    )
    return relatorio.resultado()
