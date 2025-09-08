import csv
import pdfplumber
import re
from datetime import datetime
from typing import List, Dict, Any, Tuple
import os

class ProcessadorArquivosReal:
    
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
            return ProcessadorArquivosReal._processar_pdf(caminho_arquivo, tipo_arquivo)
        elif extensao == '.csv':
            return ProcessadorArquivosReal._processar_csv(caminho_arquivo, tipo_arquivo)
        elif extensao in ['.xls', '.xlsx']:
            # Para deploy, vamos usar uma versão simplificada
            try:
                import pandas as pd
                return ProcessadorArquivosReal._processar_excel(caminho_arquivo, tipo_arquivo)
            except ImportError:
                raise ValueError("Processamento de Excel não disponível no ambiente de deploy. Use CSV.")
        else:
            raise ValueError(f"Formato de arquivo não suportado: {extensao}")
    
    @staticmethod
    def _processar_excel(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo Excel usando pandas"""
        import pandas as pd
        
        try:
            df = pd.read_excel(caminho_arquivo)
            
            if tipo_arquivo == 'fatura':
                return ProcessadorArquivosReal._processar_fatura_excel(df)
            else:
                return ProcessadorArquivosReal._processar_mobills_excel(df)
                
        except Exception as e:
            raise Exception(f"Erro ao processar Excel: {str(e)}")
    
    @staticmethod
    def _processar_fatura_excel(df) -> Tuple[List[Dict[str, Any]], float]:
        """Processa DataFrame da fatura"""
        transacoes = []
        valor_total = 0.0
        
        for _, row in df.iterrows():
            try:
                # Extrai dados da fatura
                data_str = str(row.get('Data', ''))
                estabelecimento = str(row.get('Estabelecimento', ''))
                valor_str = str(row.get('Valor', ''))
                
                # Processa data
                data_transacao = None
                try:
                    data_transacao = pd.to_datetime(data_str, format='%d/%m/%Y').date()
                except:
                    pass
                
                # Processa valor
                valor = ProcessadorArquivosReal._limpar_valor_monetario(valor_str)
                
                if valor > 0 and estabelecimento:
                    transacao = {
                        'data_transacao': data_transacao,
                        'descricao': estabelecimento.strip(),
                        'valor': valor,
                        'categoria': None
                    }
                    transacoes.append(transacao)
                    valor_total += valor
                    
            except Exception as e:
                continue
        
        return transacoes, valor_total
    
    @staticmethod
    def _processar_mobills_excel(df) -> Tuple[List[Dict[str, Any]], float]:
        """Processa DataFrame do Mobills"""
        transacoes = []
        valor_total = 0.0
        
        for _, row in df.iterrows():
            try:
                # Extrai dados do Mobills
                data_str = str(row.get('Data', ''))
                descricao = str(row.get('Descrição', ''))
                categoria = str(row.get('Categoria', ''))
                valor_str = str(row.get('Valor', ''))
                
                # Processa data
                data_transacao = None
                try:
                    data_transacao = pd.to_datetime(data_str, format='%d/%m/%Y').date()
                except:
                    pass
                
                # Processa valor
                valor = ProcessadorArquivosReal._limpar_valor_monetario(valor_str)
                
                if valor > 0 and descricao:
                    transacao = {
                        'data_transacao': data_transacao,
                        'descricao': descricao.strip(),
                        'valor': valor,
                        'categoria': categoria.strip() if categoria else None
                    }
                    transacoes.append(transacao)
                    valor_total += valor
                    
            except Exception as e:
                continue
        
        return transacoes, valor_total
    
    @staticmethod
    def _processar_csv(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo CSV"""
        transacoes = []
        valor_total = 0.0
        
        try:
            # Detecta o delimitador
            with open(caminho_arquivo, 'r', encoding='utf-8') as file:
                sample = file.read(1024)
                delimiter = ';' if ';' in sample else ','
            
            # Lê o arquivo CSV
            with open(caminho_arquivo, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file, delimiter=delimiter)
                
                for row in reader:
                    if tipo_arquivo == 'fatura':
                        transacao = ProcessadorArquivosReal._processar_linha_fatura_csv(row)
                    else:
                        transacao = ProcessadorArquivosReal._processar_linha_mobills_csv(row)
                    
                    if transacao and transacao['valor'] > 0:
                        transacoes.append(transacao)
                        valor_total += transacao['valor']
                        
        except Exception as e:
            raise Exception(f"Erro ao processar CSV: {str(e)}")
            
        return transacoes, valor_total
    
    @staticmethod
    def _processar_linha_fatura_csv(row: Dict[str, str]) -> Dict[str, Any]:
        """Processa linha da fatura CSV"""
        transacao = {}
        
        # Mapeia colunas da fatura
        data_str = row.get('Data', '')
        estabelecimento = row.get('Estabelecimento', '')
        valor_str = row.get('Valor', '')
        
        # Processa data
        data_transacao = None
        try:
            data_transacao = datetime.strptime(data_str, '%d/%m/%Y').date()
        except:
            pass
        
        # Processa valor
        valor = ProcessadorArquivosReal._limpar_valor_monetario(valor_str)
        
        transacao = {
            'data_transacao': data_transacao,
            'descricao': estabelecimento.strip() if estabelecimento else '',
            'valor': valor,
            'categoria': None
        }
        
        return transacao
    
    @staticmethod
    def _processar_linha_mobills_csv(row: Dict[str, str]) -> Dict[str, Any]:
        """Processa linha do Mobills CSV"""
        transacao = {}
        
        # Mapeia colunas do Mobills
        data_str = row.get('Data', '')
        descricao = row.get('Descrição', '')
        categoria = row.get('Categoria', '')
        valor_str = row.get('Valor', '')
        
        # Processa data
        data_transacao = None
        try:
            data_transacao = datetime.strptime(data_str, '%d/%m/%Y').date()
        except:
            pass
        
        # Processa valor
        valor = ProcessadorArquivosReal._limpar_valor_monetario(valor_str)
        
        transacao = {
            'data_transacao': data_transacao,
            'descricao': descricao.strip() if descricao else '',
            'valor': valor,
            'categoria': categoria.strip() if categoria else None
        }
        
        return transacao
    
    @staticmethod
    def _processar_pdf(caminho_arquivo: str, tipo_arquivo: str) -> Tuple[List[Dict[str, Any]], float]:
        """Processa arquivo PDF"""
        transacoes = []
        valor_total = 0.0
        
        try:
            with pdfplumber.open(caminho_arquivo) as pdf:
                texto_completo = ""
                for pagina in pdf.pages:
                    texto_completo += pagina.extract_text() + "\n"
                
                transacoes, valor_total = ProcessadorArquivosReal._extrair_transacoes_pdf(texto_completo)
                    
        except Exception as e:
            raise Exception(f"Erro ao processar PDF: {str(e)}")
            
        return transacoes, valor_total
    
    @staticmethod
    def _extrair_transacoes_pdf(texto: str) -> Tuple[List[Dict[str, Any]], float]:
        """Extrai transações de PDF"""
        transacoes = []
        valor_total = 0.0
        
        # Padrões regex para diferentes formatos
        padroes_transacao = [
            r'(\d{2}/\d{2}/\d{4})\s+(.+?)\s+R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})',
            r'(\d{2}/\d{2})\s+(.+?)\s+R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})',
            r'(\d{1,2}/\d{1,2}(?:/\d{4})?)\s+(.+?)\s+(\d{1,3}(?:\.\d{3})*,\d{2})'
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
                    valor = ProcessadorArquivosReal._limpar_valor_monetario(valor_str)
                    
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
                    
                    if valor > 0:
                        transacoes.append({
                            'data_transacao': data_transacao,
                            'descricao': descricao.strip(),
                            'valor': valor,
                            'categoria': None
                        })
                        valor_total += valor
        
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

