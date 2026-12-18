# Roubos a pedestre à noite por DP: ocorrências geocodificadas da SSP (SPDadosCriminais, nov/2025 a out/2026),
# só roubos em via pública ou a transeunte, das 18h às 6h (faixas Noite e Madrugada), contados dentro da área de cada DP.
import csv, json, sys
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
pts_csv, dps_geo, notas_json, out = sys.argv[1:5]
G = json.load(open(dps_geo))['features']
polys = [shape(f['geometry']) for f in G]; cods = [f['properties']['codigo_delegacia'] for f in G]
tree = STRtree(polys)
cont = {c: 0 for c in cods}; total = dentro = 0
for r in csv.DictReader(open(pts_csv)):
    if r['crime'] != 'roubo' or r['faixa'] not in ('Noite', 'Madrugada'): continue
    if not (r['tipo'] == 'transeunte' or (r['tipo'] == 'outros' and r['local'] == 'Via Pública')): continue
    total += 1
    try: p = Point(float(r['lon']), float(r['lat']))
    except ValueError: continue
    for i in tree.query(p):
        if polys[i].contains(p): cont[cods[i]] += 1; dentro += 1; break
notas = json.load(open(notas_json))['rows']
rows = [{'codigo': n['codigo'], 'roubos_noite_ano': cont.get(n['codigo'], 0),
         'roubos_noite_100k': round(cont.get(n['codigo'], 0) / n['moradores'] * 1e5, 1)} for n in notas]
meta = [{'label': 'noite.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': f'evandroalampi/mapa-roubos-sp-felt, ocorrencias_roubos_furtos_sp_12m.csv (SSP-SP SPDadosCriminais, nov/2025 a out/2026). {total} roubos noturnos a pedestre, {dentro} dentro das áreas dos DPs.'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
print(total, dentro); print(sorted(rows, key=lambda r: -r['roubos_noite_100k'])[:5]); print(sorted(rows, key=lambda r: r['roubos_noite_100k'])[:5])
