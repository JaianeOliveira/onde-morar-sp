# Nota de mobilidade por bairro (transporte perto de casa), para os 96 bairros.
# Usa a mesma grade de quadrados de 250 m da análise por dentro do bairro e tira a média de cada bairro:
#  caminhada até a estação de metrô/trem mais próxima (50%), estações a até 1,5 km (20%), distância até corredor de ônibus (30%).
import json, math, sys, unicodedata
from shapely.geometry import shape, Point
from shapely.ops import unary_union
distritos_geo, bairros_json, geosampa_txt, corredores_geo, out = sys.argv[1:6]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
KX, KY = 111.32 * math.cos(math.radians(23.6)), 110.57
LADO = 0.25; DX, DY = LADO / KX, LADO / KY; X0, Y0 = -46.83, -24.01
km = lambda p, q: math.hypot((p[0] - q[0]) * KX, (p[1] - q[1]) * KY)
geo = {norm(f['properties']['ds_nome']): shape(f['geometry']) for f in json.load(open(distritos_geo))['features']}
dec = lambda a, b: (-46 - int(a) / 1e5, -23 - int(b) / 1e5)
est = list({(round(p[0], 4), round(p[1], 4)) for p in (dec(*x.split(':')[1].split(',')) for x in open(geosampa_txt).read().strip().split(';') if x[0] == 'S')})
cor = unary_union([shape(f['geometry']) for f in json.load(open(corredores_geo))['features'] if f['geometry']])
rows = []
for b in json.load(open(bairros_json))['rows']:
    g = geo[norm(b['bairro'])]; x0, y0, x1, y1 = g.bounds
    cs = []
    i = int((x0 - X0) // DX)
    while X0 + i * DX <= x1:
        j = int((y0 - Y0) // DY)
        while Y0 + j * DY <= y1:
            c = (X0 + (i + .5) * DX, Y0 + (j + .5) * DY)
            if g.contains(Point(c)):
                d = sorted(km(c, s) for s in est)
                cs.append((d[0] * 1.3 / 4.5 * 60, sum(1 for v in d if v <= 1.5), cor.distance(Point(c)) * KX))
            j += 1
        i += 1
    if not cs:
        c = g.representative_point(); d = sorted(km((c.x, c.y), s) for s in est)
        cs = [(d[0] * 1.3 / 4.5 * 60, sum(1 for v in d if v <= 1.5), cor.distance(c) * KX)]
    n = len(cs)
    rows.append({'bairro': b['bairro'], 'est_min_medio': round(sum(c[0] for c in cs) / n),
                 'pct_10min_estacao': round(100 * sum(1 for c in cs if c[0] <= 10) / n),
                 'estacoes_15km': round(sum(c[1] for c in cs) / n, 1), 'cor_km_medio': round(sum(c[2] for c in cs) / n, 1)})
def pos(k, maior_melhor):
    vals = sorted(r[k] for r in rows); n = len(vals)
    for r in rows:
        p = (sum(v < r[k] for v in vals) + (sum(v == r[k] for v in vals) - 1) / 2) / (n - 1)
        r['_' + k] = p if maior_melhor else 1 - p
pos('est_min_medio', False); pos('estacoes_15km', True); pos('cor_km_medio', False)
for r in rows:
    r['nota_mobilidade'] = round(10 * (0.5 * r.pop('_est_min_medio') + 0.2 * r.pop('_estacoes_15km') + 0.3 * r.pop('_cor_km_medio')), 1)
meta = [{'label': 'mobilidade.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'GeoSampa (dez/2026): 211 estações de metrô e trem em operação. Corredores de ônibus municipais: GeoSampa via nucleo-digital/sp-mapas (camada antiga). Limites dos distritos: GeoSampa via codigourbano/distritos-sp.'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
s = sorted(rows, key=lambda r: -r['nota_mobilidade'])
print([(r['bairro'], r['nota_mobilidade'], r['est_min_medio']) for r in s[:8]]); print([(r['bairro'], r['nota_mobilidade']) for r in s[-5:]])
for b in ['Água Rasa', 'Pinheiros', 'Tucuruvi', 'Cambuci']: print([ (r['bairro'], r['nota_mobilidade'], r['est_min_medio'], r['pct_10min_estacao']) for r in rows if r['bairro']==b])
