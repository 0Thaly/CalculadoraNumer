import requests
import json

# Configurações da API
API_URL = "http://localhost:8000"

def consultar_lote_nsu(cnpj, cert_path, cert_senha, uf="23", ult_nsu=0, homologacao=False):
    payload = {
        "cnpj": cnpj,
        "certificado_path": cert_path,
        "certificado_senha": cert_senha,
        "uf": uf,
        "ult_nsu": ult_nsu,
        "homologacao": homologacao
    }
    
    response = requests.post(f"{API_URL}/nfe/consultar_por_nsu_lote", json=payload)
    return response.json()

def consultar_nsu_especifico(cnpj, cert_path, cert_senha, nsu, uf="CE", homologacao=False):
    payload = {
        "cnpj": cnpj,
        "certificado_path": cert_path,
        "certificado_senha": cert_senha,
        "uf": uf,
        "nsu": nsu,
        "homologacao": homologacao
    }
    
    response = requests.post(f"{API_URL}/nfe/consultar_por_nsu_especifico", json=payload)
    return response.json()

def consultar_por_chave(cnpj, cert_path, cert_senha, chave, uf="CE", homologacao=False):
    payload = {
        "cnpj": cnpj,
        "certificado_path": cert_path,
        "certificado_senha": cert_senha,
        "uf": uf,
        "chave": chave,
        "homologacao": homologacao
    }
    
    response = requests.post(f"{API_URL}/nfe/consultar_por_chave", json=payload)
    return response.json()

if __name__ == "__main__":
    # Substitua pelos seus dados reais do certificado e CNPJ
    MEU_CNPJ = "28876680000120"  # Ex: "12345678000190"
    MEU_CERTIFICADO_PATH = "lfeletrificacoes.pfx" # Ex: "/home/usuario/meucertificado.pfx"
    MINHA_SENHA_CERTIFICADO = "123456" # Ex: "minhasenha123"
    UF_EMPRESA = "CE" # Unidade Federativa da empresa
    AMBIENTE_HOMOLOGACAO = False # True para testes, False para produção

    print("\n--- Exemplo: Consultar Lote por NSU (primeira consulta) ---")
    # Para iniciar a consulta, use ult_nsu = 0
    # Em consultas subsequentes, use o 'ult_nsu' retornado pela API
    try:
        resposta_lote = consultar_lote_nsu(
            cnpj=MEU_CNPJ,
            cert_path=MEU_CERTIFICADO_PATH,
            cert_senha=MINHA_SENHA_CERTIFICADO,
            uf=UF_EMPRESA,
            ult_nsu=50,
            homologacao=AMBIENTE_HOMOLOGACAO
        )
        print(json.dumps(resposta_lote, indent=4, ensure_ascii=False))
    except Exception as e:
        print(f"Erro ao consultar lote por NSU: {e}")

    print("\n--- Exemplo: Consultar NSU Específico (requer um NSU válido) ---")
    # Substitua '123456' por um NSU real que você deseja consultar
    NSU_PARA_CONSULTA = 100 
    try:
        resposta_nsu_especifico = consultar_nsu_especifico(
            cnpj=MEU_CNPJ,
            cert_path=MEU_CERTIFICADO_PATH,
            cert_senha=MINHA_SENHA_CERTIFICADO,
            uf=UF_EMPRESA,
            nsu=NSU_PARA_CONSULTA,
            homologacao=AMBIENTE_HOMOLOGACAO
        )
        print(json.dumps(resposta_nsu_especifico, indent=4, ensure_ascii=False))
    except Exception as e:
        print(f"Erro ao consultar NSU específico: {e}")

    print("\n--- Exemplo: Consultar por Chave de Acesso (requer uma chave válida) ---")
    # Substitua 'CHAVE_DA_NOTA_AQUI' por uma chave de acesso real de 44 dígitos
    CHAVE_DE_ACESSO = "23260417359233001311550010002271461339523012" 
    try:
        resposta_chave = consultar_por_chave(
            cnpj=MEU_CNPJ,
            cert_path=MEU_CERTIFICADO_PATH,
            cert_senha=MINHA_SENHA_CERTIFICADO,
            uf=UF_EMPRESA,
            chave=CHAVE_DE_ACESSO,
            homologacao=AMBIENTE_HOMOLOGACAO
        )
        print(json.dumps(resposta_chave, indent=4, ensure_ascii=False))
    except Exception as e:
        print(f"Erro ao consultar por chave de acesso: {e}")

    print("\nLembre-se de que os exemplos acima são fictícios e precisam de dados reais para funcionar.")
    print("Certifique-se de que o caminho do certificado e a senha estão corretos, e que o CNPJ e a UF são válidos.")
