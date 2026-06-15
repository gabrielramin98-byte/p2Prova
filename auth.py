"""
auth.py
=======
Sistema de autenticacao do SecureChain Audit (RF02 / Zero Trust).

Funcionalidades:
  - Cadastro de usuarios com perfil (admin / analista / visitante);
  - Login com verificacao de senha usando bcrypt (hash + salt);
  - Controle de sessao e perfil ativo;
  - Registro de TODOS os acessos na blockchain (com timestamp).

Restricao atendida: senhas NUNCA sao armazenadas em texto puro.
Usamos bcrypt, que ja embute um salt aleatorio por senha e e resistente
a ataques de forca bruta por ser deliberadamente lento.

Dependencia:
  pip install bcrypt      (ou:  sudo apt install python3-bcrypt)
"""

import os
import sys
import json

# Permite importar o modulo blockchain que esta na pasta vizinha.
RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RAIZ, "blockchain"))
import blockchain  # noqa: E402

try:
    import bcrypt
except ImportError:
    print("ERRO: biblioteca 'bcrypt' nao instalada.")
    print("Instale com:  pip install bcrypt   (ou sudo apt install python3-bcrypt)")
    sys.exit(1)

ARQUIVO_USUARIOS = os.path.join(RAIZ, "usuarios", "usuarios.json")
PERFIS_VALIDOS = ("admin", "analista", "visitante")


# --------------------------------------------------------------------- #
# Persistencia dos usuarios
# --------------------------------------------------------------------- #
def _carregar_usuarios():
    if os.path.exists(ARQUIVO_USUARIOS):
        with open(ARQUIVO_USUARIOS, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _salvar_usuarios(usuarios):
    os.makedirs(os.path.dirname(ARQUIVO_USUARIOS), exist_ok=True)
    with open(ARQUIVO_USUARIOS, "w", encoding="utf-8") as f:
        json.dump(usuarios, f, indent=2, ensure_ascii=False)
    # Permissao restritiva: so o dono le/escreve (RF: menor privilegio).
    os.chmod(ARQUIVO_USUARIOS, 0o600)


# --------------------------------------------------------------------- #
# Cadastro e login
# --------------------------------------------------------------------- #
def cadastrar(usuario, senha, perfil):
    """Cadastra um novo usuario com senha em hash bcrypt."""
    if perfil not in PERFIS_VALIDOS:
        return False, f"Perfil invalido. Use um de: {PERFIS_VALIDOS}"

    usuarios = _carregar_usuarios()
    if usuario in usuarios:
        return False, "Usuario ja existe."

    # bcrypt gera o salt internamente e o embute no proprio hash.
    hash_senha = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt())

    usuarios[usuario] = {
        "senha_hash": hash_senha.decode("utf-8"),
        "perfil": perfil,
    }
    _salvar_usuarios(usuarios)

    blockchain.registrar_evento(f"USUARIO CRIADO: '{usuario}' com perfil '{perfil}'")
    return True, f"Usuario '{usuario}' cadastrado com perfil '{perfil}'."


def remover(usuario):
    """Remove um usuario e registra o evento."""
    usuarios = _carregar_usuarios()
    if usuario not in usuarios:
        return False, "Usuario nao encontrado."
    del usuarios[usuario]
    _salvar_usuarios(usuarios)
    blockchain.registrar_evento(f"USUARIO REMOVIDO: '{usuario}'")
    return True, f"Usuario '{usuario}' removido."


def login(usuario, senha):
    """
    Verifica credenciais. Registra na blockchain tanto o sucesso
    quanto a tentativa negada (Zero Trust: todo acesso e auditado).
    Retorna (sucesso, perfil_ou_mensagem).
    """
    usuarios = _carregar_usuarios()
    dados = usuarios.get(usuario)

    if not dados:
        blockchain.registrar_evento(
            f"ACESSO NEGADO: usuario inexistente '{usuario}'"
        )
        return False, "Usuario ou senha invalidos."

    senha_ok = bcrypt.checkpw(
        senha.encode("utf-8"), dados["senha_hash"].encode("utf-8")
    )

    if senha_ok:
        blockchain.registrar_evento(
            f"LOGIN REALIZADO: '{usuario}' (perfil '{dados['perfil']}')"
        )
        return True, dados["perfil"]
    else:
        blockchain.registrar_evento(
            f"ACESSO NEGADO: senha incorreta para '{usuario}'"
        )
        return False, "Usuario ou senha invalidos."


# --------------------------------------------------------------------- #
# Sessao simples (perfil ativo em memoria)
# --------------------------------------------------------------------- #
class Sessao:
    """Guarda o usuario e perfil autenticados na execucao atual."""

    def __init__(self):
        self.usuario = None
        self.perfil = None

    def autenticar(self, usuario, senha):
        ok, resultado = login(usuario, senha)
        if ok:
            self.usuario = usuario
            self.perfil = resultado
        return ok, resultado

    def ativo(self):
        return self.usuario is not None

    def pode(self, acao):
        """
        Controle de acesso por perfil (menor privilegio):
          - admin    : tudo
          - analista : ler e executar modulos (sem gerenciar usuarios)
          - visitante: apenas ler relatorios
        """
        permissoes = {
            "admin": {"ler", "executar", "gerenciar_usuarios", "backup", "validar"},
            "analista": {"ler", "executar", "validar"},
            "visitante": {"ler"},
        }
        return acao in permissoes.get(self.perfil, set())

    def encerrar(self):
        if self.usuario:
            blockchain.registrar_evento(f"LOGOUT: '{self.usuario}'")
        self.usuario = None
        self.perfil = None


# --------------------------------------------------------------------- #
# Teste rapido pela linha de comando
# --------------------------------------------------------------------- #
if __name__ == "__main__":
    print("== Teste do modulo de autenticacao ==")
    cadastrar("admin", "senha_admin_forte", "admin")
    cadastrar("analista", "senha_analista", "analista")
    cadastrar("visitante", "senha_visit", "visitante")

    ok, perfil = login("admin", "senha_admin_forte")
    print("Login admin correto:", ok, perfil)

    ok, msg = login("admin", "senha_errada")
    print("Login admin com senha errada:", ok, msg)
