import os
import sys
import threading
import urllib.request
import subprocess
from tkinter import messagebox
import customtkinter as ctk

from login import LoginFrame
from dashboard import DashboardFrame
from auth import AuthManager # Necessário para verificar a versão

# Defina a versão atual do executável gerado
VERSAO_LOCAL = "1.0"

def iniciar_atualizacao(link_download, janela_atual):
    """Executa o download e a substituição do .exe em segundo plano."""
    def processo_update():
        nome_atual = os.path.basename(sys.executable)
        
        # Proteção: só atualiza se for o executável compilado (.exe)
        if not getattr(sys, 'frozen', False):
            print("A rodar no VS Code. A atualização só ocorre no .exe final.")
            janela_atual.title("SISTEMA MINAS") # Restaura o título
            return

        nome_novo = "MinasAutoPecas_Atualizado.exe"
        nome_script = "atualizador.bat"
        
        try:
            # 1. Faz o download do novo arquivo .exe
            urllib.request.urlretrieve(link_download, nome_novo)
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao baixar a atualização:\n{e}")
            janela_atual.title("SISTEMA MINAS")
            return

        # 2. Cria o script .bat para deletar o antigo e renomear o novo
        conteudo_bat = f"""@echo off
timeout /t 2 /nobreak >nul
del "{nome_atual}"
ren "{nome_novo}" "{nome_atual}"
start "" "{nome_atual}"
del "%~f0"
"""
        with open(nome_script, "w") as file:
            file.write(conteudo_bat)
        
        # 3. Executa o .bat como um processo totalmente novo e independente do PyInstaller
        subprocess.Popen(
            ["cmd.exe", "/c", nome_script], 
            creationflags=0x00000008 | subprocess.CREATE_NO_WINDOW
        )
        
        # 4. Mata o sistema atual imediatamente (não usa sys.exit) para o .bat poder substituir o .exe
        os._exit(0)

    # O popup com o nome correto
    resposta = messagebox.askyesno(
        "SISTEMA MINAS", 
        "Existem Novas Atualizações. Deseja Instalar agora?"
    )
    
    if resposta:
        janela_atual.title("A transferir atualização... Por favor, aguarde.")
        threading.Thread(target=processo_update).start()


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configurações globais da janela principal
        self.title("SISTEMA MINAS")
        
        # Guardar a referência da tela atual
        self.current_frame = None
        
        # Iniciar diretamente na tela de login
        self.show_login()

    def _center_window(self, width, height):
        """Centraliza a janela dinamicamente com base no tamanho da tela."""
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _clear_frame(self):
        """Remove a tela atual da memória se ela existir."""
        if self.current_frame is not None:
            self.current_frame.destroy()

    def show_login(self):
        """Carrega o frame de login de forma centralizada e visível."""
        self._clear_frame()
        
        self.resizable(False, False)
        self._center_window(400, 500)
        
        # Configuração de Grid da própria janela para o Login
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Instancia o Frame de Login
        self.current_frame = LoginFrame(parent=self, on_login_success=self.show_dashboard)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_dashboard(self, username):
        """Carrega o frame do Dashboard expandindo por toda a janela principal."""
        self._clear_frame()
        
        self.resizable(True, True)
        self.minsize(900, 550)
        self._center_window(1100, 650)
        
        # Força a janela principal a expandir o espaço do Dashboard
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Instancia o Dashboard preenchendo toda a tela
        self.current_frame = DashboardFrame(parent=self, username=username, on_logout=self.show_login)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

        # ----------------------------------------------------
        # VERIFICAÇÃO DE ATUALIZAÇÃO LOGO APÓS ABRIR O DASHBOARD
        # ----------------------------------------------------
        #self.verificar_e_atualizar()

    def verificar_e_atualizar(self):
        """Verifica de forma assíncrona se existe uma versão nova no Supabase."""
        def checar_banco():
            try:
                # 1. Pega a conexão do banco que já funciona perfeitamente no AuthManager
                auth = AuthManager()
                conn = auth._get_connection()
                cursor = conn.cursor()
                
                # 2. Faz a pergunta ao banco diretamente a partir do main.py!
                cursor.execute("SELECT versao_atual, link_download FROM configuracoes_sistema LIMIT 1")
                res = cursor.fetchone()
                
                if res:
                    versao_banco = res[0]
                    link = res[1]
                    
                    # 3. Se a versão do banco for diferente da local, chama o popup
                    if versao_banco != VERSAO_LOCAL:
                        self.after(500, lambda: iniciar_atualizacao(link, self))
                        
                cursor.close()
                conn.close()
            except Exception as e:
                print(f"Erro silencioso ao verificar atualização: {e}")

        # Roda a verificação em background para não congelar o dashboard
        threading.Thread(target=checar_banco, daemon=True).start()
        
if __name__ == "__main__":
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    
    app = App()
    app.mainloop()