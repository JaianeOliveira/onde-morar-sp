# Análise por dentro do bairro: grade de quadrados de 250 m nos bairros com nota final 5 ou mais (pesos padrão).
# Cada quadrado recebe três notas de 0 a 10, comparando todos os quadrados desses bairros:
#  - Mobilidade: caminhada até a estação de metrô/trem mais próxima (50%), estações a até 1,5 km (20%),
#    distância até um corredor de ônibus municipal (30%).
#  - Segurança: roubos na rua à noite por km² (50%) e risco de roubo/furto por pedestre nas ruas do quadrado (50%).
#  - Vida a pé: pedestres por dia nas ruas do quadrado (40%), densidade de ruas (30%) e equipamentos culturais a até 500 m (30%).
import csv, json, math, sys, bisect, unicodedata
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union
(sel_json, distritos_geo, ruas_geo, pontos_csv, geosampa_txt, corredores_geo, out) = sys.argv[1:8]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
KX, KY = 111.32 * math.cos(math.radians(23.6)), 110.57
LADO = 0.25  # km
DX, DY = LADO / KX, LADO / KY
X0, Y0 = -46.83, -24.01
sel = json.load(open(sel_json))
geo = {norm(f['properties']['ds_nome']): shape(f['geometry']) for f in json.load(open(distritos_geo))['features']}
def km(p, q): return math.hypot((p[0] - q[0]) * KX, (p[1] - q[1]) * KY)
cell = lambda x, y: (int((x - X0) // DX), int((y - Y0) // DY))
center = lambda i, j: (X0 + (i + .5) * DX, Y0 + (j + .5) * DY)
# 1) quadrados de cada bairro
C = {}
for b in sel:
    g = geo[norm(b)]; x0, y0, x1, y1 = g.bounds
    i0, j0 = cell(x0, y0); i1, j1 = cell(x1, y1)
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            cx, cy = center(i, j)
            if g.contains(Point(cx, cy)):
                C[(i, j)] = dict(b=b, ruas_m=0.0, ped_m=0.0, risco_m=0.0, risco_len=0.0, rn=0, rt=0)
print('quadrados', len(C))
# 2) ruas: comprimento, pedestres e risco por pedestre (pelo ponto médio de cada trecho)
for f in json.load(open(ruas_geo))['features']:
    p = f['properties']; g = shape(f['geometry'])
    if g.is_empty: continue
    m = g.interpolate(0.5, normalized=True); k = cell(m.x, m.y)
    if k not in C: continue
    c = C[k]; L = p.get('comp_m') or 0
    c['ruas_m'] += L; c['ped_m'] += (p.get('pedestres_dia') or 0) * L
    if p.get('risco_indice') is not None: c['risco_m'] += p['risco_indice'] * L; c['risco_len'] += L
# 3) roubos na rua (via pública ou a transeunte), à noite (18h-6h) e no total
for r in csv.DictReader(open(pontos_csv)):
    if r['crime'] != 'roubo': continue
    if not (r['tipo'] == 'transeunte' or (r['tipo'] == 'outros' and r['local'] == 'Via Pública')): continue
    try: k = cell(float(r['lon']), float(r['lat']))
    except ValueError: continue
    if k in C:
        C[k]['rt'] += 1
        if r['faixa'] in ('Noite', 'Madrugada'): C[k]['rn'] += 1
# 4) estações e equipamentos culturais (GeoSampa)
dec = lambda a, b: (-46 - int(a) / 1e5, -23 - int(b) / 1e5)
est, cult = [], []
for item in open(geosampa_txt).read().strip().split(';'):
    t, xy = item.split(':'); p = dec(*xy.split(','))
    (est if t[0] == 'S' else cult).append(p)
est = list({(round(x, 4), round(y, 4)) for x, y in est})
# 5) corredores de ônibus municipais
cor = unary_union([shape(f['geometry']) for f in json.load(open(corredores_geo))['features'] if f['geometry']])
rows = []
for (i, j), c in C.items():
    cx, cy = center(i, j); o = (cx, cy)
    d = sorted(km(o, s) for s in est)
    dcor = cor.distance(Point(cx, cy)) * KX if not cor.is_empty else 99
    area = LADO * LADO
    rows.append(dict(b=c['b'], x=round(cx, 5), y=round(cy, 5),
        est_min=round(d[0] * 1.3 / 4.5 * 60), est_15=sum(1 for v in d if v <= 1.5), cor_km=round(dcor, 2),
        rn=c['rn'], rt=c['rt'], risco=round(c['risco_m'] / c['risco_len'], 2) if c['risco_len'] else None,
        ped=round(c['ped_m'] / c['ruas_m']) if c['ruas_m'] else 0, ruas_km=round(c['ruas_m'] / 1000, 2),
        cult500=sum(1 for p in cult if km(o, p) <= 0.5)))
def pct(vals):
    s = sorted(vals); n = len(s)
    return lambda v: (bisect.bisect_left(s, v) + (bisect.bisect_right(s, v) - bisect.bisect_left(s, v) - 1) / 2) / (n - 1)
P = {k: pct([r[k] for r in rows if r[k] is not None]) for k in ['est_min', 'est_15', 'cor_km', 'rn', 'risco', 'ped', 'ruas_km', 'cult500']}
for r in rows:
    r['mob'] = round(10 * (0.5 * (1 - P['est_min'](r['est_min'])) + 0.2 * P['est_15'](r['est_15']) + 0.3 * (1 - P['cor_km'](r['cor_km']))), 1)
    s = [1 - P['rn'](r['rn'])] + ([1 - P['risco'](r['risco'])] if r['risco'] is not None else [])
    r['seg'] = round(10 * sum(s) / len(s), 1)
    r['pe'] = round(10 * (0.4 * P['ped'](r['ped']) + 0.3 * P['ruas_km'](r['ruas_km']) + 0.3 * P['cult500'](r['cult500'])), 1)
    r['media'] = round((r['mob'] + r['seg'] + r['pe']) / 3, 1)
meta = [{'label': 'grade.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'Quadrados de 250 m. Ruas, pedestres por dia e risco por pedestre: evandroalampi/mapa-roubos-sp-felt (SSP-SP nov/2025 a out/2026 e Pesquisa OD 2023 do Metrô). Estações e equipamentos culturais: GeoSampa (dez/2026). Corredores de ônibus: GeoSampa via nucleo-digital/sp-mapas (camada de corredores existentes, desatualizada). Bairros: nota final 5 ou mais com os pesos padrão.'},
        {'label': 'Tamanho do quadrado (graus)', 'value': f'{DX:.6f} x {DY:.6f}'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), sum(1 for r in rows if r['risco'] is None))
import statistics
for b in ['Pinheiros', 'Vila Mariana', 'Água Rasa']:
    rr = [r for r in rows if r['b'] == b]; print(b, len(rr), statistics.mean(r['mob'] for r in rr), statistics.mean(r['seg'] for r in rr), statistics.mean(r['pe'] for r in rr))
