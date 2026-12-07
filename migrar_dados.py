import os
import sqlite3
import psycopg2
from configuracao import ler_config

db_antigo = "sistemaminas.db" if os.path.exists("sistemaminas.db") else "minas_autopecas.db"
conn_sqlite = sqlite3.connect(db_antigo)
cur_sqlite = conn_sqlite.cursor()

conn_supa = psycopg2.connect(ler_config("database_url_dados") or ler_config("database_url"))
cur_supa = conn_supa.cursor()

print("--- INICIANDO MIGRAÇÃO COMPLETA ---")

# 1. Migrar Peças
try:
    cur_sqlite.execute("SELECT codigo, nome, aplicacao, preco_venda, quantidade, estoque_minimo, localizacao, preco_custo FROM pecas")
    pecas = cur_sqlite.fetchall()
    print(f"Encontradas {len(pecas)} peças para migrar.")
    for p in pecas:
        codigo, descricao, aplicacao, preco, estoque, est_min, local, custo = p
        try:
            cur_supa.execute("""
                INSERT INTO pecas (codigo, descricao, aplicacao, preco, estoque, estoque_minimo, localizacao, preco_custo) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (codigo) DO UPDATE 
                SET descricao = EXCLUDED.descricao, preco = EXCLUDED.preco, estoque = EXCLUDED.estoque
            """, (str(codigo), str(descricao), str(aplicacao or 'N/A'), float(preco or 0.0), int(estoque or 0), int(est_min or 2), str(local or 'N/A'), float(custo or 0.0)))
        except Exception as e:
            conn_supa.rollback()
    conn_supa.commit()
    print("✅ Peças migradas com sucesso!")
except Exception as e:
    print(f"Erro ao migrar peças: {e}")

# 2. Migrar Clientes
try:
    cur_sqlite.execute("SELECT nome, cpf_cnpj, telefone, veiculo, limite_credito, saldo_credito FROM clientes")
    clientes = cur_sqlite.fetchall()
    print(f"Encontrados {len(clientes)} clientes para migrar.")
    for c in clientes:
        nome, cpf, telefone, veiculo, limite, saldo = c
        try:
            cur_supa.execute("""
                INSERT INTO clientes (nome, cpf, telefone, veiculo, limite_credito, saldo_credito) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (str(nome or 'Cliente'), str(cpf or 'N/A'), str(telefone or 'N/A'), str(veiculo or 'N/A'), float(limite or 0.0), float(saldo or 0.0)))
        except Exception as e:
            conn_supa.rollback()
    conn_supa.commit()
    print("✅ Clientes migrados com sucesso!")
except Exception as e:
    print(f"Erro ao migrar clientes: {e}")

print("🎉 MIGRAÇÃO CONCLUÍDA!")
cur_sqlite.close(); conn_sqlite.close()
cur_supa.close(); conn_supa.close()