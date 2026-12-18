import csv, json, sys, unicodedata
from shapely.geometry import shape, mapping
from shapely.geometry.polygon import orient
src, geo_src, notas_json, out_geo, out_rows = sys.argv[1:6]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
oficial = {norm(r['nome_oficial_ssp']): r['codigo_delegacia'] for r in csv.DictReader(open(f'{src}/delegacias.csv'))}
notas = {r['codigo']: r for r in json.load(open(notas_json))['rows']}
F = ['nota', 'roubos_100k', 'cvli_100k', 'furtos_100k', 'estupros_100k']
acc = {}
for r in csv.DictReader(open(f'{src}/distritos_delegacias.csv')):
    c = oficial.get(norm(r['delegacia_oficial']))
    if c not in notas: continue
    d = acc.setdefault(r['distrito'], {'zona': r['zona'], 'pop': int(r['populacao_distrito']), 'w': 0, 'dps': [], **{k: 0 for k in F}})
    w = float(r['fracao_do_distrito'])
    d['w'] += w
    for k in F: d[k] += w * notas[c][k]
    d['dps'].append((w, notas[c]['delegacia']))
rows = []
for nome, d in acc.items():
    row = {'bairro': nome, 'zona': d['zona'], 'moradores': d['pop'],
           'dps': '; '.join(f'{n} ({round(w*100)}%)' for w, n in sorted(d['dps'], reverse=True) if w >= 0.05)}
    for k in F: row[k] = round(d[k] / d['w'], 1)
    rows.append(row)
rows.sort(key=lambda r: -r['nota'])
for i, r in enumerate(rows): r['posicao'] = i + 1
byname = {norm(r['bairro']): r['bairro'] for r in rows}
g = json.load(open(geo_src)); feats = []
for f in g['features']:
    nome = byname.get(norm(f['properties']['ds_nome']))
    if not nome: print('sem nota:', f['properties']['ds_nome']); continue
    geom = shape(f['geometry']).simplify(0.00025, preserve_topology=True)
    polys = [geom] if geom.geom_type == 'Polygon' else list(geom.geoms)
    polys = [orient(p, sign=-1.0) for p in polys]  # clockwise exterior for d3
    m = {'type': 'MultiPolygon', 'coordinates': [[[[round(x, 5), round(y, 5)] for x, y in ring] for ring in mapping(p)['coordinates']] for p in polys]}
    feats.append({'type': 'Feature', 'properties': {'bairro': nome}, 'geometry': m})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(out_geo, 'w'), separators=(',', ':'))
meta = [{'label': 'bairros.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'notas_dp.json + distritos_delegacias.csv (dadoscrimesp-dados, moradores por setor censitário) + limites dos distritos (GeoSampa, via codigourbano/distritos-sp)'}]
json.dump({'rows': rows, 'meta': meta}, open(out_rows, 'w'), ensure_ascii=False)
print(len(rows), len(feats))
for r in rows[:8] + rows[-8:]: print(r['posicao'], r['nota'], r['bairro'], r['zona'])
