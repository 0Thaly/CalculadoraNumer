import requests
import json
import time
import os
import re
from datetime import datetime

# Configurações da API
API_URL = "http://localhost:8000"

# Configurações do Cliente (Preencha com seus dados reais)
CNPJ = "28876680000120"              
CERT_PATH = "lfeletrificacoes.pfx"
CERT_SENHA = "123456"
UF = "CE"
HOMOLOGACAO = False 

# Configurações de FILTRO DE DATA
FILTRAR_POR_DATA = True
MES_DESEJADO = "04"   
ANO_DESEJADO = "2026"  

# Arquivo para salvar o progresso do NSU
ARQUIVO_CONTROLE_NSU = "controle_nsu.txt"

# Pasta para salvar os XMLs descompactados
PASTA_XMLS = "xmls_baixados"

def carregar_ultimo_nsu():
    if os.path.exists(ARQUIVO_CONTROLE_NSU):
        with open(ARQUIVO_CONTROLE_NSU, "r") as file:
            try:
                return int(file.read().strip())
            except ValueError:
                return 0
    return 0

def salvar_ultimo_nsu(nsu):
    with open(ARQUIVO_CONTROLE_NSU, "w") as file:
        file.write(str(nsu))

def log(mensagem):
    horario = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    print(f"[{horario}] {mensagem}")

def obter_ano_mes_xml(xml_str):
    """ Tenta extrair o ano e o mês (YYYY-MM) de dentro do XML da Sefaz """
    match = re.search(r'<(?:dhEmi|dhEvento|dEmi|dhREmi)>(\d{4})-(\d{2})-\d{2}', xml_str)
    if match:
        ano = match.group(1)
        mes = match.group(2)
        return ano, mes
    return None, None

def executar_automacao():
    if not os.path.exists(PASTA_XMLS):
        os.makedirs(PASTA_XMLS)

    ult_nsu = carregar_ultimo_nsu()
    
    log("Iniciando o robô de automação de download de NFe (Modo Autônomo com Manifestação)...")
    log(f"Iniciando a partir do NSU: {ult_nsu}")

    while True:
        payload = {
            "cnpj": CNPJ,
            "certificado_path": CERT_PATH,
            "certificado_senha": CERT_SENHA,
            "uf": UF,
            "ult_nsu": ult_nsu,
            "homologacao": HOMOLOGACAO,
            "manifestar_automaticamente": True
        }
        
        log(f"Consultando lote a partir do NSU: {ult_nsu}")
        
        try:
            resposta = requests.post(f"{API_URL}/nfe/consultar_por_nsu_lote", json=payload)
            
            if resposta.status_code != 200:
                log(f"Erro na API! Status Code: {resposta.status_code} - Resposta: {resposta.text}")
                log("Aguardando 1 minuto para tentar novamente...")
                time.sleep(60)
                continue
                
            dados = resposta.json()
            cstat = dados.get("cStat")
            xmotivo = dados.get("xMotivo")
            
            if cstat and xmotivo:
                log(f"Sefaz respondeu: cStat {cstat} - {xmotivo}")
            
            nsu_retornado = dados.get("ult_nsu")
            max_nsu = dados.get("max_nsu")
            
            if nsu_retornado and str(nsu_retornado).isdigit():
                ult_nsu = int(nsu_retornado)
                salvar_ultimo_nsu(ult_nsu)
            
            # 1. Processa XMLs completos baixados
            xmls = dados.get("xmls", [])
            if xmls:
                salvos = 0
                for idx, xml_str in enumerate(xmls):
                    if FILTRAR_POR_DATA:
                        ano_xml, mes_xml = obter_ano_mes_xml(xml_str)
                        if ano_xml != ANO_DESEJADO or mes_xml != MES_DESEJADO:
                            continue
                            
                    nome_arquivo = f"{PASTA_XMLS}/nfe_{ult_nsu}_{idx}_{int(time.time())}.xml"
                    with open(nome_arquivo, "w", encoding="utf-8") as file:
                        file.write(xml_str)
                    salvos += 1
                log(f"XMLs completos salvos neste lote: {salvos}")

            # 2. Informa sobre manifestações automáticas
            manifestadas = dados.get("notas_manifestadas", [])
            if manifestadas:
                log(f"Notas manifestadas (Ciência da Operação): {len(manifestadas)}")
                log("A SEFAZ liberará o XML completo destas notas em breve.")

            # Regra de repetição
            if max_nsu and str(max_nsu).isdigit() and ult_nsu >= int(max_nsu):
                log(f"Atingimos o MAX NSU da Sefaz ({max_nsu}).")
                log("Aguardando 1 hora antes da próxima varredura...")
                time.sleep(3600)
            else:
                log(f"Falta ainda buscar do NSU {ult_nsu} até o {max_nsu}. Retomando em 5 segundos...")
                time.sleep(5)

        except Exception as e:
            log(f"Erro: {str(e)}")
            time.sleep(60)

if __name__ == "__main__":
    executar_automacao()