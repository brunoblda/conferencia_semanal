import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

import pandas as pd
from fpdf import FPDF

from project.errors.types.sanitize_error import SanitizeError
from project.infra.pegar_dados_processados.ler_dados_pi import LerDadosPi
from project.infra.pegar_dados_processados.ler_dados_reserva_pi import LerDadosReservaPi
from project.infra.pegar_dados_processados.ler_dados_reserva_seof import (
    LerDadosReservaSeof,
)
from project.infra.pegar_dados_processados.ler_dados_reserva_siafi import (
    LerDadosReservaSiafi,
)
from project.infra.pegar_dados_processados.ler_dados_seof import LerDadosSeof
from project.infra.pegar_dados_processados.ler_dados_siafi import LerDadosSiafi
from project.services.utilities.utils import Utils
from project.UI.controller_app import ControllerApp
from project.use_cases.comparar.comparar_pi_siafi import CompararPiSiafi
from project.use_cases.comparar.comparar_reserva_pi_seof import parear_pos
from project.use_cases.mapear.mapear_pi import MapearPi
from project.use_cases.mapear.pi.command.dicionarizar_indices_pi import (
    DicionarizarIndicesPi,
)
from project.use_cases.mapear.pi.command.pegar_indices_pi import PegarIndicesPi
from project.use_cases.mapear.pi_seof.command.dicionarizar_indices_pi_seof import (
    DicionarizarIndicesPiSeof,
)
from project.use_cases.mapear.pi_seof.command.pegar_indices_pi_seof import (
    PegarIndicesPiSeof,
)
from project.use_cases.mapear.pi_siafi.command.dicionarizar_indices_pi_siafi import (
    DicionarizarIndicesPiSiafi,
)
from project.use_cases.mapear.pi_siafi.command.pegar_indices_pi_siafi import (
    PegarIndicesPiSiafi,
)
from project.use_cases.mapear.reserva.command.dicionarizar_reserva_pi import (
    DicionarizarReservaPi,
)
from project.use_cases.mapear.reserva.command.dicionarizar_reserva_seof import (
    DicionarizarReservaSeof,
)
from project.use_cases.mapear.reserva.command.dicionarizar_reserva_siafi import (
    DicionarizarReservaSiafi,
)

DADOS = Path(__file__).resolve().parents[1] / 'dados' / '2026-11-30'
ARQUIVOS = (
    'pi.pdf',
    'pi_seof.pdf',
    'pi_siafi.pdf',
    'pi_reserva.pdf',
    'pi_seof_reserva.pdf',
    'pi_siafi_reserva.pdf',
)


def mapear_pi(dados, dicionarizador, indices):
    return MapearPi(dicionarizador(Utils), indices(Utils)).handle(dados)


