#!/bin/bash
#
# backup.sh
# =========
# Backup seguro automatizado do SecureChain Audit (RF05).
#
# Executa:
#   1. Compactacao dos documentos em .tar.gz;
#   2. Criptografia simetrica AES-256 do arquivo (via openssl);
#   3. Registro do evento de backup na blockchain;
#   4. Log local com data, tamanho do arquivo e status.
#
# Uso:
#   ./backup.sh
#
# A senha de criptografia e lida da variavel de ambiente SECURECHAIN_BACKUP_PASS.
# Se nao estiver definida, o script pede interativamente.
# NUNCA deixe a senha "chumbada" (hard-coded) no script.

set -euo pipefail

# Caminhos baseados na localizacao deste script (backup/ -> raiz e ../).
DIR_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RAIZ="$(dirname "$DIR_SCRIPT")"

DIR_DOCS="$RAIZ/documentos"
DIR_LOGS="$RAIZ/logs"
DIR_DESTINO="$DIR_SCRIPT"
BLOCKCHAIN_PY="$RAIZ/blockchain/blockchain.py"
LOG="$DIR_LOGS/backup.log"

DATA="$(date '+%Y-%m-%d_%H-%M-%S')"
ARQ_TAR="$DIR_DESTINO/backup_${DATA}.tar.gz"
ARQ_CRIPTO="${ARQ_TAR}.enc"

mkdir -p "$DIR_LOGS"

registrar_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG"
}

# --- Obter senha de criptografia ---------------------------------------
if [ -n "${SECURECHAIN_BACKUP_PASS:-}" ]; then
    SENHA="$SECURECHAIN_BACKUP_PASS"
else
    read -r -s -p "Senha para criptografar o backup: " SENHA
    echo
fi

# --- 1) Compactacao ----------------------------------------------------
echo "[*] Compactando documentos..."
if tar -czf "$ARQ_TAR" -C "$RAIZ" documentos 2>/dev/null; then
    registrar_log "Compactacao OK: $(basename "$ARQ_TAR")"
else
    registrar_log "ERRO na compactacao"
    echo "[ERRO] Falha ao compactar." >&2
    exit 1
fi

# --- 2) Criptografia AES-256 (openssl) ---------------------------------
echo "[*] Criptografando com AES-256-CBC..."
# -pbkdf2 deriva uma chave forte a partir da senha; -salt adiciona aleatoriedade.
if openssl enc -aes-256-cbc -pbkdf2 -salt \
        -in "$ARQ_TAR" -out "$ARQ_CRIPTO" \
        -pass pass:"$SENHA"; then
    rm -f "$ARQ_TAR"   # remove o .tar.gz nao criptografado
    registrar_log "Criptografia AES-256 OK: $(basename "$ARQ_CRIPTO")"
else
    registrar_log "ERRO na criptografia"
    echo "[ERRO] Falha ao criptografar." >&2
    exit 1
fi

# --- 3) Tamanho e status ----------------------------------------------
TAMANHO="$(du -h "$ARQ_CRIPTO" | cut -f1)"
registrar_log "Backup concluido: $(basename "$ARQ_CRIPTO") | tamanho: $TAMANHO | status: SUCESSO"
echo "[OK] Backup criado: $ARQ_CRIPTO ($TAMANHO)"

# --- 4) Registro na blockchain -----------------------------------------
if command -v python3 >/dev/null 2>&1; then
    python3 "$BLOCKCHAIN_PY" evento "BACKUP EXECUTADO: $(basename "$ARQ_CRIPTO") ($TAMANHO)" >/dev/null
    registrar_log "Evento de backup registrado na blockchain"
    echo "[OK] Evento registrado na blockchain."
fi

echo
echo "Para restaurar o backup mais tarde:"
echo "  openssl enc -d -aes-256-cbc -pbkdf2 -in \"$ARQ_CRIPTO\" -out restaurado.tar.gz -pass pass:SUA_SENHA"
echo "  tar -xzf restaurado.tar.gz"
