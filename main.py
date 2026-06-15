"""
main.py
=======
Interface de linha de comando que integra todos os modulos do
SecureChain Audit. Ideal para a demonstracao em video.

Fluxo:
  1. O usuario faz login (perfil controla o que ele pode fazer);
  2. O menu so mostra/permite acoes compativeis com o perfil (menor privilegio);
  3. Toda acao relevante gera um bloco na blockchain.
"""

import os
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "blockchain"))
sys.path.insert(0, os.path.join(RAIZ, "auditoria"))

import auth          # noqa: E402
import monitor       # noqa: E402
import blockchain    # noqa: E402
import auditor       # noqa: E402


def garantir_usuarios_iniciais():
    """Cria os tres perfis padrao caso ainda nao existam (para a demo)."""
    usuarios = auth._carregar_usuarios()
    if not usuarios:
        print("Nenhum usuario encontrado. Criando perfis padrao para demonstracao...")
        auth.cadastrar("admin", "admin123", "admin")
        auth.cadastrar("analista", "analista123", "analista")
        auth.cadastrar("visitante", "visitante123", "visitante")
        print("Usuarios criados: admin / analista / visitante (senha = <perfil>123)\n")


def menu(sessao):
    while True:
        print("\n" + "=" * 50)
        print(f"  SECURECHAIN AUDIT  |  {sessao.usuario} ({sessao.perfil})")
        print("=" * 50)
        print("  1. Ver blockchain")
        print("  2. Validar integridade da blockchain")
        print("  3. Verificar integridade dos documentos")
        print("  4. Gerar relatorio de auditoria do sistema")
        if sessao.pode("gerenciar_usuarios"):
            print("  5. Cadastrar novo usuario")
        print("  0. Sair (logout)")
        opcao = input("Escolha: ").strip()

        if opcao == "1":
            blockchain.Blockchain().imprimir()

        elif opcao == "2":
            if not sessao.pode("validar"):
                print("[NEGADO] Seu perfil nao pode validar a cadeia.")
                continue
            valida, problemas = blockchain.Blockchain().validar()
            if valida:
                print("[OK] Blockchain integra.")
            else:
                print("[ALERTA] Blockchain CORROMPIDA:")
                for p in problemas:
                    print("   - " + p)

        elif opcao == "3":
            if not sessao.pode("executar"):
                print("[NEGADO] Seu perfil nao pode executar o monitor.")
                continue
            monitor.verificar()

        elif opcao == "4":
            auditor.gerar_relatorio()

        elif opcao == "5" and sessao.pode("gerenciar_usuarios"):
            u = input("  Novo usuario: ").strip()
            s = input("  Senha: ").strip()
            p = input("  Perfil (admin/analista/visitante): ").strip()
            ok, msg = auth.cadastrar(u, s, p)
            print("  " + msg)

        elif opcao == "0":
            sessao.encerrar()
            print("Sessao encerrada.")
            break
        else:
            print("Opcao invalida.")


def main():
    print("=" * 50)
    print("  SECURECHAIN AUDIT - Plataforma de Auditoria")
    print("=" * 50)
    garantir_usuarios_iniciais()

    sessao = auth.Sessao()
    for tentativa in range(3):
        usuario = input("Usuario: ").strip()
        senha = input("Senha: ").strip()
        ok, resultado = sessao.autenticar(usuario, senha)
        if ok:
            print(f"\n[OK] Bem-vindo, {usuario}! Perfil: {resultado}")
            menu(sessao)
            return
        else:
            print(f"[FALHA] {resultado} (tentativa {tentativa + 1}/3)")
    print("Numero de tentativas excedido. Encerrando.")


if __name__ == "__main__":
    main()