class TestMapeamento(unittest.TestCase):
    def test_pdf_sem_camada_de_texto(self):
        with TemporaryDirectory() as temporario:
            caminho = Path(temporario) / 'pdf_sem_texto.pdf'
            pdf = FPDF()
            pdf.add_page()
            pdf.rect(10, 10, 30, 20)
            pdf.output(str(caminho))

            for leitor in (LerDadosPi(), LerDadosSiafi()):
                with self.subTest(leitor=type(leitor).__name__):
                    with self.assertRaisesRegex(SanitizeError, 'PDF sem texto'):
                        leitor.execute(caminho)

    def test_novos_codigos_e_subtotal(self):
        dados = [
            pd.DataFrame([
                ['GAO-MPDFT - Gratificação', '100,00'],
                ['Outras despesas variáveis 3.1.90.16.00', '100,00'],
                ['16.33.03 Gratificação', '100,00'],
                ['PO 0001 - Outro PO - 123456', '200,00'],
                ['Aposentadorias 3.1.90.01.00', '200,00'],
                ['90-AREA FIM - Área Fim', '200,00'],
                ['Pessoal e Encargos Sociais 3.1.90.01.00', '200,00'],
                ['Aposentadorias 3.1.90.01.00', '200,00'],
                ['01.02.01 Aposentadorias', '200,00'],
            ])
        ]
        resultado = mapear_pi(dados, DicionarizarIndicesPi, PegarIndicesPi)
        self.assertEqual(set(resultado), {'GAO-MPDFT', '90-AREA FIM'})
        self.assertEqual(
            set(resultado['GAO-MPDFT']['elementos de despesa']), {'3.1.90.16'}
        )
        self.assertEqual(
            resultado['90-AREA FIM']['elementos de despesa']['3.1.90.01']['valor'], 200
        )

    def test_reserva_siafi_natureza_nova_e_continuacao(self):
        dados = [
            pd.DataFrame([['172152', '-8', '339000', '10,00']]),
            pd.DataFrame([
                ['172152', '-8', '349000', '20,00'],
                ['', '', 'Total', '30,00'],
                ['172152', 'GAO-MPDFT', '319016', '40,00'],
                ['', '', 'Total', '40,00'],
            ]),
        ]
        reserva = DicionarizarReservaSiafi(Utils).execute(dados)
        self.assertEqual(reserva['172152']['valor'], 30)
        self.assertEqual(reserva['172152']['naturezas']['349000']['valor'], 20)
        pi = mapear_pi(dados, DicionarizarIndicesPiSiafi, PegarIndicesPiSiafi)
        self.assertEqual(pi['GAO-MPDFT']['valor'], 40)

    def test_status_de_item_ausente(self):
        comparador = CompararPiSiafi(Utils)
        self.assertEqual(
            comparador.execute({}, {'PI': {'valor': 1}})['status'], 'com erro'
        )
        self.assertEqual(
            comparador.execute({'PI': {'valor': 0}}, {})['status'], 'sem erro'
        )


