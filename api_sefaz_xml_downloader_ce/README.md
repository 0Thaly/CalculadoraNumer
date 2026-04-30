# API para Download de XMLs da SEFAZ (Ceará)

## Visão Geral

Esta API em Python permite o download automatizado de XMLs de Notas Fiscais Eletrônicas (NF-e) e Notas Fiscais de Serviço Eletrônicas (NFS-e) diretamente do portal da SEFAZ, utilizando certificados digitais A1/A3 para autenticação. **Esta versão é otimizada para o estado do Ceará (CE).**

## Endpoints

A API expõe os seguintes endpoints para consulta de DF-e:

### `POST /nfe/consultar_por_nsu_lote`

*   **Descrição:** Consulta um lote de DF-e a partir de um NSU inicial.
*   **Parâmetros de Entrada (JSON no corpo da requisição):**
    *   `cnpj`: CNPJ da empresa (string)
    *   `certificado_path`: Caminho completo para o arquivo .pfx do certificado digital (string)
    *   `certificado_senha`: Senha do certificado digital (string)
    *   `uf`: Unidade Federativa (string, **padrão: "CE"**)
    *   `homologacao`: Booleano, `True` para ambiente de homologação, `False` para produção.
    *   `ult_nsu`: Último NSU consultado (inteiro, 0 para iniciar a consulta).
*   **Retorno:** Lista de XMLs (string) ou mensagem de erro detalhada.

### `POST /nfe/consultar_por_nsu_especifico`

*   **Descrição:** Consulta um DF-e específico a partir de um NSU.
*   **Parâmetros de Entrada (JSON no corpo da requisição):**
    *   `cnpj`: CNPJ da empresa (string)
    *   `certificado_path`: Caminho completo para o arquivo .pfx do certificado digital (string)
    *   `certificado_senha`: Senha do certificado digital (string)
    *   `uf`: Unidade Federativa (string, **padrão: "CE"**)
    *   `homologacao`: Booleano, `True` para ambiente de homologação, `False` para produção.
    *   `nsu`: NSU específico a ser consultado (inteiro).
*   **Retorno:** XML (string) ou mensagem de erro detalhada.

### `POST /nfe/consultar_por_chave`

*   **Descrição:** Consulta uma NF-e específica a partir da chave de acesso.
*   **Parâmetros de Entrada (JSON no corpo da requisição):**
    *   `cnpj`: CNPJ da empresa (string)
    *   `certificado_path`: Caminho completo para o arquivo .pfx do certificado digital (string)
    *   `certificado_senha`: Senha do certificado digital (string)
    *   `uf`: Unidade Federativa (string, **padrão: "CE"**)
    *   `homologacao`: Booleano, `True` para ambiente de homologação, `False` para produção.
    *   `chave`: Chave de acesso da NF-e (string).
*   **Retorno:** XML (string) ou mensagem de erro detalhada.

## Tecnologias Utilizadas

*   **Python:** Linguagem de programação.
*   **FastAPI:** Framework web para construção da API RESTful.
*   **PyNFe:** Biblioteca Python para interação com os webservices da SEFAZ.
*   **lxml:** Para manipulação de XML.
*   **Logging:** Para registro detalhado de operações e erros.

## Como Rodar a API

1.  **Instalar dependências:**

    ```bash
    pip install fastapi uvicorn pynfe lxml pydantic python-multipart
    ```

2.  **Executar a API:**

    Navegue até o diretório `api_sefaz_xml_downloader` e execute o seguinte comando:

    ```bash
    uvicorn main:app --host 0.0.0.0 --port 8080 --reload
    ```

    A API estará disponível em `http://localhost:8000`.

## Como Usar o Cliente de Exemplo

1.  **Configurar o certificado:**

    Edite o arquivo `exemplo_cliente.py` e substitua os valores de `cnpj`, `cert_path` e `cert_senha` pelos seus dados reais do certificado digital. A `UF` já está configurada como `"CE"` por padrão.

2.  **Executar o cliente:**

    Navegue até o diretório `api_sefaz_xml_downloader` e execute o seguinte comando:

    ```bash
    python exemplo_cliente.py
    ```

    O script fará uma consulta de exemplo e imprimirá o resultado.

## Observações Importantes

*   Certifique-se de que o caminho para o certificado digital (`.pfx`) esteja correto e que a senha seja válida.
*   A `UF` (Unidade Federativa) padrão é **"CE"**. Se precisar consultar outro estado, altere o parâmetro `uf` na requisição.
*   O ambiente de `homologacao` deve ser `True` para testes e `False` para produção.
*   A API `NFeDistribuicaoDFe` da SEFAZ pode ter limites de consulta. Consulte a documentação oficial da SEFAZ para mais detalhes.
*   A manipulação dos XMLs retornados (parsing, salvamento em disco, etc.) deve ser feita pelo cliente da API, conforme a necessidade da sua aplicação.
*   **Logging Detalhado:** A API agora inclui logging detalhado para facilitar o diagnóstico de problemas de conexão ou processamento com os webservices da SEFAZ-CE.
