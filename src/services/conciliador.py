from typing import List, Dict, Any, Tuple
from difflib import SequenceMatcher
import re
from datetime import datetime, timedelta

class ConciliadorTransacoes:
    
    def __init__(self, tolerancia_valor: float = 0.01, tolerancia_dias: int = 3, similaridade_minima: float = 0.6):
        """
        Inicializa o conciliador com parâmetros de tolerância
        
        Args:
            tolerancia_valor: Diferença máxima permitida entre valores (em reais)
            tolerancia_dias: Diferença máxima permitida entre datas (em dias)
            similaridade_minima: Similaridade mínima entre descrições (0.0 a 1.0)
        """
        self.tolerancia_valor = tolerancia_valor
        self.tolerancia_dias = tolerancia_dias
        self.similaridade_minima = similaridade_minima
    
    def conciliar(self, transacoes_fatura: List[Dict], transacoes_mobills: List[Dict]) -> Dict[str, Any]:
        """
        Realiza a conciliação entre transações da fatura e do Mobills
        
        Args:
            transacoes_fatura: Lista de transações da fatura
            transacoes_mobills: Lista de transações do Mobills
            
        Returns:
            Dicionário com resultado da conciliação
        """
        resultado = {
            'conciliadas': [],
            'nao_conciliadas_fatura': [],
            'nao_conciliadas_mobills': [],
            'total_fatura': sum(t['valor'] for t in transacoes_fatura),
            'total_mobills': sum(t['valor'] for t in transacoes_mobills),
            'diferenca': 0.0,
            'percentual_conciliacao': 0.0
        }
        
        # Cria cópias das listas para manipulação
        fatura_restante = transacoes_fatura.copy()
        mobills_restante = transacoes_mobills.copy()
        
        # Primeira passada: correspondência exata por valor e descrição similar
        for i, transacao_fatura in enumerate(fatura_restante[:]):
            melhor_match = None
            melhor_score = 0.0
            melhor_indice = -1
            
            for j, transacao_mobills in enumerate(mobills_restante):
                score = self._calcular_similaridade(transacao_fatura, transacao_mobills)
                
                if score > melhor_score and score >= self.similaridade_minima:
                    melhor_match = transacao_mobills
                    melhor_score = score
                    melhor_indice = j
            
            if melhor_match:
                # Adiciona à lista de conciliadas
                resultado['conciliadas'].append({
                    'fatura': transacao_fatura,
                    'mobills': melhor_match,
                    'score_similaridade': melhor_score,
                    'diferenca_valor': abs(transacao_fatura['valor'] - melhor_match['valor']),
                    'diferenca_dias': self._calcular_diferenca_dias(
                        transacao_fatura.get('data_transacao'),
                        melhor_match.get('data_transacao')
                    )
                })
                
                # Remove das listas restantes
                fatura_restante.remove(transacao_fatura)
                mobills_restante.pop(melhor_indice)
        
        # Segunda passada: correspondência apenas por valor (para casos sem descrição clara)
        for transacao_fatura in fatura_restante[:]:
            for transacao_mobills in mobills_restante[:]:
                if self._valores_similares(transacao_fatura['valor'], transacao_mobills['valor']):
                    # Verifica se as datas são compatíveis (se disponíveis)
                    if self._datas_compativeis(
                        transacao_fatura.get('data_transacao'),
                        transacao_mobills.get('data_transacao')
                    ):
                        resultado['conciliadas'].append({
                            'fatura': transacao_fatura,
                            'mobills': transacao_mobills,
                            'score_similaridade': 0.5,  # Score baixo para match apenas por valor
                            'diferenca_valor': abs(transacao_fatura['valor'] - transacao_mobills['valor']),
                            'diferenca_dias': self._calcular_diferenca_dias(
                                transacao_fatura.get('data_transacao'),
                                transacao_mobills.get('data_transacao')
                            )
                        })
                        
                        fatura_restante.remove(transacao_fatura)
                        mobills_restante.remove(transacao_mobills)
                        break
        
        # Adiciona transações não conciliadas
        resultado['nao_conciliadas_fatura'] = fatura_restante
        resultado['nao_conciliadas_mobills'] = mobills_restante
        
        # Calcula diferença total e percentual de conciliação
        resultado['diferenca'] = resultado['total_fatura'] - resultado['total_mobills']
        
        total_transacoes = len(transacoes_fatura) + len(transacoes_mobills)
        if total_transacoes > 0:
            resultado['percentual_conciliacao'] = (len(resultado['conciliadas']) * 2) / total_transacoes * 100
        
        return resultado
    
    def _calcular_similaridade(self, transacao1: Dict, transacao2: Dict) -> float:
        """Calcula a similaridade entre duas transações"""
        score_total = 0.0
        peso_total = 0.0
        
        # Similaridade de valor (peso 40%)
        if self._valores_similares(transacao1['valor'], transacao2['valor']):
            score_total += 1.0 * 0.4
        else:
            # Penaliza diferenças grandes de valor
            diferenca_percentual = abs(transacao1['valor'] - transacao2['valor']) / max(transacao1['valor'], transacao2['valor'])
            score_valor = max(0, 1 - diferenca_percentual)
            score_total += score_valor * 0.4
        peso_total += 0.4
        
        # Similaridade de descrição (peso 40%)
        desc1 = self._normalizar_descricao(transacao1.get('descricao', ''))
        desc2 = self._normalizar_descricao(transacao2.get('descricao', ''))
        
        if desc1 and desc2:
            similaridade_desc = SequenceMatcher(None, desc1, desc2).ratio()
            score_total += similaridade_desc * 0.4
            peso_total += 0.4
        
        # Similaridade de data (peso 20%)
        data1 = transacao1.get('data_transacao')
        data2 = transacao2.get('data_transacao')
        
        if data1 and data2:
            if self._datas_compativeis(data1, data2):
                score_total += 1.0 * 0.2
            else:
                # Penaliza diferenças grandes de data
                diferenca_dias = abs((data1 - data2).days)
                score_data = max(0, 1 - (diferenca_dias / 30))  # Penaliza após 30 dias
                score_total += score_data * 0.2
            peso_total += 0.2
        
        return score_total / peso_total if peso_total > 0 else 0.0
    
    def _valores_similares(self, valor1: float, valor2: float) -> bool:
        """Verifica se dois valores são similares dentro da tolerância"""
        return abs(valor1 - valor2) <= self.tolerancia_valor
    
    def _datas_compativeis(self, data1, data2) -> bool:
        """Verifica se duas datas são compatíveis dentro da tolerância"""
        if not data1 or not data2:
            return True  # Se uma das datas não existe, considera compatível
        
        diferenca = abs((data1 - data2).days)
        return diferenca <= self.tolerancia_dias
    
    def _calcular_diferenca_dias(self, data1, data2) -> int:
        """Calcula a diferença em dias entre duas datas"""
        if not data1 or not data2:
            return 0
        
        return abs((data1 - data2).days)
    
    def _normalizar_descricao(self, descricao: str) -> str:
        """Normaliza uma descrição para comparação"""
        if not descricao:
            return ""
        
        # Converte para minúsculas
        descricao = descricao.lower()
        
        # Remove caracteres especiais e espaços extras
        descricao = re.sub(r'[^\w\s]', ' ', descricao)
        descricao = re.sub(r'\s+', ' ', descricao).strip()
        
        # Remove palavras comuns que não ajudam na identificação
        palavras_irrelevantes = [
            'ltda', 'sa', 'me', 'epp', 'eireli', 'compra', 'pagamento', 'transacao',
            'cartao', 'credito', 'debito', 'pix', 'ted', 'doc', 'transferencia'
        ]
        
        palavras = descricao.split()
        palavras_filtradas = [p for p in palavras if p not in palavras_irrelevantes and len(p) > 2]
        
        return ' '.join(palavras_filtradas)
    
    def gerar_relatorio_detalhado(self, resultado_conciliacao: Dict) -> str:
        """Gera um relatório detalhado da conciliação"""
        relatorio = []
        
        relatorio.append("=== RELATÓRIO DE CONCILIAÇÃO ===\n")
        
        # Resumo geral
        relatorio.append("RESUMO GERAL:")
        relatorio.append(f"Total Fatura: R$ {resultado_conciliacao['total_fatura']:.2f}")
        relatorio.append(f"Total Mobills: R$ {resultado_conciliacao['total_mobills']:.2f}")
        relatorio.append(f"Diferença: R$ {resultado_conciliacao['diferenca']:.2f}")
        relatorio.append(f"Percentual de Conciliação: {resultado_conciliacao['percentual_conciliacao']:.1f}%")
        relatorio.append("")
        
        # Transações conciliadas
        relatorio.append(f"TRANSAÇÕES CONCILIADAS ({len(resultado_conciliacao['conciliadas'])}):")
        for i, conciliada in enumerate(resultado_conciliacao['conciliadas'], 1):
            fatura = conciliada['fatura']
            mobills = conciliada['mobills']
            
            relatorio.append(f"{i}. Fatura: {fatura['descricao']} - R$ {fatura['valor']:.2f}")
            relatorio.append(f"   Mobills: {mobills['descricao']} - R$ {mobills['valor']:.2f}")
            relatorio.append(f"   Similaridade: {conciliada['score_similaridade']:.2f}")
            if conciliada['diferenca_valor'] > 0:
                relatorio.append(f"   Diferença de valor: R$ {conciliada['diferenca_valor']:.2f}")
            relatorio.append("")
        
        # Transações não conciliadas da fatura
        relatorio.append(f"TRANSAÇÕES NÃO CONCILIADAS - FATURA ({len(resultado_conciliacao['nao_conciliadas_fatura'])}):")
        for i, transacao in enumerate(resultado_conciliacao['nao_conciliadas_fatura'], 1):
            relatorio.append(f"{i}. {transacao['descricao']} - R$ {transacao['valor']:.2f}")
        relatorio.append("")
        
        # Transações não conciliadas do Mobills
        relatorio.append(f"TRANSAÇÕES NÃO CONCILIADAS - MOBILLS ({len(resultado_conciliacao['nao_conciliadas_mobills'])}):")
        for i, transacao in enumerate(resultado_conciliacao['nao_conciliadas_mobills'], 1):
            relatorio.append(f"{i}. {transacao['descricao']} - R$ {transacao['valor']:.2f}")
        
        return "\n".join(relatorio)

