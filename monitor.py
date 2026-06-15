"""
monitor.py
==========
Monitoramento de integridade de arquivos (RF03).

O diretorio documentos/ e vigiado. O modulo:
  - Calcula e armazena hashes SHA-256 de todos os arquivos ao inicializar;
  - Compara os hashes atuais com os valores de referencia;
  - Detecta e registra na blockchain: ALTERACAO, EXCLUSAO e INCLUSAO;
  - Gera alerta quando qualquer inconsistencia e encontrada.

A "linha de base" (baseline) e gravada em documentos/.baseline.json.
"""

import os
import sys
import json
import hashlib

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, "blockchain"))
import blockchain  # noqa: E402

DIR_DOCS = os.path.join(RAIZ, "documentos")
ARQUIVO_BASELINE = os.path.join(DIR_DOCS, ".baseline.json")


def _hash_arquivo(caminho):
    """Calcula o SHA-256 de um arquivo lendo em blocos (suporta arquivos grandes)."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(8192), b""):
            h.update(bloco)
    return h.hexdigest()


def _hashes_atuais():
    """Mapeia {nome_arquivo: hash} de tudo em documentos/ (ignora o baseline)."""
    resultado = {}
    for nome in os.listdir(DIR_DOCS):
        caminho = os.path.join(DIR_DOCS, nome)
        if os.path.isfile(caminho) and nome != ".baseline.json":
            resultado[nome] = _hash_arquivo(caminho)
    return resultado


def inicializar():
    """Gera a linha de base inicial com os hashes de referencia."""
    hashes = _hashes_atuais()
    with open(ARQUIVO_BASELINE, "w", encoding="utf-8") as f:
        json.dump(hashes, f, indent=2, ensure_ascii=False)
    blockchain.registrar_evento(
        f"MONITOR INICIALIZADO: {len(hashes)} arquivo(s) em baseline"
    )
    print(f"[OK] Baseline criado com {len(hashes)} arquivo(s).")


def verificar():
    """
    Compara o estado atual com a baseline e reporta diferencas.
    Retorna True se tudo integro, False se houver inconsistencias.
    """
    if not os.path.exists(ARQUIVO_BASELINE):
        print("[ERRO] Baseline nao existe. Rode: python3 monitor.py init")
        return False

    with open(ARQUIVO_BASELINE, "r", encoding="utf-8") as f:
        referencia = json.load(f)

    atuais = _hashes_atuais()
    integro = True

    # Arquivos alterados ou excluidos (estavam na referencia).
    for nome, hash_ref in referencia.items():
        if nome not in atuais:
            integro = False
            msg = f"ARQUIVO EXCLUIDO: '{nome}'"
            print("[ALERTA] " + msg)
            blockchain.registrar_evento(msg)
        elif atuais[nome] != hash_ref:
            integro = False
            msg = f"ARQUIVO ALTERADO: '{nome}' (hash divergente)"
            print("[ALERTA] " + msg)
            blockchain.registrar_evento(msg)

    # Arquivos novos (nao estavam na referencia).
    for nome in atuais:
        if nome not in referencia:
            integro = False
            msg = f"ARQUIVO INCLUIDO: '{nome}'"
            print("[ALERTA] " + msg)
            blockchain.registrar_evento(msg)

    if integro:
        print("[OK] Integridade preservada. Nenhuma alteracao detectada.")
    return integro


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "init":
        inicializar()
    elif len(sys.argv) > 1 and sys.argv[1] == "check":
        verificar()
    else:
        print("Uso:")
        print("  python3 monitor.py init   -> cria a baseline de hashes")
        print("  python3 monitor.py check  -> verifica integridade")
