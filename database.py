import os
from datetime import datetime
import psycopg2

# URL de conexão oficial do Supabase para o Projeto Sistema Minas
from configuracao import ler_config

# Definida no config.json (chave "database_url_dados", ou "database_url") ou em variável de ambiente
DATABASE_URL = ler_config("database_url_dados") or ler_config("database_url")

def conectar():
    """Cria e retorna uma conexão com o banco de dados PostgreSQL no Supabase."""
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def migrar_banco():
    """Realiza migrações automáticas de colunas se necessário no PostgreSQL."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        # Migração da tabela fornecedores (renomeia cnpj para vendedor se aplicável)
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='fornecedores'
        """)
        colunas_forn = [col[0] for col in cursor.fetchall()]
        if "cnpj" in colunas_forn and "vendedor" not in colunas_forn:
            cursor.execute("ALTER TABLE fornecedores RENAME COLUMN cnpj TO vendedor")

        # Migração da tabela vendas (adiciona status_pagamento e veiculo_obs se não existirem)
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='vendas'
        """)
        colunas_vendas = [col[0] for col in cursor.fetchall()]
        if "status_pagamento" not in colunas_vendas:
            cursor.execute("ALTER TABLE vendas ADD COLUMN status_pagamento TEXT DEFAULT 'PAGO'")
        if "veiculo_obs" not in colunas_vendas:
            cursor.execute("ALTER TABLE vendas ADD COLUMN veiculo_obs TEXT DEFAULT ''")

        conn.commit()
    except Exception as e:
        print(f"Aviso de migração: {e}")
    finally:
        cursor.close()
        conn.close()

def criar_tabelas():
    """Cria as tabelas estruturadas do sistema no Supabase se ainda não existirem."""
    conn = conectar()
    cursor = conn.cursor()
    
    # Tabela de Usuários
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'Vendedor'
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)", ("admin", "admin", "Admin"))
        cursor.execute("INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)", ("minas", ler_config("senha_vendedor_padrao", "minas123"), "Vendedor"))

    # Tabela de Fornecedores (criada antes de pecas por conta da chave estrangeira)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fornecedores (
            id SERIAL PRIMARY KEY,
            nome TEXT NOT NULL,
            vendedor TEXT,
            telefone TEXT,
            email TEXT
        )
    """)

    # Tabela de Peças / Estoque
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pecas (
            id SERIAL PRIMARY KEY,
            nome TEXT NOT NULL,
            codigo TEXT UNIQUE NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 0,
            preco_custo REAL DEFAULT 0.0,
            preco_venda REAL NOT NULL DEFAULT 0.0,
            estoque_minimo INTEGER DEFAULT 5,
            fornecedor_id INTEGER,
            FOREIGN KEY (fornecedor_id) REFERENCES fornecedores(id)
        )
    """)

    # Tabela de Clientes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id SERIAL PRIMARY KEY,
            nome TEXT NOT NULL,
            cpf_cnpj TEXT,
            telefone TEXT,
            veiculo TEXT
        )
    """)

    # Tabela de Vendas / Requisições
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vendas (
            id SERIAL PRIMARY KEY,
            cliente_id INTEGER,
            data_venda TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total REAL NOT NULL,
            desconto REAL DEFAULT 0.0,
            forma_pagamento TEXT NOT NULL,
            vendedor TEXT NOT NULL,
            status_pagamento TEXT DEFAULT 'PAGO',
            veiculo_obs TEXT DEFAULT '',
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        )
    """)

    # Tabela de Itens pertencentes a cada Venda
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS itens_venda (
            id SERIAL PRIMARY KEY,
            venda_id INTEGER NOT NULL,
            peca_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            FOREIGN KEY (venda_id) REFERENCES vendas(id),
            FOREIGN KEY (peca_id) REFERENCES pecas(id)
        )
    """)

    # Tabela de Movimentações
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimentacoes (
            id SERIAL PRIMARY KEY,
            peca_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            motivo TEXT,
            data_movimentacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (peca_id) REFERENCES pecas(id)
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()

    migrar_banco()

# =====================================================================
# FUNÇÕES DE VENDAS / REQUISIÇÕES / CONTAS
# =====================================================================
def registrar_venda_banco(cliente_id, itens, total, desconto, forma_pagamento, vendedor, status_pagamento="PAGO", veiculo_obs=""):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO vendas (cliente_id, total, desconto, forma_pagamento, vendedor, status_pagamento, veiculo_obs)
            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
        """, (cliente_id, total, desconto, forma_pagamento, vendedor, status_pagamento, veiculo_obs))
        venda_id = cursor.fetchone()[0]

        for item in itens:
            codigo_peca = item['codigo']
            qtd_vendida = item['qtd']
            preco_un = item['preco']

            cursor.execute("SELECT id, quantidade, nome FROM pecas WHERE codigo = %s", (codigo_peca,))
            peca_dados = cursor.fetchone()
            if not peca_dados:
                conn.rollback()
                return False, 0, f"Peça {codigo_peca} não encontrada no cadastro."
            
            peca_id, estoque_atual, peca_nome = peca_dados

            if estoque_atual < qtd_vendida:
                conn.rollback()
                return False, 0, f"Estoque insuficiente para '{peca_nome}'. Saldo atual: {estoque_atual} un."

            novo_estoque = estoque_atual - qtd_vendida
            cursor.execute("UPDATE pecas SET quantidade = %s WHERE id = %s", (novo_estoque, peca_id))
            
            cursor.execute("""
                INSERT INTO itens_venda (venda_id, peca_id, quantidade, preco_unitario)
                VALUES (%s, %s, %s, %s)
            """, (venda_id, peca_id, qtd_vendida, preco_un))

            motivo_txt = f"REQUISIÇÃO #{venda_id:04d}" if status_pagamento == "PENDENTE" else f"VENDA #{venda_id:04d}"
            cursor.execute("""
                INSERT INTO movimentacoes (peca_id, tipo, quantidade, motivo)
                VALUES (%s, 'SAIDA', %s, %s)
            """, (peca_id, qtd_vendida, motivo_txt))

        conn.commit()
        lbl_tipo = "Requisição" if status_pagamento == "PENDENTE" else "Venda"
        return True, venda_id, f"{lbl_tipo} #{venda_id:04d} concluída com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, 0, f"Erro ao processar: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def estornar_e_cancelar_venda(venda_id):
    """Devolve os produtos ao estoque e remove a venda do faturamento e relatórios."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT peca_id, quantidade FROM itens_venda WHERE venda_id = %s", (venda_id,))
        itens = cursor.fetchall()
        
        if not itens:
            return False, "Venda não encontrada ou sem itens registrados."

        for peca_id, qtd in itens:
            cursor.execute("UPDATE pecas SET quantidade = quantidade + %s WHERE id = %s", (qtd, peca_id))
            cursor.execute("""
                INSERT INTO movimentacoes (peca_id, tipo, quantidade, motivo)
                VALUES (%s, 'ENTRADA', %s, %s)
            """, (peca_id, qtd, f"DEVOLUÇÃO / CANCELAMENTO VENDA #{venda_id:04d}"))

        cursor.execute("DELETE FROM itens_venda WHERE venda_id = %s", (venda_id,))
        cursor.execute("DELETE FROM vendas WHERE id = %s", (venda_id,))

        conn.commit()
        return True, f"Venda/Requisição #{venda_id:04d} cancelada! Itens estornados para o estoque."
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao estornar venda: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def listar_requisicoes_cliente_banco(cliente_id=None, termo=""):
    """Busca requisições pendentes e pagas com filtro por cliente ou pesquisa rápida."""
    conn = conectar()
    cursor = conn.cursor()
    
    query = """
        SELECT v.id, v.data_venda, COALESCE(c.nome, 'Consumidor Final'), v.veiculo_obs, 
               v.total, v.status_pagamento, v.vendedor, v.cliente_id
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
    reqs = cursor.fetchall()
    cursor.close()
    conn.close()
    return reqs

def baixar_requisicao_banco(venda_id):
    """Marca uma requisição como PAGA."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE vendas SET status_pagamento = 'PAGO' WHERE id = %s", (venda_id,))
        conn.commit()
        return True, f"Requisição #{venda_id:04d} quitada com sucesso!"
    except Exception as e:
        return False, f"Erro ao dar baixa: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def quitar_todas_requisicoes_cliente(cliente_id):
    """Quita todas as pendências quinzenais de um cliente específico."""
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE vendas SET status_pagamento = 'PAGO' WHERE cliente_id = %s AND status_pagamento = 'PENDENTE'", (cliente_id,))
        qtd = cursor.rowcount
        conn.commit()
        return True, f"Faturamento quitado! {qtd} requisição(ões) foram marcadas como PAGAS."
    except Exception as e:
        return False, f"Erro ao quitar faturamento: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def obter_itens_venda_banco(venda_id):
    """Retorna os itens de uma venda/requisição específica para reimpressão."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.codigo, p.nome, iv.quantidade, iv.preco_unitario, (iv.quantidade * iv.preco_unitario) as subtotal
        FROM itens_venda iv
        JOIN pecas p ON iv.peca_id = p.id
        WHERE iv.venda_id = %s
    """, (venda_id,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    itens = []
    for r in rows:
        itens.append({
            "codigo": r[0],
            "nome": r[1],
            "qtd": r[2],
            "preco": r[3],
            "subtotal": r[4]
        })
    return itens

def cadastrar_usuario_banco(username, password, role="Vendedor"):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO usuarios (username, password, role) VALUES (%s, %s, %s)", (username, password, role))
        conn.commit()
        return True, f"Usuário '{username}' cadastrado com sucesso!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Erro: Este nome de usuário já existe."
    except Exception as e:
        conn.rollback()
        return False, f"Erro: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def listar_usuarios_banco():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role FROM usuarios ORDER BY id ASC")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return users

