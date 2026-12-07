import os
import PyInstaller.__main__
import customtkinter

# Obtém o caminho dos assets visuais do Customtkinter para não dar erro de interface
ctk_path = os.path.dirname(customtkinter.__file__)

print("🚀 Gerando o arquivo executável do Sistema Minas Auto Peças...")

PyInstaller.__main__.run(
    [
        "main.py",  # Arquivo principal de inicialização
        "--name=MinasAutoPecas",  # Nome do arquivo .exe gerado
        "--onefile",  # Empacota tudo em um único arquivo .exe
        "--noconsole",  # Oculta a tela preta de terminal do Python
        "--hidden-import=auth",  # Garante que o módulo de autenticação e banco seja embutido
        f"--add-data={ctk_path};customtkinter/",  # Inclui os temas visuais do Customtkinter
        "--clean",  # Limpa arquivos temporários antigos
    ]
)

print("✅ Executável gerado com sucesso!")
print("📁 O arquivo 'MinasAutoPecas.exe' está localizado dentro da pasta 'dist/'.")