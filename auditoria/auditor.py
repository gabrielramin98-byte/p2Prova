"""
auditor.py
==========
Auditoria do sistema operacional (RF06).

Coleta dados de seguranca do sistema e salva em relatorio datado:
  who          -> usuarios atualmente conectados
  last         -> historico de logins
  ss -tulpn    -> portas e servicos em escuta
  ip a         -> interfaces de rede e enderecos IP

O relatorio e gravado em auditoria/relatorios/relatorio_AAAA-MM-DD_HH-MM-SS.txt
e o evento e registrado na blockchain.
"""

import os
import sys
import subprocess
from datetime import datetime

# auditor.py vive em auditoria/, entao a raiz do projeto e o diretorio pai.
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "blockchain"))
import blockchain  # noqa: E402

DIR_RELATORIOS = os.path.join(RAIZ, "auditoria", "relatorios")

# Comandos coletados. 'last' costuma ter saida longa: limitamos com -n 20.
COMANDOS = {
    "Usuarios conectados (who)": ["who"],
    "Historico de logins (last)": ["last", "-n", "20"],
    "Portas e servicos em escuta (ss -tulpn)": ["ss", "-tulpn"],
    "Interfaces de rede (ip a)": ["ip", "a"],
}


def _executar(comando):
    """Executa um comando e devolve a saida (ou a mensagem de erro)."""
    try:
        saida = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return saida.stdout.strip() or saida.stderr.strip() or "(sem saida)"
    except FileNotFoundError:
        return f"(comando '{comando[0]}' nao encontrado neste sistema)"
    except Exception as e:
        return f"(erro ao executar: {e})"


def gerar_relatorio():
    os.makedirs(DIR_RELATORIOS, exist_ok=True)
    agora = datetime.now()
    nome = f"relatorio_{agora.strftime('%Y-%m-%d_%H-%M-%S')}.txt"
    caminho = os.path.join(DIR_RELATORIOS, nome)

    linhas = []
    linhas.append("=" * 70)
    linhas.append("  SECURECHAIN AUDIT - RELATORIO DE AUDITORIA DO SISTEMA")
    linhas.append(f"  Gerado em: {agora.isoformat()}")
    linhas.append("=" * 70)

    for titulo, comando in COMANDOS.items():
        linhas.append("")
        linhas.append(f"### {titulo}")
        linhas.append("-" * 70)
        linhas.append(_executar(comando))

    conteudo = "\n".join(linhas) + "\n"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(conteudo)

    blockchain.registrar_evento(f"AUDITORIA DO SISTEMA GERADA: {nome}")
    print(f"[OK] Relatorio salvo em: {caminho}")
    return caminho


if __name__ == "__main__":
    gerar_relatorio()
