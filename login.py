import customtkinter as ctk
from auth import AuthManager

class LoginFrame(ctk.CTkFrame):
    def __init__(self, parent, on_login_success):
        # Inicializa como um frame dentro da janela pai (parent)
        super().__init__(parent, fg_color="transparent")
        
        self.on_login_success = on_login_success
        self.auth = AuthManager()
        
        self._create_widgets()
        
        # MELHORIA 1: Foca automaticamente no campo de usuário ao abrir
        self.username_entry.focus()

    def _create_widgets(self):
        # Container Interno para o Design
        self.main_container = ctk.CTkFrame(self, width=350, height=450, corner_radius=15)
        self.main_container.pack(pady=25, padx=25, fill="both", expand=True)
        
        # Título
        self.title_label = ctk.CTkLabel(
            self.main_container, 
            text="SISTEMAMINAS", 
            font=ctk.CTkFont(family="Arial", size=24, weight="bold")
        )
        self.title_label.pack(pady=(40, 10))
        
        self.subtitle_label = ctk.CTkLabel(
            self.main_container, 
            text="Faça login para acessar o painel", 
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.subtitle_label.pack(pady=(0, 30))
        
        # Campos
        self.username_entry = ctk.CTkEntry(self.main_container, width=280, height=45, placeholder_text="Usuário")
        self.username_entry.pack(pady=10)
        
        self.password_entry = ctk.CTkEntry(self.main_container, width=280, height=45, placeholder_text="Senha", show="*")
        self.password_entry.pack(pady=10)
        
        # Mensagens
        self.message_label = ctk.CTkLabel(self.main_container, text="", font=ctk.CTkFont(size=12, weight="bold"))
        self.message_label.pack(pady=10)
        
        # Botão
        self.login_button = ctk.CTkButton(
            self.main_container, text="Entrar no Sistema", width=280, height=45, 
            font=ctk.CTkFont(size=15, weight="bold"), command=self._handle_login
        )
        self.login_button.pack(pady=(10, 20))

        # MELHORIA 2 CORRIGIDA: Permite fazer login apertando "Enter"
        # O CustomTkinter exige que o bind seja feito direto nos widgets, não na tela (bind_all)
        self.username_entry.bind("<Return>", self._handle_login)
        self.password_entry.bind("<Return>", self._handle_login)
        
    def _handle_login(self, event=None): # O event=None é necessário por causa da tecla Enter
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            self.message_label.configure(text="Preencha todos os campos!", text_color="#E74C3C")
            return
            
        if self.auth.validate_login(username, password):
            self.message_label.configure(text="Acesso concedido!", text_color="#2ECC71")
            self.update()
            
            self.on_login_success(username)
        else:
            self.message_label.configure(text="Usuário ou senha incorretos.", text_color="#E74C3C")