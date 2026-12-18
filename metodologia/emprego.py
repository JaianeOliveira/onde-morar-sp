# Nota de acesso a polos de emprego, com mais peso para os polos de tecnologia.
# Mesmo modelo de tempo do acesso cultural (acesso.py): direto de ônibus/a pé ou pela rede de metrô e trem.
import json, math, heapq, sys, unicodedata
from shapely.geometry import shape
pontos_txt, distritos_geo, bairros_json, out = sys.argv[1:5]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
dec = lambda a, b: (-46 - int(a) / 1e5, -23 - int(b) / 1e5)
def km(p, q):
    dx = (p[0] - q[0]) * 111.32 * math.cos(math.radians(23.6)); dy = (p[1] - q[1]) * 110.57
    return math.hypot(dx, dy)
est = []
for item in open(pontos_txt).read().strip().split(';'):
    k, xy = item.split(':')
    if k[0] == 'S': est.append((k[1:], dec(*xy.split(','))))
VEL_TRILHO, PARADA, BALDEACAO, VEL_ONIBUS, VEL_PE, ESPERA = 35.0, 1.0, 5.0, 15.0, 4.5, 5.0
adj = {i: [] for i in range(len(est))}
# Cada linha vira uma árvore geradora mínima das suas estações (liga as estações em sequência, com ramais).
for linha in {l for l, _ in est}:
    idx = [i for i, (l, _) in enumerate(est) if l == linha]
    dentro = {idx[0]}
    while len(dentro) < len(idx):
        d, i, j = min((km(est[i][1], est[j][1]), i, j) for i in dentro for j in idx if j not in dentro)
        dentro.add(j)
        t = d * 1.2 / VEL_TRILHO * 60 + PARADA
        adj[i].append((j, t)); adj[j].append((i, t))
for i, (li, pi) in enumerate(est):
    for j, (lj, pj) in enumerate(est):
        if i != j and km(pi, pj) < 0.4: adj[i].append((j, BALDEACAO if li != lj else 0.5))
def tempo(o, destinos):
    dist = {}; h = []
    for i, (_, p) in enumerate(est):
        d = km(o, p)
        if d <= 5:
            t = d * 1.3 / VEL_ONIBUS * 60 + ESPERA if d > 0.8 else d * 1.3 / VEL_PE * 60
            if t < dist.get(i, 1e9): dist[i] = t; heapq.heappush(h, (t, i))
    while h:
        t, i = heapq.heappop(h)
        if t > dist.get(i, 1e9): continue
        for j, w in adj[i]:
            if t + w < dist.get(j, 1e9): dist[j] = t + w; heapq.heappush(h, (t + w, j))
    res = []
    for p in destinos:
        d = km(o, p)
        best = d * 1.3 / VEL_PE * 60 if d <= 0.8 else d * 1.3 / VEL_ONIBUS * 60 + ESPERA
        for i, t in dist.items():
            e = km(est[i][1], p)
            if e <= 1.5: best = min(best, t + e * 1.3 / VEL_PE * 60)
        res.append(best)
    return res
# Polos, no ponto das estações de referência do GeoSampa. Peso maior = mais vagas de tecnologia.
POLOS = [('Faria Lima', (69399, 56716), 3), ('Vila Olímpia', (69285, 59345), 3), ('Berrini / Chucri Zaidan', (69698, 60528), 2),
         ('Pinheiros', (70170, 56718), 2), ('Paulista', (65442, 56316), 2), ('Centro', (64315, 54389), 1)]
dest = [dec(*xy) for _, xy, _ in POLOS]; pesos = [w for *_, w in POLOS]
geo = {norm(x['properties']['ds_nome']): shape(x['geometry']) for x in json.load(open(distritos_geo))['features']}
rows = []
for r in json.load(open(bairros_json))['rows']:
    g = geo[norm(r['bairro'])]; o = g.centroid if g.contains(g.centroid) else g.representative_point()
    ts = tempo((o.x, o.y), dest)
    row = {'bairro': r['bairro'], 'min_polos_tech': round(sum(t * w for t, w in zip(ts, pesos)) / sum(pesos)),
           'min_polo_mais_perto': round(min(ts))}
    row['polo_mais_perto'] = POLOS[ts.index(min(ts))][0]
    rows.append(row)
n = len(rows)
for i, r in enumerate(sorted(rows, key=lambda r: -r['min_polos_tech'])): r['nota_emprego'] = round(10 * i / (n - 1), 1)
rows.sort(key=lambda r: -r['nota_emprego'])
meta = [{'label': 'emprego.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Polos e pesos', 'value': '; '.join(f'{a} ({w})' for a, _, w in POLOS) + '. Pesos escolhidos por Claude para dar mais ênfase a vagas de tecnologia; não vêm de dados de emprego.'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
for r in rows[:8] + rows[-4:]: print(r)
