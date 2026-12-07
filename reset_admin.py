import hashlib
import psycopg2

# Mesma string de conexão do Supabase que configuramos no auth.py
from configuracao import ler_config
DATABASE_URL = ler_config("database_url")

def resetar_admin_supabase():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        # Gera o hash SHA-256 para a senha 'admin123'
        hashed_pwd = hashlib.sha256("admin123".encode("utf-8")).hexdigest()
        
        # Tenta atualizar o usuário admin se ele já existir
        cursor.execute("UPDATE usuarios SET password = %s, role = 'Admin' WHERE username = 'admin'", (hashed_pwd,))
        
        if cursor.rowcount == 0:
            # Se não existir, insere um novo
            cursor.execute(
                "INSERT INTO usuarios (username, password, role) VALUES ('admin', %s, 'Admin')",
                (hashed_pwd,)
            )
            print("Usuário 'admin' criado com sucesso no Supabase!")
        else:
            print("Senha do usuário 'admin' redefinida para 'admin123' com sucesso no Supabase!")
            
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Erro ao conectar ou atualizar no Supabase: {e}")

if __name__ == "__main__":
    resetar_admin_supabase()