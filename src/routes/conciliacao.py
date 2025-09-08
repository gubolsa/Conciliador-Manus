from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime

from src.models.conciliacao import (
    db, Fatura, RelatorioMobills, TransacaoFatura, 
    TransacaoMobills, ResultadoConciliacao
)
from src.services.processador_real import ProcessadorArquivosReal
from src.services.conciliador import ConciliadorTransacoes

conciliacao_bp = Blueprint('conciliacao', __name__)

# Configurações de upload
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'csv', 'xls', 'xlsx'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_upload_folder():
    upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), UPLOAD_FOLDER)
    if not os.path.exists(upload_path):
        os.makedirs(upload_path)
    return upload_path

@conciliacao_bp.route('/upload-fatura', methods=['POST'])
def upload_fatura():
    """Upload e processamento de fatura de cartão de crédito"""
    try:
        if 'arquivo' not in request.files:
            return jsonify({'erro': 'Nenhum arquivo enviado'}), 400
        
        arquivo = request.files['arquivo']
        
        if arquivo.filename == '':
            return jsonify({'erro': 'Nenhum arquivo selecionado'}), 400
        
        if not allowed_file(arquivo.filename):
            return jsonify({'erro': 'Formato de arquivo não suportado'}), 400
        
        # Salva o arquivo
        upload_path = create_upload_folder()
        filename = secure_filename(arquivo.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(upload_path, unique_filename)
        arquivo.save(filepath)
        
        # Processa o arquivo
        try:
            transacoes, valor_total = ProcessadorArquivosReal.processar_arquivo(filepath, 'fatura')
            
            # Salva no banco de dados
            fatura = Fatura(
                nome_arquivo=filename,
                valor_total=valor_total
            )
            db.session.add(fatura)
            db.session.flush()  # Para obter o ID
            
            # Salva as transações
            for transacao_data in transacoes:
                transacao = TransacaoFatura(
                    fatura_id=fatura.id,
                    data_transacao=transacao_data.get('data_transacao'),
                    descricao=transacao_data['descricao'],
                    valor=transacao_data['valor'],
                    categoria=transacao_data.get('categoria')
                )
                db.session.add(transacao)
            
            db.session.commit()
            
            # Remove o arquivo temporário
            os.remove(filepath)
            
            return jsonify({
                'sucesso': True,
                'fatura_id': fatura.id,
                'nome_arquivo': filename,
                'valor_total': valor_total,
                'total_transacoes': len(transacoes),
                'transacoes': [t.to_dict() for t in fatura.transacoes]
            })
            
        except Exception as e:
            # Remove o arquivo em caso de erro
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'erro': f'Erro ao processar arquivo: {str(e)}'}), 500
            
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/upload-mobills', methods=['POST'])
def upload_mobills():
    """Upload e processamento de relatório do Mobills"""
    try:
        if 'arquivo' not in request.files:
            return jsonify({'erro': 'Nenhum arquivo enviado'}), 400
        
        arquivo = request.files['arquivo']
        
        if arquivo.filename == '':
            return jsonify({'erro': 'Nenhum arquivo selecionado'}), 400
        
        if not allowed_file(arquivo.filename):
            return jsonify({'erro': 'Formato de arquivo não suportado'}), 400
        
        # Salva o arquivo
        upload_path = create_upload_folder()
        filename = secure_filename(arquivo.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(upload_path, unique_filename)
        arquivo.save(filepath)
        
        # Processa o arquivo
        try:
            transacoes, valor_total = ProcessadorArquivosReal.processar_arquivo(filepath, 'mobills')
            
            # Salva no banco de dados
            relatorio = RelatorioMobills(
                nome_arquivo=filename,
                valor_total=valor_total
            )
            db.session.add(relatorio)
            db.session.flush()  # Para obter o ID
            
            # Salva as transações
            for transacao_data in transacoes:
                transacao = TransacaoMobills(
                    relatorio_id=relatorio.id,
                    data_transacao=transacao_data.get('data_transacao'),
                    descricao=transacao_data['descricao'],
                    valor=transacao_data['valor'],
                    categoria=transacao_data.get('categoria')
                )
                db.session.add(transacao)
            
            db.session.commit()
            
            # Remove o arquivo temporário
            os.remove(filepath)
            
            return jsonify({
                'sucesso': True,
                'relatorio_id': relatorio.id,
                'nome_arquivo': filename,
                'valor_total': valor_total,
                'total_transacoes': len(transacoes),
                'transacoes': [t.to_dict() for t in relatorio.transacoes]
            })
            
        except Exception as e:
            # Remove o arquivo em caso de erro
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'erro': f'Erro ao processar arquivo: {str(e)}'}), 500
            
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/conciliar', methods=['POST'])
def conciliar():
    """Realiza a conciliação entre fatura e relatório do Mobills"""
    try:
        data = request.get_json()
        
        if not data or 'fatura_id' not in data or 'relatorio_id' not in data:
            return jsonify({'erro': 'IDs da fatura e relatório são obrigatórios'}), 400
        
        fatura_id = data['fatura_id']
        relatorio_id = data['relatorio_id']
        
        # Busca a fatura e relatório
        fatura = Fatura.query.get(fatura_id)
        relatorio = RelatorioMobills.query.get(relatorio_id)
        
        if not fatura:
            return jsonify({'erro': 'Fatura não encontrada'}), 404
        
        if not relatorio:
            return jsonify({'erro': 'Relatório não encontrado'}), 404
        
        # Prepara os dados para conciliação
        transacoes_fatura = [t.to_dict() for t in fatura.transacoes]
        transacoes_mobills = [t.to_dict() for t in relatorio.transacoes]
        
        # Realiza a conciliação
        conciliador = ConciliadorTransacoes(
            tolerancia_valor=data.get('tolerancia_valor', 0.01),
            tolerancia_dias=data.get('tolerancia_dias', 3),
            similaridade_minima=data.get('similaridade_minima', 0.6)
        )
        
        resultado = conciliador.conciliar(transacoes_fatura, transacoes_mobills)
        
        # Salva o resultado no banco
        resultado_conciliacao = ResultadoConciliacao(
            fatura_id=fatura_id,
            relatorio_id=relatorio_id,
            total_fatura=resultado['total_fatura'],
            total_relatorio=resultado['total_mobills'],
            diferenca=resultado['diferenca'],
            transacoes_conciliadas=len(resultado['conciliadas']),
            transacoes_nao_conciliadas_fatura=len(resultado['nao_conciliadas_fatura']),
            transacoes_nao_conciliadas_relatorio=len(resultado['nao_conciliadas_mobills'])
        )
        
        db.session.add(resultado_conciliacao)
        
        # Atualiza o status de conciliação das transações
        for conciliada in resultado['conciliadas']:
            # Busca as transações pelos IDs (assumindo que estão nos dados)
            transacao_fatura = TransacaoFatura.query.filter_by(
                fatura_id=fatura_id,
                descricao=conciliada['fatura']['descricao'],
                valor=conciliada['fatura']['valor']
            ).first()
            
            transacao_mobills = TransacaoMobills.query.filter_by(
                relatorio_id=relatorio_id,
                descricao=conciliada['mobills']['descricao'],
                valor=conciliada['mobills']['valor']
            ).first()
            
            if transacao_fatura and transacao_mobills:
                transacao_fatura.conciliada = True
                transacao_fatura.transacao_mobills_id = transacao_mobills.id
                transacao_mobills.conciliada = True
                transacao_mobills.transacao_fatura_id = transacao_fatura.id
        
        db.session.commit()
        
        # Gera relatório detalhado
        relatorio_detalhado = conciliador.gerar_relatorio_detalhado(resultado)
        
        return jsonify({
            'sucesso': True,
            'resultado_id': resultado_conciliacao.id,
            'resumo': {
                'total_fatura': resultado['total_fatura'],
                'total_mobills': resultado['total_mobills'],
                'diferenca': resultado['diferenca'],
                'percentual_conciliacao': resultado['percentual_conciliacao'],
                'transacoes_conciliadas': len(resultado['conciliadas']),
                'transacoes_nao_conciliadas_fatura': len(resultado['nao_conciliadas_fatura']),
                'transacoes_nao_conciliadas_mobills': len(resultado['nao_conciliadas_mobills'])
            },
            'detalhes': resultado,
            'relatorio_detalhado': relatorio_detalhado
        })
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/faturas', methods=['GET'])
def listar_faturas():
    """Lista todas as faturas carregadas"""
    try:
        faturas = Fatura.query.order_by(Fatura.data_upload.desc()).all()
        return jsonify({
            'sucesso': True,
            'faturas': [f.to_dict() for f in faturas]
        })
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/relatorios', methods=['GET'])
def listar_relatorios():
    """Lista todos os relatórios carregados"""
    try:
        relatorios = RelatorioMobills.query.order_by(RelatorioMobills.data_upload.desc()).all()
        return jsonify({
            'sucesso': True,
            'relatorios': [r.to_dict() for r in relatorios]
        })
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/resultados', methods=['GET'])
def listar_resultados():
    """Lista todos os resultados de conciliação"""
    try:
        resultados = ResultadoConciliacao.query.order_by(ResultadoConciliacao.data_conciliacao.desc()).all()
        return jsonify({
            'sucesso': True,
            'resultados': [r.to_dict() for r in resultados]
        })
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/resultado/<int:resultado_id>', methods=['GET'])
def obter_resultado(resultado_id):
    """Obtém detalhes de um resultado específico"""
    try:
        resultado = ResultadoConciliacao.query.get(resultado_id)
        
        if not resultado:
            return jsonify({'erro': 'Resultado não encontrado'}), 404
        
        # Busca transações conciliadas e não conciliadas
        transacoes_conciliadas = []
        transacoes_fatura = TransacaoFatura.query.filter_by(fatura_id=resultado.fatura_id).all()
        transacoes_mobills = TransacaoMobills.query.filter_by(relatorio_id=resultado.relatorio_id).all()
        
        for tf in transacoes_fatura:
            if tf.conciliada and tf.transacao_mobills_id:
                tm = TransacaoMobills.query.get(tf.transacao_mobills_id)
                if tm:
                    transacoes_conciliadas.append({
                        'fatura': tf.to_dict(),
                        'mobills': tm.to_dict()
                    })
        
        nao_conciliadas_fatura = [tf.to_dict() for tf in transacoes_fatura if not tf.conciliada]
        nao_conciliadas_mobills = [tm.to_dict() for tm in transacoes_mobills if not tm.conciliada]
        
        return jsonify({
            'sucesso': True,
            'resultado': resultado.to_dict(),
            'detalhes': {
                'conciliadas': transacoes_conciliadas,
                'nao_conciliadas_fatura': nao_conciliadas_fatura,
                'nao_conciliadas_mobills': nao_conciliadas_mobills
            }
        })
        
    except Exception as e:
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

@conciliacao_bp.route('/limpar-dados', methods=['DELETE'])
def limpar_dados():
    """Limpa todos os dados do sistema"""
    try:
        # Remove todas as tabelas em ordem para evitar problemas de chave estrangeira
        ResultadoConciliacao.query.delete()
        TransacaoFatura.query.delete()
        TransacaoMobills.query.delete()
        Fatura.query.delete()
        RelatorioMobills.query.delete()
        
        db.session.commit()
        
        return jsonify({
            'sucesso': True,
            'mensagem': 'Todos os dados foram removidos com sucesso'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'erro': f'Erro interno: {str(e)}'}), 500

