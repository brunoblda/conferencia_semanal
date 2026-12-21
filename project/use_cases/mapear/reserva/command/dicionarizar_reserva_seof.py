import re

import pandas as pd

from project.errors.types.sanitize_error import SanitizeError
from project.services.utilities.utils import Utils
from project.use_cases.mapear.reserva.command.dicionarizar_reserva import (
    DicionarizarReserva,
)
from project.use_cases.mapear.reserva.linhas_reserva import PO, linhas_reserva

NATUREZA = re.compile(r'(?<![\d.])[34]\.\d\.\d{2}\.\d{2}\.\d{1,2}$')


class DicionarizarReservaSeof(DicionarizarReserva):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, seof_plano_interno_reserva_list: list) -> dict:
        dados = pd.concat(seof_plano_interno_reserva_list, ignore_index=True)
        resultado = {}
        po_atual = None
        anterior = None

        for indice, descricao, valor_bruto in linhas_reserva(dados):
            if pd.isna(valor_bruto):
                continue

            valor = self.utils.value_hygienization(valor_bruto)
            if descricao.casefold() == 'despesas correntes':
                if anterior is None:
                    raise SanitizeError('PO da reserva SEOF não localizado.')
                indice_po, nome, valor_po = anterior
                if not PO.match(nome):
                    nome = 'PO 0000 - ' + nome
                po_atual = resultado.setdefault(
                    nome,
                    {
                        'posicao': (indice_po, 0),
                        'valor': 0,
                        '3.1': {'itens': [], 'valor': 0},
                        '3.3': {'itens': [], 'valor': 0},
                        '4.4': {'itens': [], 'valor': 0},
                    },
                )
                po_atual['valor'] = round(po_atual['valor'] + valor_po, 2)
            elif match := NATUREZA.search(descricao):
                if po_atual is None:
                    raise SanitizeError(f'Item da reserva SEOF sem PO: {descricao}')
                codigo = match.group()[:3]
                natureza = po_atual.setdefault(codigo, {'itens': [], 'valor': 0})
                natureza['itens'].append({
                    'item': descricao[: match.start()].strip(),
                    'posicao': (indice, 0),
                    'valor': valor,
                })
                natureza['valor'] = round(natureza['valor'] + valor, 2)

            anterior = [indice, descricao, valor]

        if not resultado:
            raise SanitizeError('Nenhum PO encontrado na reserva SEOF.')
        return resultado
