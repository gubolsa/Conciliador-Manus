from src.services.processador_real import ProcessadorArquivosReal
from src.services.conciliador import ConciliadorTransacoes

def testar_processamento():
    print("=== TESTANDO PROCESSAMENTO DOS ARQUIVOS REAIS ===\n")
    
    # Testa processamento da fatura
    print("1. Processando Fatura.csv...")
    try:
        transacoes_fatura, total_fatura = ProcessadorArquivosReal.processar_arquivo('Fatura.csv', 'fatura')
        print(f"   ✓ Fatura processada com sucesso!")
        print(f"   ✓ Total de transações: {len(transacoes_fatura)}")
        print(f"   ✓ Valor total: R$ {total_fatura:.2f}")
        print(f"   ✓ Primeiras 3 transações:")
        for i, t in enumerate(transacoes_fatura[:3]):
            print(f"      {i+1}. {t['descricao']} - R$ {t['valor']:.2f}")
    except Exception as e:
        print(f"   ✗ Erro ao processar fatura: {e}")
        return
    
    print()
    
    # Testa processamento do Mobills
    print("2. Processando Mobills.xlsx...")
    try:
        transacoes_mobills, total_mobills = ProcessadorArquivosReal.processar_arquivo('Mobills.xlsx', 'mobills')
        print(f"   ✓ Mobills processado com sucesso!")
        print(f"   ✓ Total de transações: {len(transacoes_mobills)}")
        print(f"   ✓ Valor total: R$ {total_mobills:.2f}")
        print(f"   ✓ Primeiras 3 transações:")
        for i, t in enumerate(transacoes_mobills[:3]):
            print(f"      {i+1}. {t['descricao']} - R$ {t['valor']:.2f}")
    except Exception as e:
        print(f"   ✗ Erro ao processar Mobills: {e}")
        return
    
    print()
    
    # Testa conciliação
    print("3. Realizando conciliação...")
    try:
        conciliador = ConciliadorTransacoes(
            tolerancia_valor=0.01,
            tolerancia_dias=7,  # Aumentando tolerância de dias
            similaridade_minima=0.4  # Diminuindo similaridade mínima
        )
        
        resultado = conciliador.conciliar(transacoes_fatura, transacoes_mobills)
        
        print(f"   ✓ Conciliação realizada com sucesso!")
        print(f"   ✓ Total Fatura: R$ {resultado['total_fatura']:.2f}")
        print(f"   ✓ Total Mobills: R$ {resultado['total_mobills']:.2f}")
        print(f"   ✓ Diferença: R$ {resultado['diferenca']:.2f}")
        print(f"   ✓ Transações conciliadas: {len(resultado['conciliadas'])}")
        print(f"   ✓ Não conciliadas (Fatura): {len(resultado['nao_conciliadas_fatura'])}")
        print(f"   ✓ Não conciliadas (Mobills): {len(resultado['nao_conciliadas_mobills'])}")
        print(f"   ✓ Percentual de conciliação: {resultado['percentual_conciliacao']:.1f}%")
        
        if resultado['conciliadas']:
            print(f"\n   Exemplos de transações conciliadas:")
            for i, c in enumerate(resultado['conciliadas'][:3]):
                print(f"      {i+1}. Fatura: {c['fatura']['descricao']} (R$ {c['fatura']['valor']:.2f})")
                print(f"         Mobills: {c['mobills']['descricao']} (R$ {c['mobills']['valor']:.2f})")
                print(f"         Similaridade: {c['score_similaridade']:.2f}")
        
    except Exception as e:
        print(f"   ✗ Erro na conciliação: {e}")
        return
    
    print("\n=== TESTE CONCLUÍDO COM SUCESSO! ===")

if __name__ == "__main__":
    testar_processamento()

