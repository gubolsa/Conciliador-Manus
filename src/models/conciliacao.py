from src.models.user import db
from datetime import datetime
import json

class Fatura(db.Model):
    __tablename__ = 'faturas'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_arquivo = db.Column(db.String(255), nullable=False)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)
    valor_total = db.Column(db.Float, nullable=False)
    transacoes = db.relationship('TransacaoFatura', backref='fatura', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'nome_arquivo': self.nome_arquivo,
            'data_upload': self.data_upload.isoformat(),
            'valor_total': self.valor_total,
            'transacoes': [t.to_dict() for t in self.transacoes]
        }

class RelatorioMobills(db.Model):
    __tablename__ = 'relatorios_mobills'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_arquivo = db.Column(db.String(255), nullable=False)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)
    valor_total = db.Column(db.Float, nullable=False)
    transacoes = db.relationship('TransacaoMobills', backref='relatorio', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'nome_arquivo': self.nome_arquivo,
            'data_upload': self.data_upload.isoformat(),
            'valor_total': self.valor_total,
            'transacoes': [t.to_dict() for t in self.transacoes]
        }

class TransacaoFatura(db.Model):
    __tablename__ = 'transacoes_fatura'
    
    id = db.Column(db.Integer, primary_key=True)
    fatura_id = db.Column(db.Integer, db.ForeignKey('faturas.id'), nullable=False)
    data_transacao = db.Column(db.Date, nullable=True)
    descricao = db.Column(db.String(500), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    categoria = db.Column(db.String(100), nullable=True)
    conciliada = db.Column(db.Boolean, default=False)
    transacao_mobills_id = db.Column(db.Integer, db.ForeignKey('transacoes_mobills.id'), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'data_transacao': self.data_transacao.isoformat() if self.data_transacao else None,
            'descricao': self.descricao,
            'valor': self.valor,
            'categoria': self.categoria,
            'conciliada': self.conciliada,
            'transacao_mobills_id': self.transacao_mobills_id
        }

class TransacaoMobills(db.Model):
    __tablename__ = 'transacoes_mobills'
    
    id = db.Column(db.Integer, primary_key=True)
    relatorio_id = db.Column(db.Integer, db.ForeignKey('relatorios_mobills.id'), nullable=False)
    data_transacao = db.Column(db.Date, nullable=True)
    descricao = db.Column(db.String(500), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    categoria = db.Column(db.String(100), nullable=True)
    conciliada = db.Column(db.Boolean, default=False)
    transacao_fatura_id = db.Column(db.Integer, db.ForeignKey('transacoes_fatura.id'), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'data_transacao': self.data_transacao.isoformat() if self.data_transacao else None,
            'descricao': self.descricao,
            'valor': self.valor,
            'categoria': self.categoria,
            'conciliada': self.conciliada,
            'transacao_fatura_id': self.transacao_fatura_id
        }

class ResultadoConciliacao(db.Model):
    __tablename__ = 'resultados_conciliacao'
    
    id = db.Column(db.Integer, primary_key=True)
    fatura_id = db.Column(db.Integer, db.ForeignKey('faturas.id'), nullable=False)
    relatorio_id = db.Column(db.Integer, db.ForeignKey('relatorios_mobills.id'), nullable=False)
    data_conciliacao = db.Column(db.DateTime, default=datetime.utcnow)
    total_fatura = db.Column(db.Float, nullable=False)
    total_relatorio = db.Column(db.Float, nullable=False)
    diferenca = db.Column(db.Float, nullable=False)
    transacoes_conciliadas = db.Column(db.Integer, default=0)
    transacoes_nao_conciliadas_fatura = db.Column(db.Integer, default=0)
    transacoes_nao_conciliadas_relatorio = db.Column(db.Integer, default=0)
    
    fatura = db.relationship('Fatura', backref='resultados_conciliacao')
    relatorio = db.relationship('RelatorioMobills', backref='resultados_conciliacao')
    
    def to_dict(self):
        return {
            'id': self.id,
            'fatura_id': self.fatura_id,
            'relatorio_id': self.relatorio_id,
            'data_conciliacao': self.data_conciliacao.isoformat(),
            'total_fatura': self.total_fatura,
            'total_relatorio': self.total_relatorio,
            'diferenca': self.diferenca,
            'transacoes_conciliadas': self.transacoes_conciliadas,
            'transacoes_nao_conciliadas_fatura': self.transacoes_nao_conciliadas_fatura,
            'transacoes_nao_conciliadas_relatorio': self.transacoes_nao_conciliadas_relatorio
        }

