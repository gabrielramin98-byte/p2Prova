"""
blockchain.py
=============
Blockchain de auditoria do SecureChain Audit.

Atende aos requisitos:
  - RF04: cada evento relevante gera um bloco encadeado e imutavel;
  - RF07: validacao da integridade da cadeia (deteccao de adulteracao).

Cada bloco contem obrigatoriamente:
  - id            -> identificador sequencial unico
  - timestamp     -> data/hora em ISO 8601
  - evento        -> descricao textual do evento
  - hash_anterior -> hash SHA-256 do bloco anterior (encadeamento)
  - hash_atual    -> hash SHA-256 calculado sobre todos os campos do bloco

A cadeia e persistida em chain.json (mesmo diretorio deste arquivo).
"""

import os
import json
import hashlib
from datetime import datetime, timezone

# Caminho absoluto para o chain.json, independente de onde o script for chamado.
DIR_ATUAL = os.path.dirname(os.path.abspath(__file__))
CAMINHO_CHAIN = os.path.join(DIR_ATUAL, "chain.json")


class Bloco:
    """Representa um unico bloco da cadeia de auditoria."""

    def __init__(self, indice, timestamp, evento, hash_anterior, hash_atual=None):
        self.id = indice
        self.timestamp = timestamp
        self.evento = evento
        self.hash_anterior = hash_anterior
        # Se nao recebermos o hash pronto (bloco novo), calculamos agora.
        self.hash_atual = hash_atual if hash_atual else self.calcular_hash()

    def calcular_hash(self):
        """
        Calcula o SHA-256 sobre TODOS os campos relevantes do bloco.
        A ordem dos campos e fixa (sort_keys) para que o hash seja
        sempre reproduzivel e qualquer alteracao mude o resultado.
        """
        conteudo = {
            "id": self.id,
            "timestamp": self.timestamp,
            "evento": self.evento,
            "hash_anterior": self.hash_anterior,
        }
        # ensure_ascii=False mantem acentos; sort_keys garante ordem estavel.
        texto = json.dumps(conteudo, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(texto.encode("utf-8")).hexdigest()

    def para_dict(self):
        """Serializa o bloco para gravacao em JSON."""
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "evento": self.evento,
            "hash_anterior": self.hash_anterior,
            "hash_atual": self.hash_atual,
        }

    @staticmethod
    def de_dict(dados):
        """Reconstroi um bloco a partir do dicionario lido do chain.json."""
        return Bloco(
            indice=dados["id"],
            timestamp=dados["timestamp"],
            evento=dados["evento"],
            hash_anterior=dados["hash_anterior"],
            hash_atual=dados["hash_atual"],
        )


