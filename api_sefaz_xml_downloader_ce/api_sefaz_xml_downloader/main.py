import os
import base64
import logging
import re
import time
from typing import List, Optional, Dict
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel, validator
from pynfe.processamento.comunicacao import ComunicacaoSefaz
from pynfe.utils.descompactar import DescompactaGzip
from pynfe.utils.flags import NAMESPACE_NFE
from lxml import etree

# Configuração de Logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("API-SEFAZ-CE")

app = FastAPI(title="API SEFAZ-CE XML Autônoma", description="API para download autônomo de XMLs com manifestação automática.")

class ConsultaBase(BaseModel):
    cnpj: str
    certificado_path: str
    certificado_senha: str
    uf: str = "CE"
    homologacao: bool = False

    @validator('cnpj')
    def validar_cnpj(cls, v):
        cnpj_limpo = re.sub(r'\D', '', v)
        if len(cnpj_limpo) != 14:
            raise ValueError('CNPJ deve conter exatamente 14 dígitos numéricos.')
        return cnpj_limpo

class ConsultaNSULote(BaseModel):
    cnpj: str
    certificado_path: str
    certificado_senha: str
    uf: str = "CE"
    ult_nsu: int = 0
    homologacao: bool = False
    manifestar_automaticamente: bool = True

def realizar_manifestacao(con, cnpj, chave, tpEvento="210210"):
    """
    Realiza a Manifestação do Destinatário.
    Default: 210210 - Ciência da Operação (permite o download do XML completo)
    """
    try:
        logger.info(f"Realizando manifestação ({tpEvento}) para a chave: {chave}")
        # A biblioteca PyNFe utiliza o método 'manifestacao_destinatario'
        # tpEvento 210210 = Ciencia da Operacao
        # tpEvento 210200 = Confirmacao da Operacao
        
        # Vamos usar a estrutura de evento da NFe
        # No PyNFe, a manifestação é um tipo de evento.
        retorno = con.manifestacao_destinatario(
            cnpj=cnpj, 
            chave=chave, 
            tipo_evento=tpEvento, 
            justificativa='Ciencia da Operacao para download do XML'
        )
        return retorno
    except Exception as e:
        logger.error(f"Erro ao manifestar nota {chave}: {str(e)}")
        return None

def processar_resposta_xml(xml_content, con=None, cnpj=None, manifestar=False):
    try:
        if not xml_content:
            return {"status": "erro", "detalhe": "Resposta da SEFAZ vazia."}
            
        resposta = etree.fromstring(xml_content)
        ns = {'ns': NAMESPACE_NFE}
        
        cStat = resposta.xpath('//ns:retDistDFeInt/ns:cStat', namespaces=ns)
        cStat_val = cStat[0].text if cStat else "N/A"
        xMotivo = resposta.xpath('//ns:retDistDFeInt/ns:xMotivo', namespaces=ns)
        xMotivo_val = xMotivo[0].text if xMotivo else ""
        
        logger.info(f"Resposta SEFAZ: {cStat_val} - {xMotivo_val}")

        docs_zip = resposta.xpath('//ns:retDistDFeInt/ns:loteDistDFeInt/ns:docZip', namespaces=ns)
        
        xmls_completos = []
        chaves_para_manifestar = []

        for doc in docs_zip:
            schema = doc.get("schema")
            zip_text = doc.text
            des_xml_element = DescompactaGzip.descompacta(zip_text)
            des_xml_str = etree.tostring(des_xml_element, encoding='utf-8').decode('utf-8')
            
            # Se for nota completa (procNFe), adicionamos à lista
            if "procNFe" in schema:
                xmls_completos.append(des_xml_str)
            # Se for resumo (resNFe) e o usuário quis manifestar, guardamos a chave
            elif "resNFe" in schema and manifestar:
                chave = des_xml_element.get("chNFe")
                if chave:
                    chaves_para_manifestar.append(chave)

        # Se houver chaves para manifestar, fazemos a ciência agora
        manifestadas_nesta_rodada = []
        if chaves_para_manifestar and con and cnpj:
            for chave in chaves_para_manifestar:
                res_manifesto = realizar_manifestacao(con, cnpj, chave)
                if res_manifesto:
                    manifestadas_nesta_rodada.append(chave)
            
        ult_nsu = resposta.xpath('//ns:retDistDFeInt/ns:ultNSU', namespaces=ns)[0].text if resposta.xpath('//ns:retDistDFeInt/ns:ultNSU', namespaces=ns) else None
        max_nsu = resposta.xpath('//ns:retDistDFeInt/ns:maxNSU', namespaces=ns)[0].text if resposta.xpath('//ns:retDistDFeInt/ns:maxNSU', namespaces=ns) else None

        return {
            "status": "sucesso", 
            "cStat": cStat_val, 
            "xMotivo": xMotivo_val,
            "xmls": xmls_completos,
            "notas_manifestadas": manifestadas_nesta_rodada,
            "ult_nsu": ult_nsu,
            "max_nsu": max_nsu
        }
    except Exception as e:
        logger.error(f"Erro no processamento: {str(e)}")
        return {"status": "erro", "detalhe": str(e)}

@app.post("/nfe/consultar_por_nsu_lote")
async def consultar_por_nsu_lote(dados: ConsultaNSULote):
    try:
        cnpj_limpo = re.sub(r'\D', '', dados.cnpj)
        con = ComunicacaoSefaz(dados.uf, dados.certificado_path, dados.certificado_senha, dados.homologacao)
        # Consulta de distribuição
        xml = con.consulta_distribuicao(cnpj=cnpj_limpo, nsu=dados.ult_nsu)
        return processar_resposta_xml(xml.content, con, cnpj_limpo, dados.manifestar_automaticamente)
    except Exception as e:
        logger.exception("Erro na consulta")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)