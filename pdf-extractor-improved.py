import pdfplumber
import pandas as pd
from tabulate import tabulate
import re

def extract_table_from_pdf(pdf_path):
    all_data = []
    current_item = None

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            lines = text.split('\n')
            
            for line in lines:
                if '|' not in line:
                    continue
                
                parts = [part.strip() for part in line.split('|') if part.strip()]
                
                # Pula linhas de cabeçalho
                if any(header in line for header in ['NÚMERO PATRIMONIAL', 'AGENCIA NACIONAL', 'RELAÇÃO DE BENS']):
                    continue
                    
                # Verifica se a linha começa com um número patrimonial
                if len(parts) >= 3 and re.match(r'^\d+$', parts[0]):
                    # Se temos um item atual, salvamos ele antes de começar um novo
                    if current_item:
                        all_data.append(current_item)
                    
                    # Inicializa novo item com a descrição da primeira linha
                    current_item = {
                        'NÚMERO PATRIMONIAL': parts[0],
                        'ITEM MATERIAL': parts[1],
                        'DESCRIÇÃO DO MATERIAL': parts[2],
                        'DATA TOMB': '',
                        'VALOR HISTÓRICO': '',
                        'UORG': '028347',
                        'DESTINAÇÃO': 'EM IMPLANTAÇÃO'
                    }
                
                # Se é uma linha com data e valor (geralmente a próxima linha após a descrição)
                elif current_item and len(parts) == 1:
                    # Procura por data e valor na linha
                    data_valor_match = re.search(r'(\d{2}/\d{2}/\d{4})\s+([\d.,]+)', parts[0])
                    if data_valor_match:
                        current_item['DATA TOMB'] = data_valor_match.group(1)
                        current_item['VALOR HISTÓRICO'] = data_valor_match.group(2)
                    else:
                        # Se não encontrou data e valor, pode ser continuação da descrição
                        # Vamos ignorar para manter apenas a primeira linha da descrição
                        continue
        
        # Não esquecer de adicionar o último item
        if current_item:
            all_data.append(current_item)
    
    return all_data

def main():
    pdf_path = 'Relatorio311224_COSIT.pdf'
    print(f"Processando arquivo: {pdf_path}")
    
    data = extract_table_from_pdf(pdf_path)
    
    if not data:
        print("Nenhum dado foi encontrado no arquivo!")
        return
        
    df = pd.DataFrame(data)
    
    # Limpa e padroniza os valores
    df['VALOR HISTÓRICO'] = df['VALOR HISTÓRICO'].str.replace('.', '').str.replace(',', '.')
    
    # Mostra as 10 primeiras linhas dos dados extraídos
    print("\nPrimeiras 10 linhas dos dados extraídos:")
    print("="*120)
    print(tabulate(df.head(10), headers='keys', tablefmt='psql', maxcolwidths=[None, None, 40, None, None, None, None]))
    
    # Informações sobre os dados extraídos
    print("\nInformações sobre os dados extraídos:")
    print(f"Total de registros: {len(df)}")
    print(f"Colunas: {', '.join(df.columns)}")
    
    # Verifica registros onde a data não foi encontrada
    registros_sem_data = df[df['DATA TOMB'] == '']
    registros_sem_valor = df[df['VALOR HISTÓRICO'] == '']
    
    if len(registros_sem_data) > 0:
        print(f"\nAtenção: {len(registros_sem_data)} registros sem data identificada.")
        print("Exemplos de números patrimoniais sem data:", registros_sem_data['NÚMERO PATRIMONIAL'].head().tolist())
    
    if len(registros_sem_valor) > 0:
        print(f"\nAtenção: {len(registros_sem_valor)} registros sem valor identificado.")
        print("Exemplos de números patrimoniais sem valor:", registros_sem_valor['NÚMERO PATRIMONIAL'].head().tolist())
    
    # Salva o CSV
    csv_path = 'Relatorio311224_COSIT.csv'
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"\nDados salvos em {csv_path}")

if __name__ == "__main__":
    main()