#!/bin/bash
#
# setup_usuarios.sh
# =================
# Configura os usuarios do SISTEMA OPERACIONAL Debian (RF01) aplicando
# os principios de menor privilegio, segregacao de funcoes e controle
# de acesso (chmod, chown, grupos).
#
# Deve ser executado com privilegios de root:
#   sudo ./setup_usuarios.sh
#
# Perfis:
#   administrador -> acesso total ao projeto securechain
#   analista      -> leitura e execucao dos modulos
#   visitante     -> somente leitura dos relatorios

set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "[ERRO] Execute como root: sudo ./setup_usuarios.sh"
    exit 1
fi

DIR_PROJETO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "[*] Criando grupo do projeto..."
groupadd -f securechain

echo "[*] Criando usuarios..."
# -m cria home; senhas devem ser definidas depois com 'passwd <usuario>'.
for u in administrador analista visitante; do
    if id "$u" >/dev/null 2>&1; then
        echo "    - usuario '$u' ja existe"
    else
        useradd -m -s /bin/bash -G securechain "$u"
        echo "    - usuario '$u' criado (defina a senha com: passwd $u)"
    fi
done

echo "[*] Aplicando dono e grupo ao diretorio do projeto..."
chown -R administrador:securechain "$DIR_PROJETO"

echo "[*] Aplicando permissoes (menor privilegio)..."
# Diretorio raiz: dono total, grupo le/executa, outros nada.
chmod 750 "$DIR_PROJETO"

# Modulos e scripts: dono rwx, grupo r-x (analista executa, nao escreve).
find "$DIR_PROJETO" -name "*.py" -exec chmod 750 {} \;
find "$DIR_PROJETO" -name "*.sh" -exec chmod 750 {} \;

# usuarios.json e chain.json: dados sensiveis -> so o dono acessa.
[ -f "$DIR_PROJETO/usuarios/usuarios.json" ] && chmod 600 "$DIR_PROJETO/usuarios/usuarios.json"
[ -f "$DIR_PROJETO/blockchain/chain.json" ] && chmod 640 "$DIR_PROJETO/blockchain/chain.json"

# Relatorios: visitante so precisa LER -> grupo e outros leem.
chmod 755 "$DIR_PROJETO/auditoria/relatorios" 2>/dev/null || true

echo
echo "[OK] Usuarios e permissoes configurados."
echo "    Verifique com:  ls -l $DIR_PROJETO   e   groups analista"
echo "    Defina senhas:  passwd administrador / passwd analista / passwd visitante"
