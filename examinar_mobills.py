import pandas as pd
import sys

try:
    # Lê o arquivo Excel
    df = pd.read_excel('Mobills.xlsx')
    
    print("=== ESTRUTURA DO ARQUIVO MOBILLS ===")
    print(f"Número de linhas: {len(df)}")
    print(f"Número de colunas: {len(df.columns)}")
    print("\nColunas encontradas:")
    for i, col in enumerate(df.columns):
        print(f"{i+1}. {col}")
    
    print("\n=== PRIMEIRAS 10 LINHAS ===")
    print(df.head(10).to_string())
    
    print("\n=== TIPOS DE DADOS ===")
    print(df.dtypes)
    
    # Verifica se há colunas de valor
    valor_cols = [col for col in df.columns if any(word in col.lower() for word in ['valor', 'amount', 'preco', 'price'])]
    if valor_cols:
        print(f"\nColunas de valor encontradas: {valor_cols}")
        for col in valor_cols:
            print(f"Soma da coluna {col}: {df[col].sum()}")
    
except Exception as e:
    print(f"Erro ao processar arquivo: {e}")
    sys.exit(1)

