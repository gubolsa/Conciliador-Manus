import csv
import pdfplumber
import re
from datetime import datetime
from typing import List, Dict, Any, Tuple
import os

class ProcessadorArquivosSimples:
    
    @staticmethod
    def processar_arquivo(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """
        Processa um arquivo e extrai as transações financeiras
        
        Args:
            caminho_arquivo: Caminho para o arquivo
            tipo_arquivo: Tipo do arquivo ('fatura' ou 'mobills')
            
        Returns:
            Tuple com lista de transações e valor total
        """
        extensao = os.path.splitext(caminho_arquivo)[1].lower()
        
        if extensao == '.pdf':
            return ProcessadorArquivosSimples._processar_pdf(caminho_arquivo, tipo_arquivo)
        elif extensao == '.csv':
            return ProcessadorArquivosSimples._processar_csv(caminho_arquivo, tipo_arquivo)
        else:
            # Para XLS/XLSX, vamos tratar como CSV por simplicidade no deploy
            raise ValueError(f"Formato de arquivo não suportado no deploy: {extensao}. Use CSV ou PDF.")
    
    @staticmethod
    def _processar_pdf(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo PDF extraindo transações"""
        transacoes = []
        valor_total = 0.0
        
        try:
            with pdfplumber.open(caminho_arquivo) as pdf:
                texto_completo = ""
                for pagina in pdf.pages:
                    texto_completo += pagina.extract_text() + "\n"
                
                transacoes, valor_total = ProcessadorArquivosSimples._extrair_transacoes_pdf(texto_completo)
                    
        except Exception as e:
            raise Exception(f"Erro ao processar PDF: {str(e)}")
            
        return transacoes, valor_total
    
    @staticmethod
    def _processar_csv(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo CSV extraindo transações"""
        transacoes = []
        valor_total = 0.0
        
        try:
            # Tenta diferentes encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            
            for encoding in encodings:
                try:
                    with open(caminho_arquivo, 'r', encoding=encoding) as file:
                        reader = csv.DictReader(file)
                        
                        for row in reader:
                            transacao = ProcessadorArquivosSimples._processar_linha_csv(row)
                            if transacao and transacao['valor'] > 0:
                                transacoes.append(transacao)
                                valor_total += transacao['valor']
                        break
                        
                except UnicodeDecodeError:
                    continue
                except Exception as e:
                    continue
            
            if not transacoes:
                raise Exception("Não foi possível processar o arquivo CSV")
                
        except Exception as e:
            raise Exception(f"Erro ao processar CSV: {str(e)}")
            
        return transacoes, valor_total
    
    @staticmethod
    def _processar_linha_csv(row: Dict[str, str]) -> Dict[str, Any]:
        """Processa uma linha do CSV"""
        transacao = {}
        
        # Mapeia possíveis nomes de colunas
        mapeamento_colunas = {
            'data': ['data', 'date', 'data_transacao', 'dt_transacao'],
            'descricao': ['descricao', 'description', 'estabelecimento', 'merchant', 'desc'],
            'valor': ['valor', 'amount', 'value', 'preco', 'price'],
            'categoria': ['categoria', 'category', 'tipo', 'type']
        }
        
        # Identifica as colunas corretas
        colunas_encontradas = {}
        for campo, opcoes in mapeamento_colunas.items():
            for opcao in opcoes:
                for col_name, col_value in row.items():
                    if opcao.lower() in col_name.lower():
                        colunas_encontradas[campo] = col_value
                        break
                if campo in colunas_encontradas:
                    break
        
        # Data
        if 'data' in colunas_encontradas:
            data_str = str(colunas_encontradas['data'])
            try:
                # Tenta diferentes formatos de data
                for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y']:
                    try:
                        transacao['data_transacao'] = datetime.strptime(data_str, fmt).date()
                        break
                    except:
                        continue
                else:
                    transacao['data_transacao'] = None
            except:
                transacao['data_transacao'] = None
        else:
            transacao['data_transacao'] = None
        
        # Descrição
        if 'descricao' in colunas_encontradas:
            transacao['descricao'] = str(colunas_encontradas['descricao'])
        else:
            transacao['descricao'] = 'Transação sem descrição'
        
        # Valor
        if 'valor' in colunas_encontradas:
            valor_str = str(colunas_encontradas['valor'])
            transacao['valor'] = ProcessadorArquivosSimples._limpar_valor_monetario(valor_str)
        else:
            transacao['valor'] = 0.0
        
        # Categoria
        if 'categoria' in colunas_encontradas:
            transacao['categoria'] = str(colunas_encontradas['categoria'])
        else:
            transacao['categoria'] = None
        
        return transacao
    
    @staticmethod
    def _extrair_transacoes_pdf(texto: str) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de PDF"""
        transacoes = []
        valor_total = 0.0
        
        # Padrões regex para diferentes formatos
        padroes_transacao = [
            r'(\d{2}/\d{2})\s+(.+?)\s+(\d+,\d{2})',
            r'(\d{2}/\d{2}/\d{4})\s+(.+?)\s+(\d+,\d{2})',
            r'(\d{1,2}/\d{1,2}(?:/\d{4})?)\s+(.+?)\s+(\d{1,3}(?:\.\d{3})*,\d{2})'
        ]
        
        # Padrão para valor total
        padroes_total = [
            r'TOTAL\s*[:\-]?\s*R?\$?\s*(\d{1,3}(?:\.\d{3})*,\d{2})',
            r'VALOR TOTAL\s*[:\-]?\s*R?\$?\s*(\d{1,3}(?:\.\d{3})*,\d{2})',
            r'TOTAL GERAL\s*[:\-]?\s*R?\$?\s*(\d{1,3}(?:\.\d{3})*,\d{2})'
        ]
        
        linhas = texto.split('\n')
        
        for linha in linhas:
            linha = linha.strip()
            
            # Busca por transações
            for padrao in padroes_transacao:
                matches = re.findall(padrao, linha)
                for match in matches:
                    data_str, descricao, valor_str = match
                    
                    # Converte valor
                    valor = ProcessadorArquivosSimples._limpar_valor_monetario(valor_str)
                    
                    # Tenta converter data
                    data_transacao = None
                    try:
                        if '/' in data_str:
                            if len(data_str.split('/')) == 2:  # DD/MM
                                data_transacao = datetime.strptime(f"{data_str}/{datetime.now().year}", "%d/%m/%Y").date()
                            else:  # DD/MM/YYYY
                                data_transacao = datetime.strptime(data_str, "%d/%m/%Y").date()
                    except:
                        pass
                    
                    transacoes.append({
                        'data_transacao': data_transacao,
                        'descricao': descricao.strip(),
                        'valor': valor,
                        'categoria': None
                    })
            
            # Busca por valor total
            for padrao in padroes_total:
                match = re.search(padrao, linha, re.IGNORECASE)
                if match:
                    valor_total = ProcessadorArquivosSimples._limpar_valor_monetario(match.group(1))
                    break
        
        # Se não encontrou valor total, calcula a soma das transações
        if valor_total == 0.0 and transacoes:
            valor_total = sum(t['valor'] for t in transacoes)
        
        return transacoes, valor_total
    
    @staticmethod
    def _limpar_valor_monetario(valor_str: str) -> float:
        """Limpa e converte string de valor monetário para float"""
        if not valor_str:
            return 0.0
        
        # Remove espaços e caracteres especiais
        valor_str = str(valor_str).strip()
        valor_str = re.sub(r'[R$\s]', '', valor_str)
        
        # Trata diferentes formatos
        if ',' in valor_str and '.' in valor_str:
            # Formato: 1.234,56
            valor_str = valor_str.replace('.', '').replace(',', '.')
        elif ',' in valor_str:
            # Formato: 1234,56
            valor_str = valor_str.replace(',', '.')
        
        try:
            return abs(float(valor_str))
        except:
            return 0.0