def atualizar_usuario_banco(id_user, username, password, role):
    conn = conectar()
    cursor = conn.cursor()
    try:
        if password and password.strip():
            cursor.execute("UPDATE usuarios SET username = %s, password = %s, role = %s WHERE id = %s", (username, password, role, id_user))
        else:
            cursor.execute("UPDATE usuarios SET username = %s, role = %s WHERE id = %s", (username, role, id_user))
        conn.commit()
        return True, f"Usuário '{username}' atualizado com sucesso!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Erro: Este nome de usuário já pertence a outra conta."
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao atualizar usuário: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def excluir_usuario_banco(id_user):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM usuarios WHERE id = %s", (id_user,))
        conn.commit()
        return True, "Usuário removido com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao remover usuário: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def cadastrar_peca(nome, codigo, quantidade, preco_custo, preco_venda):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO pecas (nome, codigo, quantidade, preco_custo, preco_venda) VALUES (%s, %s, %s, %s, %s)", (nome, codigo, quantidade, preco_custo, preco_venda))
        conn.commit()
        return True, "Peça cadastrada com sucesso!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Erro: O código (SKU) informado já está em uso."
    except Exception as e:
        conn.rollback()
        return False, f"Erro: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def listar_pecas():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT id, codigo, nome, '', preco_venda, quantidade FROM pecas ORDER BY id DESC")
    pecas = cursor.fetchall()
    cursor.close()
    conn.close()
    return pecas

