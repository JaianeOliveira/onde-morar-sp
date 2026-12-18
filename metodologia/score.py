import gzip, csv, json, math, sys
src = sys.argv[1]; out = sys.argv[2]
dele = {r['codigo_delegacia']: r for r in csv.DictReader(open(f'{src}/delegacias.csv'))}
months = [(2026, m) for m in range(10, 0, -1)] + [(2025, m) for m in range(12, 0, -1)] + [(2024, m) for m in range(12, 0, -1)] + [(2023, m) for m in range(12, 10, -1)]
m12 = set(months[:12]); m36 = set(months[:36])
CAT = {
 'cvli': (['HOMICÍDIO DOLOSO (2)', 'LATROCÍNIO', 'LESÃO CORPORAL SEGUIDA DE MORTE'], ['HOMICÍDIO DOLOSO POR ACIDENTE DE TRÂNSITO'], m36, 3),
 'estupros': (['TOTAL DE ESTUPRO (4)'], [], m36, 3),
 'roubos': (['TOTAL DE ROUBO - OUTROS (1)', 'ROUBO DE VEÍCULO'], [], m12, 1),
 'furtos': (['FURTO - OUTROS', 'FURTO DE VEÍCULO'], [], m12, 1),
}
tot = {c: {k: 0 for k in CAT} for c in dele}
for x in csv.DictReader(gzip.open(f'{src}/ocorrencias_mensais.csv.gz', 'rt')):
    c = x['codigo_delegacia']
    if c not in tot: continue
    ym = (int(x['ano']), int(x['mes']))
    for k, (plus, minus, win, _) in CAT.items():
        if ym in win:
            if x['categoria_ssp'] in plus: tot[c][k] += float(x['casos'] or 0)
            if x['categoria_ssp'] in minus: tot[c][k] -= float(x['casos'] or 0)
W = {'roubos': .40, 'cvli': .30, 'furtos': .20, 'estupros': .10}
rows = []
for c, d in dele.items():
    pop = int(d['moradores_censo2022'] or 0)
    if pop < 10000: continue
    r = {'codigo': c, 'delegacia': d['delegacia'], 'zona': d['zona'], 'moradores': pop, 'distritos': d['distritos']}
    for k, (_, _, _, yrs) in CAT.items():
        r[k + '_ano'] = round(tot[c][k] / yrs, 1)
        r[k + '_100k'] = round(tot[c][k] / yrs / pop * 1e5, 1)
    rows.append(r)
n = len(rows)
for k in W:
    order = sorted(rows, key=lambda r: r[k + '_100k'])
    for i, r in enumerate(order): r['_p_' + k] = i / (n - 1)
for r in rows: r['_risk'] = sum(W[k] * r['_p_' + k] for k in W)
lo = min(r['_risk'] for r in rows); hi = max(r['_risk'] for r in rows)
for r in rows: r['nota'] = round(10 * (hi - r['_risk']) / (hi - lo), 1)
rows.sort(key=lambda r: -r['nota'])
for i, r in enumerate(rows): r['posicao'] = i + 1
cols = ['posicao', 'codigo', 'delegacia', 'zona', 'distritos', 'moradores', 'nota', 'roubos_100k', 'cvli_100k', 'furtos_100k', 'estupros_100k', 'roubos_ano', 'cvli_ano', 'furtos_ano', 'estupros_ano']
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
for r in rows[:10] + rows[-10:]: print(r['posicao'], r['nota'], r['delegacia'], r['zona'], r['roubos_100k'], r['cvli_100k'])
