# Notas de comércio, alagamento e áreas verdes por bairro (distrito), a partir de agregados do GeoSampa
# calculados no navegador sobre os limites oficiais dos distritos (geoportal:distrito_municipal).
#  - geosampa_distritos.txt: distrito | área km² | ocorrências de alagamento e inundação (jan-nov/2026, Defesa Civil/SIGRC)
#    | média de hectares de parque (até 50 ha por parque) a até 1 km de cada ponto de uma grade de 400 m | nº de praças | ha de praças
#  - geosampa_uso_solo.txt: distrito | quadras fiscais | área construída (mil m²) | área de comércio e serviços (mil m²), IPTU 2021
import json, sys, unicodedata
dist_txt, uso_txt, bairros_json, out = sys.argv[1:5]
norm = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper().strip()
D = {}
for x in open(dist_txt).read().strip().split(';'):
    n, area, occ, pq, npr, hapr = x.split('|')
    D[norm(n)] = dict(area=float(area), occ=int(occ), parque_ha=float(pq), pracas=int(npr), pracas_ha=float(hapr))
for x in open(uso_txt).read().strip().split(';'):
    n, nq, constr, com = x.split('|')
    D[norm(n)].update(constr=int(constr), com=int(com))
def nota(rows, chave, maior_melhor=True):
    # posição de 0 a 10 entre os bairros, empates com a mesma nota
    vals = sorted(r[chave] for r in rows); n = len(vals)
    for r in rows:
        menores = sum(v < r[chave] for v in vals); iguais = sum(v == r[chave] for v in vals)
        p = (menores + (iguais - 1) / 2) / (n - 1)
        r['_' + chave] = p if maior_melhor else 1 - p
rows = []
for b in json.load(open(bairros_json))['rows']:
    d = D[norm(b['bairro'])]
    rows.append({'bairro': b['bairro'],
                 'pct_comercio': round(100 * d['com'] / d['constr'], 1) if d['constr'] else 0.0,
                 'comercio_mil_m2_km2': round(d['com'] / d['area'], 1),
                 'alag_por_km2': round(d['occ'] / d['area'], 2), 'alag_ocorrencias': d['occ'],
                 'parque_ha_1km': d['parque_ha'], 'pracas': d['pracas'],
                 'pracas_ha_km2': round(d['pracas_ha'] / d['area'], 2)})
for k, mm in [('pct_comercio', True), ('comercio_mil_m2_km2', True), ('alag_por_km2', False), ('parque_ha_1km', True), ('pracas_ha_km2', True)]:
    nota(rows, k, mm)
for r in rows:
    r['nota_comercio'] = round(10 * (r.pop('_pct_comercio') + r.pop('_comercio_mil_m2_km2')) / 2, 1)
    r['nota_alagamento'] = round(10 * r.pop('_alag_por_km2'), 1)
    r['nota_parques'] = round(10 * (0.7 * r.pop('_parque_ha_1km') + 0.3 * r.pop('_pracas_ha_km2')), 1)
meta = [{'label': 'extras.py', 'value': open(sys.argv[0]).read(), 'type': 'code', 'lang': 'python'},
        {'label': 'Entrada', 'value': 'GeoSampa (dez/2026): risco_ocorrencia_alagamento e risco_ocorrencia_inundacao (689 ocorrências de jan a nov/2026), GEOSAMPA_cadparcs_parque_unidade_conservacao (321 parques urbanos, lineares, de orla, naturais e estaduais), GEOSAMPA_v_praca_largo (3.830 praças e largos), uso_predominante_solo_2021_simples (55 mil quadras fiscais), distrito_municipal. Agregados por distrito no navegador.'}]
json.dump({'rows': rows, 'meta': meta}, open(out, 'w'), ensure_ascii=False)
for k in ['nota_comercio', 'nota_alagamento', 'nota_parques']:
    s = sorted(rows, key=lambda r: -r[k]); print(k, [(r['bairro'], r[k]) for r in s[:5]], [(r['bairro'], r[k]) for r in s[-3:]])
