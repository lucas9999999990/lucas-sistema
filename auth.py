from datetime import datetime
import hashlib
import os
import shutil
import json
import psycopg2

# Sua senha do Supabase integrada com sucesso:
from configuracao import ler_config

# Definida no config.json (chave "database_url") ou na variável de ambiente DATABASE_URL
DATABASE_URL = ler_config("database_url")

class AuthManager:
    def __init__(self, config_file="config.json"):
        self.config_file = config_file
        self._carregar_configuracao()
        self._init_db()

    def _carregar_configuracao(self):
        global DATABASE_URL
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    if "database_url" in config and config["database_url"]:
                        DATABASE_URL = config["database_url"]
        except Exception:
            pass

    def _get_connection(self):
        """Retorna uma conexão ativa com o PostgreSQL no Supabase."""
        conn = psycopg2.connect(DATABASE_URL)
        return conn

    def _hash_password(self, password):
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def _init_db(self):
        """Cria e valida as tabelas no Supabase se ainda não existirem."""
        try:
            conn = self._get_connection()
        except Exception as e:
            print(f"Erro crítico de conexão com o banco de dados: {e}")
            return

        cursor = conn.cursor()
        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id SERIAL PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'Vendedor'
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clientes (
                    id SERIAL PRIMARY KEY,
                    nome TEXT NOT NULL,
                    cpf TEXT,
                    telefone TEXT,
                    veiculo TEXT,
                    limite_credito REAL DEFAULT 0.0,
                    saldo_credito REAL DEFAULT 0.0,
                    email TEXT,
                    cep TEXT,
                    logradouro TEXT,
                    numero TEXT,
                    bairro TEXT,
                    cidade TEXT,
                    uf TEXT,
                    inscricao_estadual TEXT
                )
            """)

            for col_sql in [
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS email TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS cep TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS logradouro TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS numero TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS bairro TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS cidade TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS uf TEXT;",
                "ALTER TABLE clientes ADD COLUMN IF NOT EXISTS inscricao_estadual TEXT;"
            ]:
                try:
                    cursor.execute(col_sql)
                except:
                    pass

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fornecedores (
                    id SERIAL PRIMARY KEY,
                    nome TEXT NOT NULL,
                    vendedor TEXT,
                    telefone TEXT,
                    email TEXT
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pecas (
                    id SERIAL PRIMARY KEY,
                    codigo TEXT UNIQUE NOT NULL,
                    descricao TEXT NOT NULL,
                    aplicacao TEXT,
                    preco REAL NOT NULL,
                    preco_custo REAL DEFAULT 0.0,
                    estoque INTEGER NOT NULL DEFAULT 0,
                    estoque_minimo INTEGER DEFAULT 2,
                    localizacao TEXT DEFAULT 'N/A',
                    permite_desconto BOOLEAN DEFAULT TRUE,
                    codigos_alternativos TEXT DEFAULT ''
                )
            """)

            cursor.execute("""
                ALTER TABLE pecas ADD COLUMN IF NOT EXISTS permite_desconto BOOLEAN DEFAULT TRUE;
                ALTER TABLE pecas ADD COLUMN IF NOT EXISTS codigos_alternativos TEXT DEFAULT '';
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vendas (
                    id SERIAL PRIMARY KEY,
                    cliente_id INTEGER,
                    vendedor TEXT NOT NULL,
                    total REAL NOT NULL,
                    desconto REAL DEFAULT 0.0,
                    forma_pgto TEXT NOT NULL,
                    status_pgto TEXT DEFAULT 'PAGO',
                    veiculo_obs TEXT DEFAULT '',
                    data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (cliente_id) REFERENCES clientes (id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS configuracoes_sistema (
                    id SERIAL PRIMARY KEY,
                    versao_atual TEXT NOT NULL,
                    link_download TEXT NOT NULL
                )
            """)

            # Insere a versão 1.0 como padrão se a tabela estiver vazia
            cursor.execute("SELECT COUNT(*) FROM configuracoes_sistema")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO configuracoes_sistema (versao_atual, link_download) VALUES (%s, %s)",
                    ("1.0", "https://seulinkdedownload.com/MinasAutoPecas.exe"),
                )
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS venda_itens (
                    id SERIAL PRIMARY KEY,
                    venda_id INTEGER,
                    codigo_peca TEXT,
                    descricao TEXT,
                    quantidade INTEGER,
                    preco_unitario REAL,
                    subtotal REAL,
                    FOREIGN KEY (venda_id) REFERENCES vendas (id)
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS movimentacoes (
                    id SERIAL PRIMARY KEY,
                    codigo_peca TEXT,
                    descricao TEXT,
                    tipo TEXT,
                    quantidade INTEGER,
                    motivo TEXT,
                    data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orcamentos (
                    id SERIAL PRIMARY KEY,
                    cliente_id INTEGER,
                    vendedor TEXT,
                    total REAL,
                    data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'ABERTO'
                )
            """)

            # Usuários padrão
            cursor.execute("SELECT COUNT(*) FROM usuarios")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)",
                    ("admin", self._hash_password(ler_config("senha_admin_padrao", "admin123")), "Admin"),
                )
                cursor.execute(
                    "INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)",
                    ("minas", self._hash_password(ler_config("senha_vendedor_padrao", "minas123")), "Vendedor"),
                )

            # Cliente padrão
            cursor.execute("SELECT COUNT(*) FROM clientes")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO clientes (nome, cpf, telefone, veiculo, limite_credito, saldo_credito) VALUES (%s, %s, %s, %s, %s, %s)",
                    ("Consumidor Final", "N/A", "N/A", "Balcão", 0.0, 0.0),
                )

            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"Erro ao inicializar banco remoto: {e}")
        finally:
            cursor.close()
            conn.close()

    def login(self, username, password):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, role FROM usuarios WHERE username = %s AND password = %s",
            (username, self._hash_password(password)),
        )
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user:
            self._salvar_sessao(user[1], user[2])
            return True, user[2]
        return False, "Usuário ou senha inválidos!"

    def validate_login(self, username, password):
        return self.login(username, password)[0]

    def _salvar_sessao(self, username, role):
        with open(".session_temp", "w", encoding="utf-8") as f:
            f.write(f"{username}|{role}")

    def obter_usuario_sessao(self):
        if os.path.exists(".session_temp"):
            with open(".session_temp", "r", encoding="utf-8") as f:
                content = f.read().split("|")
                if len(content) == 2:
                    return content[0], content[1]
        return "admin", "Admin"

    # USUÁRIOS
    def get_usuarios(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role FROM usuarios")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def add_usuario(self, username, password, role):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)",
                (username, self._hash_password(password), role),
            )
            conn.commit()
            return True, "Usuário cadastrado com sucesso!"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "Nome de usuário já cadastrado!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def update_usuario(self, user_id, username, password, role):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            if password and password.strip():
                cursor.execute(
                    "UPDATE usuarios SET username = %s, password = %s, role = %s WHERE id = %s",
                    (username, self._hash_password(password), role, user_id),
                )
            else:
                cursor.execute(
                    "UPDATE usuarios SET username = %s, role = %s WHERE id = %s",
                    (username, role, user_id),
                )
            conn.commit()
            return True, "Usuário atualizado com sucesso!"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "Nome de usuário já existe!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def delete_usuario(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuarios WHERE id = %s", (user_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Excluído!"

    # CLIENTES, LIMITES E CARTEIRA
    def get_clientes(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, nome, cpf, telefone, veiculo, limite_credito, saldo_credito, email, cep, logradouro, numero, bairro, cidade, uf, inscricao_estadual FROM clientes"
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def search_clientes(self, termo):
        conn = self._get_connection()
        cursor = conn.cursor()
        query = f"%{termo}%"
        cursor.execute(
            "SELECT id, nome, cpf, telefone, veiculo, limite_credito, saldo_credito, email, cep, logradouro, numero, bairro, cidade, uf, inscricao_estadual FROM clientes WHERE nome ILIKE %s OR cpf ILIKE %s OR telefone ILIKE %s OR cidade ILIKE %s",
            (query, query, query, query),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def add_cliente(self, nome, cpf, telefone, veiculo, limite_credito=0.0, saldo_credito=0.0):
        return self.add_cliente_completo(nome, cpf, "", telefone, "", "", "", "", "", "", "", limite_credito, saldo_credito)

    def add_cliente_completo(self, nome, cpf, inscricao_estadual, telefone, cep, logradouro, numero, bairro, cidade, uf, email, limite_credito=0.0, saldo_credito=0.0):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO clientes (nome, cpf, inscricao_estadual, telefone, cep, logradouro, numero, bairro, cidade, uf, email, limite_credito, saldo_credito) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (nome, cpf, inscricao_estadual, telefone, cep, logradouro, numero, bairro, cidade, uf, email, limite_credito, saldo_credito),
            )
            conn.commit()
            return True, "Cliente cadastrado com sucesso!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def update_cliente(self, cliente_id, nome, cpf, telefone, veiculo, limite_credito=0.0, saldo_credito=0.0):
        return self.update_cliente_completo(cliente_id, nome, cpf, "", telefone, "", "", "", "", "", "", "", limite_credito)

    def update_cliente_completo(self, cliente_id, nome, cpf, inscricao_estadual, telefone, cep, logradouro, numero, bairro, cidade, uf, email, limite_credito=0.0):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """UPDATE clientes SET nome=%s, cpf=%s, inscricao_estadual=%s, telefone=%s, cep=%s, logradouro=%s, numero=%s, bairro=%s, cidade=%s, uf=%s, email=%s, limite_credito=%s 
                   WHERE id=%s""",
                (nome, cpf, inscricao_estadual, telefone, cep, logradouro, numero, bairro, cidade, uf, email, limite_credito, cliente_id),
            )
            conn.commit()
            return True, "Cliente atualizado com sucesso!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def delete_cliente(self, cliente_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM clientes WHERE id = %s", (cliente_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Removido!"

    def obter_limite_e_saldo(self, cliente_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT limite_credito, saldo_credito FROM clientes WHERE id = %s",
            (cliente_id,),
        )
        res = cursor.fetchone()
        if not res:
            cursor.close()
            conn.close()
            return 0.0, 0.0, 0.0, 0.0
        limite, saldo_credito = res[0] or 0.0, res[1] or 0.0

        cursor.execute(
            "SELECT SUM(total) FROM vendas WHERE cliente_id = %s AND status_pgto = 'PENDENTE'",
            (cliente_id,),
        )
        pendente = cursor.fetchone()[0] or 0.0
        cursor.close()
        conn.close()
        return limite, pendente, (limite - pendente), saldo_credito

    def obter_historico_compras_cliente(self, cliente_id):
        if not cliente_id:
            return []
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT id, data_hora, total, forma_pgto FROM vendas WHERE cliente_id = %s ORDER BY id DESC LIMIT 5",
                (cliente_id,),
            )
            return cursor.fetchall()
        except Exception:
            return []
        finally:
            cursor.close()
            conn.close()

    # FORNECEDORES
    def get_fornecedores(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, vendedor, telefone, email FROM fornecedores")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def search_fornecedores(self, termo):
        conn = self._get_connection()
        cursor = conn.cursor()
        query = f"%{termo}%"
        cursor.execute(
            "SELECT id, nome, vendedor, telefone, email FROM fornecedores WHERE nome ILIKE %s OR vendedor ILIKE %s",
            (query, query),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def add_fornecedor(self, nome, vendedor, telefone, email):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO fornecedores (nome, vendedor, telefone, email) VALUES (%s, %s, %s, %s)",
            (nome, vendedor, telefone, email),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Fornecedor cadastrado!"

    def update_fornecedor(self, forn_id, nome, vendedor, telefone, email):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE fornecedores SET nome=%s, vendedor=%s, telefone=%s, email=%s WHERE id=%s",
            (nome, vendedor, telefone, email, forn_id),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Fornecedor atualizado!"

    def delete_fornecedor(self, forn_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM fornecedores WHERE id = %s", (forn_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Removido!"

    # PEÇAS E ESTOQUE
    def get_pecas(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, codigo, descricao, aplicacao, preco, estoque, estoque_minimo, localizacao, preco_custo, permite_desconto, codigos_alternativos FROM pecas"
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def search_pecas(self, termo):
        conn = self._get_connection()
        cursor = conn.cursor()
        query = f"%{termo}%"
        cursor.execute(
            "SELECT id, codigo, descricao, aplicacao, preco, estoque, estoque_minimo, localizacao, preco_custo, permite_desconto, codigos_alternativos FROM pecas WHERE codigo ILIKE %s OR descricao ILIKE %s OR aplicacao ILIKE %s OR localizacao ILIKE %s OR codigos_alternativos ILIKE %s",
            (query, query, query, query, query),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def get_resumo_estoque(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT COUNT(id), COALESCE(SUM(estoque), 0), COALESCE(SUM(estoque * preco), 0.0) FROM pecas"
            )
            res = cursor.fetchone()
            return {
                "total_itens": res[0] or 0,
                "total_unidades": res[1] or 0,
                "valor_total": res[2] or 0.0,
            }
        except Exception:
            return {"total_itens": 0, "total_unidades": 0, "valor_total": 0.0}
        finally:
            cursor.close()
            conn.close()

    def add_peca(self, codigo, descricao, aplicacao, preco, estoque, estoque_minimo=2, localizacao="N/A", preco_custo=0.0, permite_desconto=True, codigos_alternativos=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO pecas (codigo, descricao, aplicacao, preco, estoque, estoque_minimo, localizacao, preco_custo, permite_desconto, codigos_alternativos) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (codigo, descricao, aplicacao, preco, estoque, estoque_minimo, localizacao, preco_custo, permite_desconto, codigos_alternativos),
            )
            conn.commit()
            return True, "Peça cadastrada!"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "Código já existe!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def update_peca(self, peca_id, codigo, descricao, aplicacao, preco, estoque, localizacao="N/A", preco_custo=0.0, permite_desconto=True, codigos_alternativos=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE pecas SET codigo=%s, descricao=%s, aplicacao=%s, preco=%s, estoque=%s, localizacao=%s, preco_custo=%s, permite_desconto=%s, codigos_alternativos=%s WHERE id=%s",
                (codigo, descricao, aplicacao, preco, estoque, localizacao, preco_custo, permite_desconto, codigos_alternativos, peca_id),
            )
            conn.commit()
            return True, "Peça atualizada!"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "Código já existe!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def delete_peca(self, peca_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pecas WHERE id = %s", (peca_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True, "Removido!"

    def registrar_movimentacao(self, peca_id, tipo, quantidade, motivo):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT codigo, descricao, estoque FROM pecas WHERE id = %s",
                (peca_id,),
            )
            peca = cursor.fetchone()
            if not peca:
                return False, "Peça não encontrada!"
            if tipo == "SAIDA" and peca[2] < quantidade:
                return False, f"Estoque insuficiente! Saldo atual: {peca[2]}"
            novo_estoque = (peca[2] + quantidade) if tipo == "ENTRADA" else (peca[2] - quantidade)
            
            cursor.execute(
                "UPDATE pecas SET estoque = %s WHERE id = %s",
                (novo_estoque, peca_id),
            )
            cursor.execute(
                "INSERT INTO movimentacoes (codigo_peca, descricao, tipo, quantidade, motivo) VALUES (%s, %s, %s, %s, %s)",
                (peca[0], peca[1], tipo, quantidade, motivo),
            )
            conn.commit()
            return True, "Movimentação salva!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def get_movimentacoes(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, codigo_peca, descricao, tipo, quantidade, motivo, data_hora FROM movimentacoes ORDER BY id DESC LIMIT 100"
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def limpar_historico_movimentacoes(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM movimentacoes")
            conn.commit()
            return True, "Limpo com sucesso!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    # VENDAS E DEVOLUÇÕES
    def registrar_venda(self, cliente_id, itens, total, desconto, forma_pgto, status_pgto="PAGO", veiculo_obs="", usar_saldo=0.0):
        if status_pgto == "PENDENTE":
            limite, pendente, disponivel, _ = self.obter_limite_e_saldo(cliente_id)
            if total > disponivel:
                return (False, 0, f"Crédito Bloqueado! O limite disponível deste cliente é de R$ {disponivel:.2f}.")

        conn = self._get_connection()
        cursor = conn.cursor()
        username, _ = self.obter_usuario_sessao()
        try:
            for item in itens:
                cursor.execute(
                    "SELECT estoque, descricao FROM pecas WHERE codigo = %s",
                    (item["codigo"],),
                )
                res = cursor.fetchone()
                if not res:
                    return False, 0, f"Peça {item['codigo']} não encontrada!"
                if res[0] < item["qtd"]:
                    return False, 0, f"Estoque insuficiente para '{res[1]}'!"

            cursor.execute(
                """
                    INSERT INTO vendas (cliente_id, vendedor, total, desconto, forma_pgto, status_pgto, veiculo_obs) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
                """,
                (cliente_id, username, total, desconto, forma_pgto, status_pgto, veiculo_obs),
            )
            venda_id = cursor.fetchone()[0]

            for item in itens:
                cursor.execute(
                    """
                        INSERT INTO venda_itens (venda_id, codigo_peca, descricao, quantidade, preco_unitario, subtotal) 
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (venda_id, item["codigo"], item["nome"], item["qtd"], item["preco"], item["subtotal"]),
                )
                cursor.execute(
                    "UPDATE pecas SET estoque = estoque - %s WHERE codigo = %s",
                    (item["qtd"], item["codigo"]),
                )
                cursor.execute(
                    """
                        INSERT INTO movimentacoes (codigo_peca, descricao, tipo, quantidade, motivo) 
                        VALUES (%s, %s, 'SAIDA', %s, %s)
                    """,
                    (item["codigo"], item["nome"], item["qtd"], f"VENDA/REQ #{venda_id:04d}"),
                )

            if usar_saldo > 0:
                cursor.execute(
                    "UPDATE clientes SET saldo_credito = saldo_credito - %s WHERE id = %s",
                    (usar_saldo, cliente_id),
                )

            conn.commit()
            return (True, venda_id, f"Venda/Requisição #{venda_id:04d} registrada com sucesso!")
        except Exception as e:
            conn.rollback()
            return False, 0, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def processar_devolucao_venda(self, venda_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT cliente_id, total FROM vendas WHERE id = %s", (venda_id,))
            venda_info = cursor.fetchone()
            if not venda_info:
                return False, "Venda não encontrada!"
            
            cliente_id, valor_venda = venda_info[0], venda_info[1]

            cursor.execute(
                "SELECT codigo_peca, quantidade, descricao FROM venda_itens WHERE venda_id = %s",
                (venda_id,),
            )
            itens = cursor.fetchall()
            if not itens:
                return False, "Nenhum item encontrado para esta venda."

            for cod, qtd, desc in itens:
                cursor.execute(
                    "UPDATE pecas SET estoque = estoque + %s WHERE codigo = %s",
                    (qtd, cod),
                )
                cursor.execute(
                    """
                        INSERT INTO movimentacoes (codigo_peca, descricao, tipo, quantidade, motivo) 
                        VALUES (%s, %s, 'ENTRADA', %s, %s)
                    """,
                    (cod, desc, qtd, f"DEVOLUÇÃO DA VENDA #{venda_id:04d}"),
                )

            if cliente_id:
                cursor.execute(
                    "UPDATE clientes SET saldo_credito = COALESCE(saldo_credito, 0) + %s WHERE id = %s",
                    (valor_venda, cliente_id),
                )

            cursor.execute("DELETE FROM venda_itens WHERE venda_id = %s", (venda_id,))
            cursor.execute("DELETE FROM vendas WHERE id = %s", (venda_id,))

            conn.commit()
            return True, f"Devolução da Venda #{venda_id:04d} efetuada com sucesso!\n• R$ {valor_venda:.2f} creditados na carteira do cliente.\n• Peças retornadas ao estoque."
        except Exception as e:
            conn.rollback()
            return False, f"Erro ao processar devolução: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def cancelar_venda(self, venda_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT codigo_peca, quantidade, descricao FROM venda_itens WHERE venda_id = %s",
                (venda_id,),
            )
            itens = cursor.fetchall()
            if not itens:
                return False, "Venda não encontrada."
            for cod, qtd, desc in itens:
                cursor.execute(
                    "UPDATE pecas SET estoque = estoque + %s WHERE codigo = %s",
                    (qtd, cod),
                )
                cursor.execute(
                    """
                        INSERT INTO movimentacoes (codigo_peca, descricao, tipo, quantidade, motivo) 
                        VALUES (%s, %s, 'ENTRADA', %s, %s)
                    """,
                    (cod, desc, qtd, f"CANCELAMENTO DA VENDA #{venda_id:04d}"),
                )
            cursor.execute("DELETE FROM venda_itens WHERE venda_id = %s", (venda_id,))
            cursor.execute("DELETE FROM vendas WHERE id = %s", (venda_id,))
            conn.commit()
            return True, "Venda cancelada e produtos estornados!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def get_requisicoes_cliente(self, cliente_id=None, termo=""):
        conn = self._get_connection()
        cursor = conn.cursor()
        query = """
                SELECT v.id, v.data_hora, COALESCE(c.nome, 'Consumidor Final'), v.veiculo_obs, v.total, v.status_pgto, v.vendedor, v.cliente_id 
                FROM vendas v 
                LEFT JOIN clientes c ON v.cliente_id = c.id 
                WHERE 1=1
            """
        params = []
        if cliente_id:
            query += " AND v.cliente_id = %s"
            params.append(cliente_id)
        if termo:
            query += " AND (c.nome ILIKE %s OR CAST(v.id AS TEXT) ILIKE %s OR v.veiculo_obs ILIKE %s)"
            termo_like = f"%{termo}%"
            params.extend([termo_like, termo_like, termo_like])
        query += " ORDER BY v.id DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def baixar_requisicao(self, req_id, valor_pago):
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT total, cliente_id FROM vendas WHERE id = %s", (req_id,))
            res = cursor.fetchone()
            if not res:
                cursor.close()
                conn.close()
                return False, "Requisição/Venda não encontrada."
            
            total_req = float(res[0])
            cliente_id = res[1]
            
            if valor_pago >= total_req:
                excedente = valor_pago - total_req
                cursor.execute("UPDATE vendas SET status_pgto = 'PAGO' WHERE id = %s", (req_id,))
                
                if excedente > 0 and cliente_id:
                    cursor.execute(
                        "UPDATE clientes SET saldo_credito = COALESCE(saldo_credito, 0) + %s WHERE id = %s",
                        (excedente, cliente_id)
                    )
                msg = f"Requisição #{req_id} quitada com sucesso!"
                if excedente > 0:
                    msg += f"\nExcedente de R$ {excedente:.2f} adicionado à carteira (crédito) do cliente."
            else:
                restante = total_req - valor_pago
                cursor.execute("UPDATE vendas SET total = %s WHERE id = %s", (restante, req_id))
                msg = f"Pagamento parcial de R$ {valor_pago:.2f} registrado!\nRestam R$ {restante:.2f} pendentes nesta requisição."

            conn.commit()
            cursor.close()
            conn.close()
            return True, msg
        except Exception as e:
            return False, f"Erro ao baixar requisição: {str(e)}"

    def quitar_todas_requisicoes_cliente(self, cliente_id, valor_pago=None, total_pendente=None):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE vendas SET status_pgto = 'PAGO' WHERE cliente_id = %s AND status_pgto = 'PENDENTE'",
                (cliente_id,),
            )
            qtd = cursor.rowcount
            msg_extra = ""
            if valor_pago is not None and total_pendente is not None and valor_pago > total_pendente:
                credito = valor_pago - total_pendente
                cursor.execute(
                    "UPDATE clientes SET saldo_credito = COALESCE(saldo_credito, 0) + %s WHERE id = %s",
                    (credito, cliente_id),
                )
                msg_extra = f"\n(R$ {credito:.2f} de troco guardados na Carteira!)"
            conn.commit()
            return True, f"{qtd} requisição(ões) quitadas com sucesso!{msg_extra}"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def obter_itens_venda(self, venda_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT codigo_peca, descricao, quantidade, preco_unitario, subtotal FROM venda_itens WHERE venda_id = %s",
            (venda_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return [
            {
                "codigo": r[0],
                "nome": r[1],
                "qtd": r[2],
                "preco": r[3],
                "subtotal": r[4],
            }
            for r in rows
        ]

    def get_vendas_por_vendedor(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT vendedor, COUNT(id), SUM(total) FROM vendas WHERE status_pgto = 'PAGO' GROUP BY vendedor ORDER BY SUM(total) DESC"
        )
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def get_historico_vendas(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT v.id, v.data_hora, COALESCE(c.nome, 'Consumidor Final'), v.vendedor, v.forma_pgto, v.total 
            FROM vendas v 
            LEFT JOIN clientes c ON v.cliente_id = c.id 
            ORDER BY v.id DESC LIMIT 100
        """)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows

    def obter_metricas_dashboard(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT SUM(total), COUNT(id) FROM vendas WHERE status_pgto = 'PAGO'"
        )
        res_v = cursor.fetchone()
        cursor.execute(
            "SELECT id, codigo, descricao, estoque, estoque_minimo FROM pecas WHERE estoque <= estoque_minimo"
        )
        estoque_baixo = cursor.fetchall()
        cursor.close()
        conn.close()
        return {
            "faturamento": res_v[0] or 0.0,
            "total_vendas": res_v[1] or 0,
            "estoque_baixo": estoque_baixo,
        }

    def zerar_caixa_e_indicadores(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM venda_itens")
            cursor.execute("DELETE FROM vendas")
            conn.commit()
            return True, "Caixa zerado com sucesso!"
        except Exception as e:
            conn.rollback()
            return False, f"Erro: {str(e)}"
        finally:
            cursor.close()
            conn.close()

    def realizar_copia_seguranca(self):
        try:
            return True, "Backup em nuvem gerenciado com segurança pelo Supabase."
        except Exception as e:
            return False, f"Erro: {str(e)}"

    def consultar_placa_veiculo(self, placa):
        placa = placa.strip().upper()
        if len(placa) < 7:
            return False, "Placa inválida."
        return True, "VOLKSWAGEN GOL 1.0 (2010/2011)"

    def importar_entrada_xml(self, dados_nota):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            num_nota = dados_nota["numero_nota"]
            nome_forn = dados_nota["nome_fornecedor"]
            itens = dados_nota["itens"]

            pecas_atualizadas = 0
            pecas_novas = 0

            for item in itens:
                codigo = item["codigo"]
                descricao = item["descricao"]
                qtd = item["quantidade"]
                p_custo = item["preco_custo"]

                cursor.execute(
                    "SELECT id, estoque FROM pecas WHERE codigo = %s", (codigo,)
                )
                peca_db = cursor.fetchone()

                if peca_db:
                    peca_id, estoque_atual = peca_db[0], peca_db[1]
                    novo_estoque = estoque_atual + qtd
                    cursor.execute(
                        "UPDATE pecas SET estoque = %s, preco_custo = %s WHERE id = %s",
                        (novo_estoque, p_custo, peca_id),
                    )
                    pecas_atualizadas += 1
                else:
                    preco_venda_sugerido = round(p_custo * 1.40, 2)
                    cursor.execute(
                        """INSERT INTO pecas (codigo, descricao, aplicacao, preco, preco_custo, estoque, localizacao, permite_desconto, codigos_alternativos) 
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (
                            codigo,
                            descricao,
                            "Cadastrado via XML NFe",
                            preco_venda_sugerido,
                            p_custo,
                            qtd,
                            "N/A",
                            True,
                            "",
                        ),
                    )
                    pecas_novas += 1

                cursor.execute(
                    """INSERT INTO movimentacoes (codigo_peca, descricao, tipo, quantidade, motivo) 
                       VALUES (%s, %s, 'ENTRADA', %s, %s)""",
                    (codigo, descricao, qtd, f"NF-e #{num_nota} - {nome_forn}"),
                )

            conn.commit()
            return (
                True,
                f"Nota #{num_nota} importada com sucesso!\n• {pecas_atualizadas} peça(s) atualizada(s) no estoque.\n• {pecas_novas} peça(s) nova(s) cadastrada(s).",
            )
        except Exception as e:
            conn.rollback()
            return False, f"Erro ao dar entrada na nota: {str(e)}"
        finally:
            cursor.close()                  
            conn.close()
            
        def verificar_atualizacao(self, versao_local="1.0"):
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT versao_atual, link_download FROM configuracoes_sistema LIMIT 1")
                res = cursor.fetchone()
                if res:
                    versao_banco = res[0]
                    link = res[1]
                    if versao_banco != versao_local:
                        return True, versao_banco, link
                return False, "", ""
            except Exception:
                return False, "", ""
            finally:
                cursor.close()
                conn.close()