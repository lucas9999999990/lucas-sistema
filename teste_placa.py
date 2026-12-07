import requests

def consultar_placa_api(placa):
    # ATENÇÃO: Essa URL e o TOKEN mudam dependendo da API que você contratar.
    # Isso é um exemplo de como a estrutura funciona.
    
    url = f"https://gateway.apibrasil.io/api/v2/veiculos/placa"
    
    # Payload (corpo da requisição) - as APIs costumam pedir a placa aqui
    payload = {
        "placa": placa
    }
    
    # Headers (Cabeçalhos) - Aqui vai a sua chave de segurança (Token)
    headers = {
        "Content-Type": "application/json",
        # O Bearer Token é a sua "senha" para acessar o serviço pago
        "Authorization": "Bearer SEU_TOKEN_AQUI", 
        "DeviceToken": "SEU_DEVICE_TOKEN_AQUI"
    }

    try:
        # Faz a requisição POST (enviando os dados)
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        
        # Se o servidor responder OK (código 200)
        if response.status_code == 200:
            dados_veiculo = response.json()
            
            # Aqui você mapeia o JSON de retorno
            print("✅ Sucesso!")
            # O nome das chaves ('marca', 'modelo') depende da API escolhida
            print(f"Marca/Modelo: {dados_veiculo.get('marca')} {dados_veiculo.get('modelo')}") 
            print(f"Chassi: {dados_veiculo.get('chassi')}")
            
            return dados_veiculo
        else:
            print(f"❌ Erro na consulta. Código: {response.status_code}")
            print(response.text) # Mostra o erro exato
            return None

    except Exception as e:
        print(f"⚠️ Erro de conexão: {e}")
        return None

# Teste
# consultar_placa_api("ABC1234")