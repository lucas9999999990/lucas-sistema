"""Leitura de configurações sensíveis (senhas, chaves de API).

Os valores vêm de variáveis de ambiente ou do arquivo config.json,
que NÃO é enviado ao GitHub. Veja config.example.json.
"""
import json
import os
import sys


def _pastas_possiveis():
    pastas = [os.getcwd()]
    if getattr(sys, "frozen", False):
        pastas.append(os.path.dirname(sys.executable))
    pastas.append(os.path.dirname(os.path.abspath(__file__)))
    return pastas


def carregar_config():
    for pasta in _pastas_possiveis():
        caminho = os.path.join(pasta, "config.json")
        if os.path.exists(caminho):
            try:
                with open(caminho, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {}


def ler_config(chave, padrao=None):
    """Busca primeiro na variável de ambiente (em maiúsculas), depois no config.json."""
    valor = os.environ.get(chave.upper())
    if valor:
        return valor
    valor = carregar_config().get(chave)
    return valor if valor else padrao
