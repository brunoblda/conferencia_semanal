import re

import pandas as pd

from project.errors.types.sanitize_error import SanitizeError
from project.services.utilities.utils import Utils
from project.use_cases.mapear.reserva.command.dicionarizar_reserva import (
    DicionarizarReserva,
)
from project.use_cases.mapear.reserva.linhas_reserva import ACAO, PO, linhas_reserva

PTRES = re.compile(r'-\s*(\d{6})$')
NATUREZA = re.compile(r'(?<![\d.])[34]\.\d\.\d{2}\.\d{2}\.\d{2}$')


class DicionarizarReservaPi(DicionarizarReserva):
    def __init__(self, utils: Utils):
        self.utils = utils

    def execute(self, pi_reserva_list: list) -> dict:
        dados = pd.concat(pi_reserva_list, ignore_index=True)
        resultado = {}
        acao = None
        ptres_acao = None
        ptres = None
        natureza = None

        def registrar_po(codigo, nome, codigo_ptres, valor, indice):
            if not codigo_ptres:
                raise SanitizeError(f'PTRES não localizado para {codigo}: {nome}')
            dados_po = acao['POs'].setdefault(
                codigo, {'posicao': (indice, 0), 'nome': nome, 'valor': 0, 'PTRES': {}}
            )
            dados_po['valor'] = round(dados_po['valor'] + valor, 2)
            dados_ptres = dados_po['PTRES'].setdefault(
                codigo_ptres, {'posicao': (indice, 0), 'valor': 0, 'naturezas': {}}
            )
            dados_ptres['valor'] = round(dados_ptres['valor'] + valor, 2)
            return dados_ptres

        for indice, descricao, valor_bruto in linhas_reserva(dados):
            match_acao = ACAO.match(descricao)
            if match_acao:
                acao = {'posicao': (indice, 0), 'POs': {}}
                resultado[match_acao.group()] = acao
                match_ptres = PTRES.search(descricao)
                ptres_acao = match_ptres.group(1) if match_ptres else None
                ptres = natureza = None
                continue
            if acao is None:
                continue

            if pd.isna(valor_bruto):
                raise SanitizeError(f'Valor não localizado na reserva: {descricao}')
            valor = self.utils.value_hygienization(valor_bruto)

            # A primeira linha após o código da ação traz sua descrição e total.
            if 'valor' not in acao:
                acao['valor'] = valor
                if ptres_acao:
                    ptres = registrar_po('PO 0000', descricao, ptres_acao, valor, indice)
                continue

            match_po = PO.match(descricao)
            if match_po:
                match_ptres = PTRES.search(descricao)
                codigo_ptres = match_ptres.group(1) if match_ptres else None
                nome = PTRES.sub('', descricao[match_po.end() :]).strip(' -')
                ptres = registrar_po(
                    f'PO {match_po.group(1)}', nome, codigo_ptres, valor, indice
                )
                natureza = None
                continue

            match_natureza = NATUREZA.search(descricao)
            if match_natureza:
                if ptres is None:
                    raise SanitizeError(f'Natureza sem PTRES: {descricao}')
                natureza = ptres['naturezas'].setdefault(
                    match_natureza.group(),
                    {'posicao': (indice, 0), 'valor': 0, 'itens': []},
                )
                natureza['valor'] = round(natureza['valor'] + valor, 2)
                continue

            if natureza is None:
                raise SanitizeError(
                    f'Item da reserva sem natureza de despesa: {descricao}'
                )
            natureza['itens'].append({
                'item': descricao,
                'posicao': (indice, 0),
                'valor': valor,
            })

        if not resultado or any(not acao['POs'] for acao in resultado.values()):
            raise SanitizeError(
                'Não foi possível identificar todas as ações e POs da reserva.'
            )
        return resultado