class Blockchain:
    """Gerencia a cadeia completa: criacao, persistencia e validacao."""

    def __init__(self):
        self.cadeia = []
        self.carregar()

    # ----------------------------------------------------------------- #
    # Persistencia
    # ----------------------------------------------------------------- #
    def carregar(self):
        """Le a cadeia do disco; se nao existir, cria o bloco genesis."""
        if os.path.exists(CAMINHO_CHAIN):
            with open(CAMINHO_CHAIN, "r", encoding="utf-8") as f:
                dados = json.load(f)
            self.cadeia = [Bloco.de_dict(b) for b in dados]
        else:
            self.cadeia = [self._criar_genesis()]
            self.salvar()

    def salvar(self):
        """Grava a cadeia inteira no chain.json (indentado, legivel)."""
        with open(CAMINHO_CHAIN, "w", encoding="utf-8") as f:
            json.dump(
                [b.para_dict() for b in self.cadeia],
                f,
                indent=2,
                ensure_ascii=False,
            )

    # ----------------------------------------------------------------- #
    # Operacoes da cadeia
    # ----------------------------------------------------------------- #
    def _criar_genesis(self):
        """O primeiro bloco da cadeia nao tem antecessor real."""
        return Bloco(
            indice=0,
            timestamp=self._agora(),
            evento="GENESIS - inicializacao da blockchain SecureChain Audit",
            hash_anterior="0" * 64,  # 64 zeros: convencao para o bloco genesis
        )

    def adicionar_bloco(self, evento):
        """Cria um novo bloco encadeado ao ultimo e persiste a cadeia."""
        ultimo = self.cadeia[-1]
        novo = Bloco(
            indice=ultimo.id + 1,
            timestamp=self._agora(),
            evento=evento,
            hash_anterior=ultimo.hash_atual,
        )
        self.cadeia.append(novo)
        self.salvar()
        return novo

    @staticmethod
    def _agora():
        """Timestamp atual em ISO 8601 (com fuso)."""
        return datetime.now(timezone.utc).astimezone().isoformat()

    # ----------------------------------------------------------------- #
    # RF07 - Validacao da integridade
    # ----------------------------------------------------------------- #
    def validar(self):
        """
        Percorre toda a cadeia e retorna (valida, lista_de_problemas).

        Detecta:
          1. Bloco com hash recalculado != hash armazenado (adulteracao direta);
          2. hash_anterior do bloco != hash_atual do bloco anterior
             (quebra de encadeamento).
        """
        problemas = []

        for i, bloco in enumerate(self.cadeia):
            # 1) O conteudo bate com o hash gravado?
            hash_recalculado = bloco.calcular_hash()
            if hash_recalculado != bloco.hash_atual:
                problemas.append(
                    f"[Bloco {bloco.id}] ADULTERACAO: conteudo foi alterado. "
                    f"Hash gravado={bloco.hash_atual[:12]}... "
                    f"Hash recalculado={hash_recalculado[:12]}..."
                )

            # 2) O encadeamento esta intacto? (genesis nao tem antecessor)
            if i > 0:
                anterior = self.cadeia[i - 1]
                if bloco.hash_anterior != anterior.hash_atual:
                    problemas.append(
                        f"[Bloco {bloco.id}] QUEBRA DE ENCADEAMENTO: "
                        f"hash_anterior nao corresponde ao bloco {anterior.id}."
                    )

        return (len(problemas) == 0, problemas)

    def imprimir(self):
        """Exibe a cadeia de forma legivel no terminal."""
        for b in self.cadeia:
            print("-" * 70)
            print(f"  ID............: {b.id}")
            print(f"  Timestamp.....: {b.timestamp}")
            print(f"  Evento........: {b.evento}")
            print(f"  Hash anterior.: {b.hash_anterior}")
            print(f"  Hash atual....: {b.hash_atual}")
        print("-" * 70)


# --------------------------------------------------------------------- #
# Funcao de conveniencia usada pelos outros modulos (auth, monitor, etc.)
# --------------------------------------------------------------------- #
def registrar_evento(evento):
    """Atalho: carrega a cadeia, adiciona um evento e salva."""
    bc = Blockchain()
    bloco = bc.adicionar_bloco(evento)
    return bloco


# --------------------------------------------------------------------- #
# Execucao direta: utilitario de linha de comando
# --------------------------------------------------------------------- #
if __name__ == "__main__":
    import sys

    bc = Blockchain()

    if len(sys.argv) > 1 and sys.argv[1] == "validar":
        valida, problemas = bc.validar()
        if valida:
            print("[OK] Blockchain integra. Nenhuma adulteracao detectada.")
        else:
            print("[ALERTA] Blockchain CORROMPIDA! Problemas encontrados:")
            for p in problemas:
                print("  - " + p)
    elif len(sys.argv) > 2 and sys.argv[1] == "evento":
        # Permite registrar um evento manualmente: python3 blockchain.py evento "texto"
        b = bc.adicionar_bloco(sys.argv[2])
        print(f"[OK] Bloco {b.id} adicionado: {b.evento}")
    else:
        bc.imprimir()
        print("\nUso:")
        print("  python3 blockchain.py            -> lista a cadeia")
        print("  python3 blockchain.py validar    -> valida a integridade")
        print('  python3 blockchain.py evento "X" -> adiciona evento manual')
