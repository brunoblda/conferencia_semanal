import re
import unicodedata

from rapidfuzz import fuzz

from project.domain.interfaces.comparar.comparar_reservas import CompararReservas
from project.services.types.response_data_comparar_reservas import ResponseData
from project.services.utilities.utils import Utils
from project.use_cases.comparar.comparar_valores import CompararValores, pares


def normalizar_nome(nome):
    nome = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Z0-9]+', ' ', nome.upper()).strip()


def selecionar_pares(candidatos):
    """Cada registro pode participar de uma única correspondência."""
    encontrados = {}
    usados = set()
    for _, principal, secundario in sorted(candidatos, reverse=True):
        if principal not in encontrados and secundario not in usados:
            encontrados[principal] = secundario
            usados.add(secundario)
    return encontrados, usados


def parear_pos(pos_pi, reserva_seof):
    candidatos = []
    for indice, (codigo_po, po) in enumerate(pos_pi):
        nome_pi = normalizar_nome(po['nome'])
        for nome_seof in reserva_seof:
            match = re.match(r'^(PO\s+[A-Z0-9]{4})\s*-?\s*', nome_seof)
            if not match:
                continue
            codigo_seof = match.group(1)
            mesmo_codigo = codigo_po == codigo_seof
            if not mesmo_codigo and 'PO 0000' not in (codigo_po, codigo_seof):
                continue
            nome = normalizar_nome(nome_seof[match.end() :])
            razao = fuzz.ratio(nome_pi, nome)
            similaridade = max(razao, fuzz.token_set_ratio(nome_pi, nome))
            if similaridade >= (70 if mesmo_codigo else 90):
                candidatos.append((
                    (mesmo_codigo, similaridade, razao),
                    indice,
                    nome_seof,
                ))
    return selecionar_pares(candidatos)


def agrupar_naturezas_po(po):
    grupos = {}
    for ptres in po.get('PTRES', {}).values():
        for codigo, natureza in ptres['naturezas'].items():
            grupo = grupos.setdefault(
                codigo[:3], {'valor': 0, 'itens': [], 'codigos': set()}
            )
            grupo['valor'] = round(grupo['valor'] + natureza['valor'], 2)
            grupo['itens'].extend(natureza['itens'])
            grupo['codigos'].add(codigo)
    return grupos


def agrupar_itens(itens):
    resultado = {}
    for item in itens:
        nome = normalizar_nome(item['item'])
        dados = resultado.setdefault(nome, {'item': item['item'], 'valor': 0})
        dados['valor'] = round(dados['valor'] + item['valor'], 2)
    return resultado


def comparar_itens(relatorio, ptres, itens_pi, itens_seof):
    principal = agrupar_itens(itens_pi)
    secundario = agrupar_itens(itens_seof)
    candidatos = []
    for nome_pi in principal:
        for nome_seof in secundario:
            numeros_pi = re.findall(r'\d+', nome_pi)
            numeros_seof = re.findall(r'\d+', nome_seof)
            if numeros_pi and numeros_seof and numeros_pi != numeros_seof:
                continue
            razao = fuzz.ratio(nome_pi, nome_seof)
            similaridade = razao
            if min(len(nome_pi.split()), len(nome_seof.split())) >= 3:
                similaridade = max(razao, fuzz.token_set_ratio(nome_pi, nome_seof))
            elif {nome_pi, nome_seof} == {'RESERVA', 'RESERVA TECNICA'}:
                similaridade = 75
            if similaridade >= 75:
                candidatos.append((
                    (nome_pi == nome_seof, similaridade, razao),
                    nome_pi,
                    nome_seof,
                ))
    pares_itens, usados = selecionar_pares(candidatos)

    for nome, dados in principal.items():
        outro = secundario.get(pares_itens.get(nome), {})
        if dados['valor'] or outro.get('valor'):
            relatorio.adicionar(
                ptres, dados['item'][:25], dados['valor'], outro.get('valor')
            )
    for nome, dados in secundario.items():
        if nome not in usados and dados['valor']:
            relatorio.adicionar(ptres, dados['item'][:25], None, dados['valor'])


class CompararReservaPiSeof(CompararReservas):
    def __init__(self, utils: Utils):
        self.utils = utils
        self.status = 'sem erro'

    def get_status(self) -> str:
        return self.status

    def update_status(self, status: str) -> None:
        self.status = status

    def execute(self, reserva_principal: dict, reserva_secundaria: dict) -> ResponseData:
        pos_pi = [
            (codigo, po)
            for acao in reserva_principal.values()
            for codigo, po in acao['POs'].items()
        ]
        correspondencias, usados = parear_pos(pos_pi, reserva_secundaria)
        relatorio = CompararValores(self.utils, 'SEOF', reserva=True)

        for indice, (_, po) in enumerate(pos_pi):
            ptres = next(iter(po['PTRES']))
            outro_po = reserva_secundaria.get(correspondencias.get(indice), {})
            relatorio.adicionar(ptres, '', po['valor'], outro_po.get('valor'))
            if not outro_po:
                continue

            grupos_pi = agrupar_naturezas_po(po)
            grupos_seof = {
                codigo: dados
                for codigo, dados in outro_po.items()
                if re.fullmatch(r'\d\.\d', codigo)
            }
            for codigo, dados_pi, dados_seof in pares(grupos_pi, grupos_seof):
                codigos = dados_pi.get('codigos', set())
                nome = next(iter(codigos)) if len(codigos) == 1 else codigo
                # Uma categoria vazia no SEOF equivale a ausência de dotação.
                if dados_pi.get('valor') or dados_seof.get('valor'):
                    relatorio.adicionar(
                        ptres, nome, dados_pi.get('valor'), dados_seof.get('valor')
                    )
                comparar_itens(
                    relatorio,
                    ptres,
                    dados_pi.get('itens', []),
                    dados_seof.get('itens', []),
                )

        for nome, po in reserva_secundaria.items():
            if nome not in usados and po['valor']:
                relatorio.adicionar('', nome[:25], None, po['valor'])

        self.update_status(relatorio.status)
        return relatorio.resultado()
