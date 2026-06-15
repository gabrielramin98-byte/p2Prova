# SecureChain Audit

Plataforma de auditoria baseada em blockchain desenvolvida em **Debian 13**, usando **Python 3** e **Bash**. O sistema gerencia usuários com controle de acesso, registra eventos de segurança de forma imutável em uma blockchain, monitora a integridade de arquivos por hash e gera backups criptografados.

## Requisitos

- Debian 13 (em máquina virtual)
- Python 3 (já incluso no Debian)
- `bcrypt`, `openssl`, `tar` (instalação abaixo)

## Instalação

```bash
# Dependências do sistema (já costumam vir no Debian)
sudo apt update
sudo apt install -y python3 python3-pip openssl iproute2

# Biblioteca Python
pip install bcrypt        # ou: sudo apt install python3-bcrypt

# Usuários do SO e permissões (executar uma vez, como root)
sudo ./setup_usuarios.sh
```

## Como usar

```bash
# Inicializar a linha de base de integridade dos documentos
python3 monitor.py init

# Rodar o sistema integrado (login + menu) — usado no vídeo
python3 main.py
#   Usuários de demonstração criados automaticamente:
#   admin / admin123   |   analista / analista123   |   visitante / visitante123
```

### Comandos individuais por módulo

```bash
# Blockchain
python3 blockchain/blockchain.py            # lista a cadeia
python3 blockchain/blockchain.py validar    # valida integridade
python3 blockchain/blockchain.py evento "X" # registra evento manual

# Monitoramento de integridade
python3 monitor.py init     # cria a baseline de hashes
python3 monitor.py check    # detecta alteração / exclusão / inclusão

# Auditoria do sistema operacional (gera relatório datado)
python3 auditoria/auditor.py

# Backup seguro criptografado (AES-256)
export SECURECHAIN_BACKUP_PASS="sua_senha_forte"
./backup/backup.sh

# Restaurar um backup
openssl enc -d -aes-256-cbc -pbkdf2 -in backup/backup_XXXX.tar.gz.enc \
    -out restaurado.tar.gz -pass pass:sua_senha_forte
tar -xzf restaurado.tar.gz
```

## Estrutura

```
securechain/
├── blockchain/blockchain.py   # blocos, encadeamento e validação (RF04, RF07)
├── auth.py                    # autenticação com bcrypt e perfis (RF02)
├── monitor.py                 # integridade de arquivos por SHA-256 (RF03)
├── auditoria/auditor.py       # coleta who/last/ss/ip a (RF06)
├── backup/backup.sh           # compactação + AES-256 + log (RF05)
├── setup_usuarios.sh          # usuários do SO + permissões (RF01)
├── main.py                    # CLI que integra tudo
├── documentos/                # arquivos monitorados
├── logs/                      # logs de eventos
└── usuarios/                  # usuarios.json (senhas em hash)
```

## Mapa dos requisitos

| Requisito | Onde foi atendido |
|-----------|-------------------|
| RF01 — usuários do SO e permissões | `setup_usuarios.sh` |
| RF02 — autenticação em Python | `auth.py` |
| RF03 — integridade de arquivos (SHA-256) | `monitor.py` |
| RF04 — blockchain de auditoria | `blockchain/blockchain.py` |
| RF05 — backup seguro automatizado | `backup/backup.sh` |
| RF06 — auditoria do SO | `auditoria/auditor.py` |
| RF07 — validação da blockchain | `blockchain/blockchain.py` (`validar`) |

## Divisão de tarefas da equipe

> Preencham com os nomes reais — isso é avaliado.

- **Integrante 1:** blockchain e validação (RF04, RF07)
- **Integrante 2:** autenticação e usuários do SO (RF01, RF02)
- **Integrante 3:** monitoramento e auditoria (RF03, RF06)
- **Integrante 4:** backup, criptografia e integração (RF05, `main.py`)
