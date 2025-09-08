import pandas as pd
import pdfplumber
import re
from datetime import datetime
from typing import List, Dict, Any, Tuple
import os

class ProcessadorArquivos:
    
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
            return ProcessadorArquivos._processar_pdf(caminho_arquivo, tipo_arquivo)
        elif extensao == '.csv':
            return ProcessadorArquivos._processar_csv(caminho_arquivo, tipo_arquivo)
        elif extensao in ['.xls', '.xlsx']:
            return ProcessadorArquivos._processar_excel(caminho_arquivo, tipo_arquivo)
        else:
            raise ValueError(f"Formato de arquivo não suportado: {extensao}")
    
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
                
                if tipo_arquivo == 'fatura':
                    transacoes, valor_total = ProcessadorArquivos._extrair_transacoes_fatura_pdf(texto_completo)
                else:
                    transacoes, valor_total = ProcessadorArquivos._extrair_transacoes_mobills_pdf(texto_completo)
                    
        except Exception as e:
            raise Exception(f"Erro ao processar PDF: {str(e)}")
            
        return transacoes, valor_total
    
    @staticmethod
    def _processar_csv(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo CSV extraindo transações"""
        try:
            # Tenta diferentes encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(caminho_arquivo, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("Não foi possível ler o arquivo CSV com nenhum encoding suportado")
            
            if tipo_arquivo == 'fatura':
                return ProcessadorArquivos._extrair_transacoes_fatura_csv(df)
            else:
                return ProcessadorArquivos._extrair_transacoes_mobills_csv(df)
                
        except Exception as e:
            raise Exception(f"Erro ao processar CSV: {str(e)}")
    
    @staticmethod
    def _processar_excel(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo Excel extraindo transações"""
        try:
            df = pd.read_excel(caminho_arquivo)
            
            if tipo_arquivo == 'fatura':
                return ProcessadorArquivos._extrair_transacoes_fatura_csv(df)
            else:
                return ProcessadorArquivos._extrair_transacoes_mobills_csv(df)
                
        except Exception as e:
            raise Exception(f"Erro ao processar Excel: {str(e)}")
    
    @staticmethod
    def _extrair_transacoes_fatura_pdf(texto: str) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de fatura de cartão de crédito em PDF"""
        transacoes = []
        valor_total = 0.0
        
        # Padrões regex para diferentes formatos de fatura
        padroes_transacao = [
            # Padrão: DD/MM DESCRIÇÃO VALOR
            r'(\d{2}/\d{2})\s+(.+?)\s+(\d+,\d{2})',
            # Padrão: DD/MM/YYYY DESCRIÇÃO VALOR
            r'(\d{2}/\d{2}/\d{4})\s+(.+?)\s+(\d+,\d{2})',
            # Padrão mais flexível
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
                    valor = float(valor_str.replace('.', '').replace(',', '.'))
                    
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
                    valor_total = float(match.group(1).replace('.', '').replace(',', '.'))
                    break
        
        # Se não encontrou valor total, calcula a soma das transações
        if valor_total == 0.0 and transacoes:
            valor_total = sum(t['valor'] for t in transacoes)
        
        return transacoes, valor_total
    
    @staticmethod
    def _extrair_transacoes_mobills_pdf(texto: str) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de relatório do Mobills em PDF"""
        # Similar ao método da fatura, mas adaptado para o formato do Mobills
        return ProcessadorArquivos._extrair_transacoes_fatura_pdf(texto)
    
    @staticmethod
    def _extrair_transacoes_fatura_csv(df: pd.DataFrame) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de fatura em formato CSV/Excel"""
        transacoes = []
        valor_total = 0.0
        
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
                for col in df.columns:
                    if opcao.lower() in col.lower():
                        colunas_encontradas[campo] = col
                        break
                if campo in colunas_encontradas:
                    break
        
        # Processa cada linha
        for _, row in df.iterrows():
            try:
                transacao = {}
                
                # Data
                if 'data' in colunas_encontradas:
                    data_str = str(row[colunas_encontradas['data']])
                    try:
                        transacao['data_transacao'] = pd.to_datetime(data_str).date()
                    except:
                        transacao['data_transacao'] = None
                else:
                    transacao['data_transacao'] = None
                
                # Descrição
                if 'descricao' in colunas_encontradas:
                    transacao['descricao'] = str(row[colunas_encontradas['descricao']])
                else:
                    transacao['descricao'] = 'Transação sem descrição'
                
                # Valor
                if 'valor' in colunas_encontradas:
                    valor_str = str(row[colunas_encontradas['valor']])
                    # Remove caracteres não numéricos exceto vírgula e ponto
                    valor_str = re.sub(r'[^\d,.-]', '', valor_str)
                    # Converte vírgula para ponto se necessário
                    if ',' in valor_str and '.' not in valor_str:
                        valor_str = valor_str.replace(',', '.')
                    elif ',' in valor_str and '.' in valor_str:
                        # Formato brasileiro: 1.234,56
                        valor_str = valor_str.replace('.', '').replace(',', '.')
                    
                    try:
                        transacao['valor'] = abs(float(valor_str))
                    except:
                        transacao['valor'] = 0.0
                else:
                    transacao['valor'] = 0.0
                
                # Categoria
                if 'categoria' in colunas_encontradas:
                    transacao['categoria'] = str(row[colunas_encontradas['categoria']])
                else:
                    transacao['categoria'] = None
                
                if transacao['valor'] > 0:
                    transacoes.append(transacao)
                    valor_total += transacao['valor']
                    
            except Exception as e:
                continue  # Pula linhas com erro
        
        return transacoes, valor_total
    
    @staticmethod
    def _extrair_transacoes_mobills_csv(df: pd.DataFrame) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de relatório do Mobills em formato CSV/Excel"""
        # Usa o mesmo método da fatura, pois a estrutura é similar
        return ProcessadorArquivos._extrair_transacoes_fatura_csv(df)
    
    @staticmethod
    def limpar_valor_monetario(valor_str: str) -> float:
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