def buscar_pecas(termo):
    conn = conectar()
    cursor = conn.cursor()
    termo_busca = f"%{termo}%"
    cursor.execute("SELECT id, codigo, nome, '', preco_venda, quantidade FROM pecas WHERE nome ILIKE %s OR codigo ILIKE %s ORDER BY id DESC", (termo_busca, termo_busca))
    pecas = cursor.fetchall()
    cursor.close()
    conn.close()
    return pecas

def atualizar_peca(id_peca, nome, codigo, quantidade, preco_custo, preco_venda):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE pecas SET nome = %s, codigo = %s, quantidade = %s, preco_custo = %s, preco_venda = %s WHERE id = %s", (nome, codigo, quantidade, preco_custo, preco_venda, id_peca))
        conn.commit()
        return True, "Peça atualizada com sucesso!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "Erro: O código informado já pertence a outra peça ativa."
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao atualizar peça: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def excluir_peca(id_peca):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM pecas WHERE id = %s", (id_peca,))
        conn.commit()
        return True, "Peça excluída com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao excluir peça: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def obter_resumo_estoque_banco():
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(id), COALESCE(SUM(quantidade), 0), COALESCE(SUM(quantidade * preco_venda), 0.0) FROM pecas")
        res = cursor.fetchone()
        return {"total_itens": res[0] or 0, "total_unidades": res[1] or 0, "valor_total": res[2] or 0.0}
    except Exception as e:
        return {"total_itens": 0, "total_unidades": 0, "valor_total": 0.0}
    finally:
        cursor.close()
        conn.close()

def registrar_movimentacao(peca_id, tipo, quantidade, motivo=""):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT quantidade FROM pecas WHERE id = %s", (peca_id,))
        res = cursor.fetchone()
        if not res:
            return False, "Peça não localizada."
        qtd_atual = res[0]
        if tipo == "SAIDA" and qtd_atual < quantidade:
            return False, f"Estoque insuficiente! Saldo atual: {qtd_atual} un."

        nova_qtd = qtd_atual + quantidade if tipo == "ENTRADA" else qtd_atual - quantidade
        cursor.execute("UPDATE pecas SET quantidade = %s WHERE id = %s", (nova_qtd, peca_id))
        cursor.execute("INSERT INTO movimentacoes (peca_id, tipo, quantidade, motivo) VALUES (%s, %s, %s, %s)", (peca_id, tipo, quantidade, motivo))
        conn.commit()
        return True, f"Movimentação registrada! Novo saldo: {nova_qtd} un."
    except Exception as e:
        conn.rollback()
        return False, f"Erro na movimentação: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def listar_movimentacoes():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT m.id, p.codigo, p.nome, m.tipo, m.quantidade, m.motivo, m.data_movimentacao FROM movimentacoes m JOIN pecas p ON m.peca_id = p.id ORDER BY m.id DESC")
    movs = cursor.fetchall()
    cursor.close()
    conn.close()
    return movs

