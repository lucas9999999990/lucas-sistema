import xml.etree.ElementTree as ET


class XMLParser:

  @staticmethod
  def ler_xml_nota_fiscal(caminho_arquivo):
    """Lê o arquivo XML de uma NF-e e extrai os dados do emitente e dos produtos."""
    try:
      # Namespace padrão da NFe do governo
      namespaces = {"ns": "http://www.portalfiscal.inf.br/nfe"}

      tree = ET.parse(caminho_arquivo)
      root = tree.getroot()

      # Encontra a tag principal da nota (nfeProc -> NFe -> infNFe)
      inf_nfe = root.find(".//ns:infNFe", namespaces)
      if inf_nfe is None:
        # Tenta sem namespace caso o XML venha limpo
        inf_nfe = root.find(".//infNFe")
        if inf_nfe is None:
          return False, "Formato de XML inválido ou não é uma NF-e."

      # 1. Dados do Fornecedor (Emitente)
      emit = inf_nfe.find("ns:emit", namespaces) or inf_nfe.find("emit")
      cnpj_emit = (
          emit.find("ns:CNPJ", namespaces).text
          if emit.find("ns:CNPJ", namespaces) is not None
          else (emit.find("CNPJ").text if emit.find("CNPJ") is not None else "")
      )
      nome_emit = (
          emit.find("ns:xNome", namespaces).text
          if emit.find("ns:xNome", namespaces) is not None
          else (
              emit.find("xNome").text if emit.find("xNome") is not None else ""
          )
      )

      # 2. Dados da Nota (Ide)
      ide = inf_nfe.find("ns:ide", namespaces) or inf_nfe.find("ide")
      num_nota = (
          ide.find("ns:nNF", namespaces).text
          if ide.find("ns:nNF", namespaces) is not None
          else (ide.find("nNF").text if ide.find("nNF") is not None else "0")
      )

      # 3. Varredura dos Produtos (Itens da Nota)
      det_itens = inf_nfe.findall("ns:det", namespaces)
      if not det_itens:
        det_itens = inf_nfe.findall("det")

      produtos_encontrados = []
      for det in det_itens:
        prod = det.find("ns:prod", namespaces) or det.find("prod")
        if prod is not None:
          codigo = (
              prod.find("ns:cProd", namespaces).text
              if prod.find("ns:cProd", namespaces) is not None
              else prod.find("cProd").text
          )
          descricao = (
              prod.find("ns:xProd", namespaces).text
              if prod.find("ns:xProd", namespaces) is not None
              else prod.find("xProd").text
          )
          quantidade = float(
              prod.find("ns:qCom", namespaces).text
              if prod.find("ns:qCom", namespaces) is not None
              else prod.find("qCom").text
          )
          valor_unitario = float(
              prod.find("ns:vUnCom", namespaces).text
              if prod.find("ns:vUnCom", namespaces) is not None
              else prod.find("vUnCom").text
          )

          # Tenta capturar informações adicionais do produto (infAdProd) se houver para usar como aplicação
          inf_ad_prod = det.find("ns:infAdProd", namespaces) or det.find(
              "infAdProd"
          )
          aplicacao = (
              inf_ad_prod.text
              if inf_ad_prod is not None and inf_ad_prod.text
              else "Importado via XML NF-e"
          )

          produtos_encontrados.append({
              "codigo": codigo,
              "descricao": descricao,
              "aplicacao": aplicacao,
              "quantidade": int(quantidade),
              "preco_custo": valor_unitario,
          })

      dados_nota = {
          "cnpj_fornecedor": cnpj_emit,
          "nome_fornecedor": nome_emit,
          "numero_nota": num_nota,
          "itens": produtos_encontrados,
      }

      return True, dados_nota
    except Exception as e:
      return False, f"Erro ao processar o arquivo XML: {str(e)}"