@unittest.skipUnless(
    all((DADOS / arquivo).is_file() for arquivo in ARQUIVOS),
    'PDFs de 30/11/2026 não disponíveis',
)
class TestConferenciaNovembro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pi = mapear_pi(
            LerDadosPi().execute(DADOS / 'pi.pdf'), DicionarizarIndicesPi, PegarIndicesPi
        )
        cls.seof = mapear_pi(
            LerDadosSeof().execute(DADOS / 'pi_seof.pdf'),
            DicionarizarIndicesPiSeof,
            PegarIndicesPiSeof,
        )
        cls.siafi = mapear_pi(
            LerDadosSiafi().execute(DADOS / 'pi_siafi.pdf'),
            DicionarizarIndicesPiSiafi,
            PegarIndicesPiSiafi,
        )
        cls.reserva = DicionarizarReservaPi(Utils).execute(
            LerDadosReservaPi().execute(DADOS / 'pi_reserva.pdf')
        )
        cls.reserva_seof = DicionarizarReservaSeof(Utils).execute(
            LerDadosReservaSeof().execute(DADOS / 'pi_seof_reserva.pdf')
        )
        cls.reserva_siafi = DicionarizarReservaSiafi(Utils).execute(
            LerDadosReservaSiafi().execute(DADOS / 'pi_siafi_reserva.pdf')
        )

    def test_totais_planos_e_desdobramentos(self):
        self.assertEqual(len(self.pi), 42)
        self.assertEqual(len(self.seof), 41)
        self.assertEqual(len(self.siafi), 41)
        self.assertEqual(
            round(sum(p['valor'] for p in self.pi.values()), 2), 1342745941.70
        )
        self.assertEqual(
            round(sum(p['valor'] for p in self.seof.values()), 2), 1341225612.86
        )
        self.assertEqual(
            round(sum(p['valor'] for p in self.siafi.values()), 2), 1341225612.86
        )

        for fonte in (self.pi, self.seof, self.siafi):
            self.assertEqual(fonte['GAO-MPDFT']['valor'], 13572524.18)
            self.assertEqual(fonte['90-AREA FIM']['valor'], 11156.64)
            self.assertEqual(
                fonte['PVTAC-IMPDF']['elementos de despesa']['3.1.90.01']['valor'],
                9137459.81,
            )
            for codigo, pi in fonte.items():
                elementos = pi['elementos de despesa']
                self.assertEqual(
                    pi['valor'],
                    round(sum(e['valor'] for e in elementos.values()), 2),
                    codigo,
                )
                for elemento in elementos.values():
                    if 'desdobramentos de despesa' in elemento:
                        itens = elemento['desdobramentos de despesa']
                        self.assertEqual(
                            elemento['valor'],
                            round(sum(i['valor'] for i in itens.values()), 2),
                            codigo,
                        )

        for codigo, pi in self.seof.items():
            outro = self.siafi[codigo]
            self.assertEqual(pi['valor'], outro['valor'], codigo)
            self.assertEqual(
                {k: v['valor'] for k, v in pi['elementos de despesa'].items()},
                {k: v['valor'] for k, v in outro['elementos de despesa'].items()},
                codigo,
            )

    def test_totais_reservas_e_correspondencia_dos_pos(self):
        self.assertEqual(
            round(sum(a['valor'] for a in self.reserva.values()), 2), 32380308.10
        )
        self.assertEqual(
            round(sum(p['valor'] for p in self.reserva_seof.values()), 2), 32381234.78
        )
        self.assertEqual(
            round(sum(p['valor'] for p in self.reserva_siafi.values()), 2), 32374954.14
        )
        pos = []
        for acao in self.reserva.values():
            self.assertEqual(
                acao['valor'], round(sum(p['valor'] for p in acao['POs'].values()), 2)
            )
            for codigo, po in acao['POs'].items():
                pos.append((codigo, po))
                for ptres in po['PTRES'].values():
                    self.assertEqual(
                        ptres['valor'],
                        round(sum(n['valor'] for n in ptres['naturezas'].values()), 2),
                    )
                    for natureza in ptres['naturezas'].values():
                        self.assertEqual(
                            natureza['valor'],
                            round(sum(i['valor'] for i in natureza['itens']), 2),
                        )
        self.assertEqual(len(pos), 18)
        self.assertEqual(len(self.reserva_seof), 16)
        self.assertEqual(len(self.reserva_siafi), 16)
        correspondencias, usados = parear_pos(pos, self.reserva_seof)
        self.assertEqual(len(correspondencias), 14)
        self.assertEqual(len(usados), 14)
        por_ptres = {
            next(iter(pos[i][1]['PTRES'])): nome for i, nome in correspondencias.items()
        }
        self.assertIn('CONTRIBUIÇÃO DA UNIÃO', por_ptres['172140'])
        self.assertTrue(por_ptres['216072'].startswith('PO 0020'))
        self.assertTrue(por_ptres['251180'].startswith('PO 1020'))

    def test_fluxo_da_interface_gera_quatro_relatorios(self):
        controller = ControllerApp()
        metodos = (
            (controller.on_compare_seof, 'pi.pdf', 'pi_seof.pdf'),
            (controller.on_compare_siafi, 'pi.pdf', 'pi_siafi.pdf'),
            (
                controller.on_compare_reserva_seof,
                'pi_reserva.pdf',
                'pi_seof_reserva.pdf',
            ),
            (
                controller.on_compare_reserva_siafi,
                'pi_reserva.pdf',
                'pi_siafi_reserva.pdf',
            ),
        )
        diretorio = Path.cwd()
        with TemporaryDirectory() as temporario:
            try:
                os.chdir(temporario)
                controller.inicializar_configs()
                controller.criar_pastas()
                for metodo, principal, secundario in metodos:
                    evento = Event()
                    respostas = []

                    def callback(resposta):
                        respostas.append(resposta)
                        evento.set()

                    metodo(
                        str(DADOS / principal),
                        str(DADOS / secundario),
                        '30/11/2026',
                        callback,
                    )
                    self.assertTrue(evento.wait(30))
                    self.assertEqual(respostas[0].status, 'success - com erro')
                    if secundario == 'pi_seof_reserva.pdf':
                        relatorio = respostas[0].body['response']
                        for ptres in ('172140', '216072', '251180', '250072'):
                            self.assertNotIn(f'|{ptres} ', relatorio)
                        self.assertIn('PO 0008', relatorio)
                arquivos = list(Path('resultados').glob('*.pdf'))
                self.assertEqual(len(arquivos), 4)
                self.assertTrue(
                    all(arquivo.stat().st_size > 1000 for arquivo in arquivos)
                )
            finally:
                controller.stop()
                os.chdir(diretorio)
