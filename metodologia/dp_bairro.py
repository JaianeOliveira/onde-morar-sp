# Parte dos moradores de cada bairro (distrito) que mora na área de cada DP, pelos setores censitários do Censo 2022.
import csv, json, sys, unicodedata
src, notas_json, out = sys.argv[1:4]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
oficial = {norm(r['nome_oficial_ssp']): r['codigo_delegacia'] for r in csv.DictReader(open(f'{src}/delegacias.csv'))}
validos = {r['codigo'] for r in json.load(open(notas_json))['rows']}
rows = []
for r in csv.DictReader(open(f'{src}/distritos_delegacias.csv')):
    c = oficial.get(norm(r['delegacia_oficial']))
    if c in validos: rows.append({'bairro': r['distrito'], 'codigo': c, 'fracao': float(r['fracao_do_distrito'])})
meta = [{'label': 'dp_bairro.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'JeanBR1993/dadoscrimesp-dados: distritos_delegacias.csv e delegacias.csv'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
print(len(rows))