def limpar_historico_movimentacoes_banco():
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM movimentacoes")
        conn.commit()
        return True, "Histórico de movimentações limpo com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro ao limpar histórico: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def obter_vendas_por_vendedor_banco():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT vendedor, COUNT(id) as total_pedidos, SUM(total) as faturamento_total FROM vendas WHERE status_pagamento = 'PAGO' GROUP BY vendedor ORDER BY faturamento_total DESC")
    res = cursor.fetchall()
    cursor.close()
    conn.close()
    return res

def obter_historico_vendas_detalhado_banco():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT v.id, v.data_venda, COALESCE(c.nome, 'Consumidor Final'), v.vendedor, v.forma_pagamento, v.total FROM vendas v LEFT JOIN clientes c ON v.cliente_id = c.id ORDER BY v.id DESC")
    vendas = cursor.fetchall()
    cursor.close()
    conn.close()
    return vendas

def obter_metricas_dashboard_banco():
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT SUM(total) FROM vendas WHERE status_pagamento = 'PAGO'")
        faturamento = cursor.fetchone()[0] or 0.0

        cursor.execute("SELECT COUNT(*) FROM vendas WHERE status_pagamento = 'PAGO'")
        total_vendas = cursor.fetchone()[0] or 0

        cursor.execute("SELECT id, codigo, nome, quantidade, estoque_minimo FROM pecas WHERE quantidade <= estoque_minimo")
        estoque_baixo = cursor.fetchall()

        return {"faturamento": faturamento, "total_vendas": total_vendas, "estoque_baixo": estoque_baixo}
    except Exception as e:
        return {"erro": str(e)}
    finally:
        cursor.close()
        conn.close()

def atualizar_cliente(id_cliente, nome, cpf_cnpj, telefone, veiculo):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE clientes SET nome = %s, cpf_cnpj = %s, telefone = %s, veiculo = %s WHERE id = %s", (nome, cpf_cnpj, telefone, veiculo, id_cliente))
        conn.commit()
        return True, "Cliente atualizado com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def excluir_cliente(id_cliente):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM clientes WHERE id = %s", (id_cliente,))
        conn.commit()
        return True, "Cliente excluído com sucesso!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def buscar_clientes_banco(termo):
    conn = conectar()
    cursor = conn.cursor()
    termo_busca = f"%{termo}%"
    cursor.execute("SELECT id, nome, cpf_cnpj, telefone, veiculo FROM clientes WHERE nome ILIKE %s OR cpf_cnpj ILIKE %s OR telefone ILIKE %s OR veiculo ILIKE %s ORDER BY id DESC", (termo_busca, termo_busca, termo_busca, termo_busca))
    clientes = cursor.fetchall()
    cursor.close()
    conn.close()
    return clientes

def gerenciar_fornecedor_banco(acao, id_forn=None, nome=None, vendedor=None, telefone=None, email=None, termo=None):
    conn = conectar()
    cursor = conn.cursor()
    try:
        if acao == "CRIAR":
            cursor.execute("INSERT INTO fornecedores (nome, vendedor, telefone, email) VALUES (%s, %s, %s, %s)", (nome, vendedor, telefone, email))
            conn.commit()
            return True, "Fornecedor cadastrado com sucesso!"
        elif acao == "LISTAR":
            cursor.execute("SELECT id, nome, vendedor, telefone, email FROM fornecedores ORDER BY id DESC")
            res = cursor.fetchall()
            cursor.close()
            conn.close()
            return res
        elif acao == "BUSCAR":
            termo_busca = f"%{termo}%"
            cursor.execute("SELECT id, nome, vendedor, telefone, email FROM fornecedores WHERE nome ILIKE %s OR vendedor ILIKE %s ORDER BY id DESC", (termo_busca, termo_busca))
            res = cursor.fetchall()
            cursor.close()
            conn.close()
            return res
        elif acao == "ATUALIZAR":
            cursor.execute("UPDATE fornecedores SET nome=%s, vendedor=%s, telefone=%s, email=%s WHERE id=%s", (nome, vendedor, telefone, email, id_forn))
            conn.commit()
            return True, "Fornecedor atualizado!"
        elif acao == "DELETAR":
            cursor.execute("DELETE FROM fornecedores WHERE id=%s", (id_forn,))
            conn.commit()
            return True, "Fornecedor excluído!"
    except Exception as e:
        conn.rollback()
        return False, f"Erro fornecedor: {str(e)}"
    finally:
        cursor.close()
        conn.close()

def realizar_backup_banco():
    """No banco em nuvem, o backup é gerido automaticamente pelo Supabase, mas mantemos a função para compatibilidade."""
    try:
        return True, "Backup em nuvem gerenciado com segurança pelo Supabase."
    except Exception as e:
        return False, f"Erro no backup: {str(e)}"

# Inicializa as tabelas na nuvem automaticamente ao importar o arquivo
criar_tabelas()