# Nota de acesso cultural por bairro: tempo estimado até cada equipamento cultural,
# indo direto (ônibus/a pé) ou pela rede de metrô e trem, o que for mais rápido.
import json, math, heapq, sys, unicodedata
from shapely.geometry import shape
pontos_txt, distritos_geo, bairros_json, out = sys.argv[1:5]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
dec = lambda a, b: (-46 - int(a) / 1e5, -23 - int(b) / 1e5)  # lon, lat
def km(p, q):
    dx = (p[0] - q[0]) * 111.32 * math.cos(math.radians(23.6)); dy = (p[1] - q[1]) * 110.57
    return math.hypot(dx, dy)

est, cult = [], []
PESO = {'M': 1.0, 'T': 1.0, 'C': 1.5, 'B': 0.5}  # museus, teatro/cinema, centros culturais, bibliotecas
for item in open(pontos_txt).read().strip().split(';'):
    k, xy = item.split(':'); p = dec(*xy.split(','))
    if k[0] == 'S': est.append((k[1:], p))
    else: cult.append((k, p))

# Rede sobre trilhos: cada estação liga às 2 vizinhas mais próximas da mesma linha (até 6 km);
# baldeação entre estações a menos de 400 m, com 5 min.
VEL_TRILHO, PARADA, BALDEACAO = 35.0, 1.0, 5.0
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

# Até a estação: ônibus/a pé a 15 km/h efetivos (distância x1,3) + 5 min de espera, até 5 km.
# Da estação ao destino: a pé a 4,5 km/h (distância x1,3), até 1,5 km.
# Direto: 15 km/h efetivos + 5 min de espera.
VEL_ONIBUS, VEL_PE, ESPERA = 15.0, 4.5, 5.0
def tempos(o):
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
    for k, p in cult:
        d = km(o, p)
        best = d * 1.3 / VEL_PE * 60 if d <= 0.8 else d * 1.3 / VEL_ONIBUS * 60 + ESPERA
        for i, t in dist.items():
            e = km(est[i][1], p)
            if e <= 1.5: best = min(best, t + e * 1.3 / VEL_PE * 60)
        res.append((k, best))
    est_prox = min(km(o, p) for _, p in est)
    return res, est_prox

# Pontuação: cada lugar vale o peso do tipo se estiver a até 30 min, caindo até 0 em 60 min.
f = lambda t: 1.0 if t <= 30 else max(0.0, (60 - t) / 30)
geo = {norm(x['properties']['ds_nome']): shape(x['geometry']) for x in json.load(open(distritos_geo))['features']}
B = json.load(open(bairros_json))
rows = []
for r in B['rows']:
    g = geo[norm(r['bairro'])]
    o = g.centroid if g.contains(g.centroid) else g.representative_point()
    res, d_est = tempos((o.x, o.y))
    rows.append({'bairro': r['bairro'], 'indice': round(sum(PESO[k] * f(t) for k, t in res), 2),
                 'lugares_30min': sum(1 for _, t in res if t <= 30),
                 'lugares_45min': sum(1 for _, t in res if t <= 45),
                 'km_estacao': round(d_est, 1)})
n = len(rows)
for i, r in enumerate(sorted(rows, key=lambda r: r['indice'])): r['_p'] = i / (n - 1)
for r in rows: r['nota_cultura'] = round(10 * r.pop('_p'), 1)
rows.sort(key=lambda r: -r['nota_cultura'])
meta = [{'label': 'acesso.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'GeoSampa (dez/2026): estacao_metro e estacao_trem em operação (212); equipamento_cultura_museus (141), _teatro_cinema_show (133), _espacos_culturais (38), _bibliotecas (152). Limites dos distritos: GeoSampa via codigourbano/distritos-sp.'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
for r in rows[:12] + rows[-6:]: print(r)
