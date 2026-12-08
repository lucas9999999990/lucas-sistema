# 🔧 Minas Autopeças — Sistema de Gestão

Sistema desktop completo para gestão de uma loja de autopeças, desenvolvido em **Python** com interface moderna em **CustomTkinter** e banco de dados **PostgreSQL (Supabase)** na nuvem.

> Projeto real, criado para a rotina de balcão de uma loja: vender rápido, controlar estoque e acompanhar quem está devendo.

## ✨ Funcionalidades

- 🔐 **Login com níveis de acesso:** administrador e vendedores, com senhas protegidas por hash
- 🛒 **Vendas (PDV):** carrinho, busca rápida de peças e clientes, devolução/estorno e cancelamento de vendas
- 📄 **Documentos em PDF:** orçamento, requisição, cupom térmico e extrato quinzenal do cliente
- 💬 **Envio pelo WhatsApp:** orçamento enviado direto para o cliente
- 📦 **Estoque de peças:** cadastro, edição, busca e cards de resumo
- 🧾 **Importação de NF-e (XML):** lê a nota do fornecedor e dá entrada nos produtos automaticamente
- 👥 **Clientes com conta/fiado:** limite de crédito, saldo, baixa individual e quitação quinzenal
- 🏭 **Fornecedores:** cadastro e consulta
- 📊 **Relatórios:** vendas por vendedor, histórico de vendas e fechamento de caixa
- 🚗 **Consulta por placa:** busca os dados do veículo pela placa
- 🤖 **Assistente com IA (Google Gemini):** chat dentro do sistema para tirar dúvidas
- 🔄 **Atualização automática:** o programa verifica se existe versão nova e se atualiza sozinho

## 🛠️ Tecnologias

- Python 3
- CustomTkinter (interface)
- PostgreSQL / Supabase (banco de dados) — com SQLite para migração de dados antigos
- ReportLab (geração de PDFs)
- Google Gemini API (assistente de IA)
- PyInstaller (geração do executável para Windows)

## 📸 Telas

<!-- Adicione aqui capturas de tela do sistema, por exemplo: -->
<!-- ![Tela de vendas](imagens/vendas.png) -->

## ▶️ Como executar

1. Clone o repositório:
   ```bash
   git clone https://github.com/lucas9999999990/lucas-sistema.git
   cd lucas-sistema
   ```
2. Instale as dependências:
   ```bash
   pip install customtkinter psycopg2-binary reportlab requests google-genai
   ```
3. Copie `config.example.json` para `config.json` e preencha com a URL do seu banco PostgreSQL, a chave da API do Gemini e as senhas padrão.
   *(O `config.json` não vai para o GitHub — ele está no `.gitignore`.)*
4. Rode o sistema:
   ```bash
   python main.py
   ```

Para gerar o executável (.exe) para Windows, use `python gerar_executavel.py`.

## 📁 Estrutura

| Arquivo | Função |
|---|---|
| `main.py` | Inicia o app, controla login/painel e a atualização automática |
| `login.py` | Tela de login |
| `dashboard.py` | Painel principal com todas as telas (vendas, estoque, clientes etc.) |
| `auth.py` | Usuários, autenticação e regras de negócio |
| `database.py` | Conexão com o PostgreSQL |
| `pdf_generator.py` | Orçamentos, requisições, cupons e extratos em PDF |
| `xml_services.py` | Leitura de NF-e em XML |
| `ai_assistant.py` | Integração com o Google Gemini |
| `configuracao.py` | Leitura segura das configurações (config.json ou variáveis de ambiente) |

## 👤 Autor

**Lucas Ferreira Santos** — desenvolvedor freelance de Brasília
[LinkedIn](https://www.linkedin.com/in/lucas-ferreira-a85b86328/) · [99Freelas](https://www.99freelas.com.br/user/lucas-lf) · ferreiralucas11479@gmail.com

Precisa de um sistema assim para o seu negócio? Entre em contato!
