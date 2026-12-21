import os
import sys

from dotenv import load_dotenv


class InitialConfigs:

    def __init__(self) -> None:
        self.project_root = self.__get_project_root()

    def __get_project_root(self) -> str:
        """Returns project root folder"""
        root_folder = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..")
        )
        if getattr(
            sys, "frozen", False
        ):  # keyword 'frozen' is for setting basedir while in onefile mode in pyinstaller
            root_folder = sys._MEIPASS
        return root_folder

    def __carregar_variaveis_de_ambiente(self) -> None:
        """Load environment variables"""
        extDataDir = os.getcwd()
        if getattr(sys, "frozen", False):
            extDataDir = sys._MEIPASS
        load_dotenv(dotenv_path=os.path.join(extDataDir, ".env"))

    def __carregar_certificados_digitais(self) -> None:
        """Load digital certificates"""
        basedir = os.getcwd()
        if getattr(
            sys, "frozen", False
        ):  # keyword 'frozen' is for setting basedir while in onefile mode in pyinstaller
            basedir = sys._MEIPASS
        certificado = os.path.join(basedir, "certificados.pem")
        if os.path.isfile(certificado):
            os.environ["REQUESTS_CA_BUNDLE"] = certificado

    def execute(self) -> None:
        self.__carregar_variaveis_de_ambiente()
        self.__carregar_certificados_digitais()
