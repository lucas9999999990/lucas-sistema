from google import genai
from google.genai import types
import os
from configuracao import ler_config

# ❌ REMOVIDO DAQUI: from auth import AuthManager (Isso causava o import circular)


class AIAssistant:

  def __init__(self):
    self.api_key = ler_config("gemini_api_key")

    try:
      self.client = genai.Client(api_key=self.api_key)
    except Exception as e:
      self.client = None
      print(f"Erro ao inicializar cliente IA: {e}")

  def perguntar_ao_balconista(self, pergunta_usuario):
    if not self.client:
      return "⚠️ Cliente IA não inicializado. Verifique sua chave de API."

    # ✅ IMPORTAÇÃO LOCAL (TARDIA): É feita apenas quando a função é acionada, quebrando o ciclo
    from auth import AuthManager

    auth = AuthManager()

    try:
      pecas = auth.get_pecas()
      resumo_estoque = (
          "Total de tipos de peças cadastradas:"
          f" {len(pecas)}. Exemplos de itens em estoque (Código - Descrição -"
          " Aplicação - Preço - Qtd): \n"
      )
      for p in pecas[:50]:
        resumo_estoque += (
            f"- Cód: {p[1]} | Desc: {p[2]} | Aplicação: {p[3] or 'N/A'} | R$"
            f" {p[4]:.2f} | Qtd: {p[5]}\n"
        )
    except Exception:
      resumo_estoque = (
          "Não foi possível carregar os dados detalhados do estoque."
      )

    system_instruction = (
        "Você é um assistente especialista de balcão para uma loja de"
        " autopeças chamada 'Minas Auto Peças'. Seu objetivo é ajudar os"
        " balconistas a localizar peças, sugerir alternativas compatíveis e"
        " informar preços. Responda sempre com base nos dados reais do estoque"
        f" fornecidos abaixo.\n\n--- DADOS ATUAIS DO ESTOQUE"
        f" ---\n{resumo_estoque}\n--------------------------------"
    )

    try:
      response = self.client.models.generate_content(
          model="gemini-3.6-flash",  # Ajustado para o modelo atual estável caso necessário
          contents=pergunta_usuario,
          config=types.GenerateContentConfig(
              system_instruction=system_instruction,
              temperature=0.3,
          ),
      )
      return response.text
    except Exception as e:
      return f"❌ Erro ao consultar a Inteligência Artificial: {str(e)}"