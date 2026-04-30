import os
import base64
import logging
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Body
from pydantic import BaseModel
from pynfe.processamento.comunicacao import ComunicacaoSefaz
from pynfe.utils.descompactar import DescompactaGzip
from pynfe.utils.flags import NAMESPACE_NFE
from lxml import etree

# Configuração de Logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("API-SEFAZ-CE")

app = FastAPI(title="API SEFAZ-CE XML Downloader", description="API para download de XMLs da SEFAZ (foco em CE) utilizando certificados digitais A1/A3.")

class ConsultaBase(BaseModel):
    cnpj: str
    certificado_path: str
    certificado_senha: str
    uf: str = "CE"  # Default para Ceará
    homologacao: bool = False

class ConsultaNSULote(ConsultaBase):
    ult_nsu: int = 0

class ConsultaNSUEspecifico(ConsultaBase):
    nsu: int

class ConsultaChave(ConsultaBase):
    chave: str

def processar_resposta_xml(xml_content):
    try:
        if not xml_content:
            logger.error("Resposta da SEFAZ vazia.")
            raise HTTPException(status_code=500, detail="Resposta da SEFAZ vazia.")
            
        resposta = etree.fromstring(xml_content)
        ns = {'ns': NAMESPACE_NFE}
        
        # Verificar status da resposta (cStat)
        cStat = resposta.xpath('//ns:retDistDFeInt/ns:cStat', namespaces=ns)
        xMotivo = resposta.xpath('//ns:retDistDFeInt/ns:xMotivo', namespaces=ns)
        
        cStat_val = cStat[0].text if cStat else "N/A"
        xMotivo_val = xMotivo[0].text if xMotivo else "Motivo não informado"
        
        logger.info(f"Status SEFAZ: {cStat_val} - {xMotivo_val}")
        
        if cStat_val not in ["137", "138"]:
            return {"status": "erro", "cStat": cStat_val, "xMotivo": xMotivo_val, "xmls": []}

        # Tenta extrair a lista de documentos zipados
        docs_zip = resposta.xpath('//ns:retDistDFeInt/ns:loteDistDFeInt/ns:docZip', namespaces=ns)
        
        xmls_descompactados = []
        for doc in docs_zip:
            zip_text = doc.text
            des_xml = DescompactaGzip.descompacta(zip_text)
            if isinstance(des_xml, bytes):
                des_xml = des_xml.decode('utf-8', errors='ignore')
            xmls_descompactados.append(des_xml)
            
        return {
            "status": "sucesso", 
            "cStat": cStat_val, 
            "xMotivo": xMotivo_val, 
            "xmls": xmls_descompactados,
            "ult_nsu": resposta.xpath('//ns:retDistDFeInt/ns:ultNSU', namespaces=ns)[0].text if resposta.xpath('//ns:retDistDFeInt/ns:ultNSU', namespaces=ns) else None,
            "max_nsu": resposta.xpath('//ns:retDistDFeInt/ns:maxNSU', namespaces=ns)[0].text if resposta.xpath('//ns:retDistDFeInt/ns:maxNSU', namespaces=ns) else None
        }
    except etree.XMLSyntaxError as e:
        logger.error(f"Erro de sintaxe XML: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro ao processar resposta XML (Sintaxe): {str(e)}")
    except Exception as e:
        logger.error(f"Erro inesperado: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")

@app.post("/nfe/consultar_por_nsu_lote")
async def consultar_por_nsu_lote(dados: ConsultaNSULote):
    try:
        logger.info(f"Iniciando consulta em lote para CNPJ {dados.cnpj} na UF {dados.uf} (NSU > {dados.ult_nsu})")
        if not os.path.exists(dados.certificado_path):
            raise HTTPException(status_code=400, detail=f"Arquivo de certificado não encontrado em: {dados.certificado_path}")
            
        con = ComunicacaoSefaz(dados.uf, dados.certificado_path, dados.certificado_senha, dados.homologacao)
        xml = con.consulta_distribuicao(cnpj=dados.cnpj, chave='', nsu=dados.ult_nsu, consulta_nsu_especifico=False)
        return processar_resposta_xml(xml.content)
    except Exception as e:
        logger.exception("Falha na comunicação com a SEFAZ")
        raise HTTPException(status_code=500, detail=f"Erro na comunicação com a SEFAZ: {str(e)}")

@app.post("/nfe/consultar_por_nsu_especifico")
async def consultar_por_nsu_especifico(dados: ConsultaNSUEspecifico):
    try:
        logger.info(f"Consultando NSU específico {dados.nsu} para CNPJ {dados.cnpj} na UF {dados.uf}")
        con = ComunicacaoSefaz(dados.uf, dados.certificado_path, dados.certificado_senha, dados.homologacao)
        xml = con.consulta_distribuicao(cnpj=dados.cnpj, chave='', nsu=dados.nsu, consulta_nsu_especifico=True)
        return processar_resposta_xml(xml.content)
    except Exception as e:
        logger.exception("Falha na comunicação com a SEFAZ")
        raise HTTPException(status_code=500, detail=f"Erro na comunicação com a SEFAZ: {str(e)}")

@app.post("/nfe/consultar_por_chave")
async def consultar_por_chave(dados: ConsultaChave):
    try:
        logger.info(f"Consultando chave {dados.chave} para CNPJ {dados.cnpj} na UF {dados.uf}")
        con = ComunicacaoSefaz(dados.uf, dados.certificado_path, dados.certificado_senha, dados.homologacao)
        xml = con.consulta_distribuicao(cnpj=dados.cnpj, chave=dados.chave)
        return processar_resposta_xml(xml.content)
    except Exception as e:
        logger.exception("Falha na comunicação com a SEFAZ")
        raise HTTPException(status_code=500, detail=f"Erro na comunicação com a SEFAZ: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
