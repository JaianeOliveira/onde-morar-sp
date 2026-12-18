// Motor mínimo que substitui o do painel do Claude: carrega os dados, calcula e redesenha a página.
(() => {
  const FONTES = {
    notas: 'dados/notas_dp.json', noite: 'dados/noite_dp.json', dp_bairro: 'dados/dp_bairro.json',
    bairros: 'dados/bairros_notas.json', mobilidade: 'dados/mobilidade_bairros.json', cultura: 'dados/cultura_bairros.json',
    emprego: 'dados/emprego_bairros.json', extras: 'dados/extras_bairros.json', grade: 'dados/grade.json',
    estacoes: 'dados/estacoes.json', areas: 'dados/areas_dp.json', bairros_geo: 'dados/bairros_geo.json',
  };
  const PADRAO = { i_seg: 3, i_mob: 2, i_cult: 2, i_emp: 2, i_com: 2, i_alag: 1, i_parq: 2, j_roubo: 3, j_noite: 2, j_morte: 3, j_furto: 2, j_estupro: 1 };
  const CHAVE = 'onde-morar-sp-prioridades';
  let params = { ...PADRAO };
  try { const salvo = JSON.parse(localStorage.getItem(CHAVE) || 'null'); if (salvo) params = { ...PADRAO, ...salvo }; } catch (e) { /* sem armazenamento */ }
  const salvar = () => { try { localStorage.setItem(CHAVE, JSON.stringify(params)); } catch (e) { /* ignora */ } };

  const fontes = {};          // id -> {status, data}
  const calcs = {};           // id -> {inputs, fn}
  const memo = {};            // id -> resultado do cálculo
  const desenhos = {};        // nome -> fn ou {mount, update, unmount}
  const montados = new Map(); // elemento -> resultado do mount
  const ouvintes = [];
  let pronto = false;

  const vazio = (id) => ({ status: 'loading', data: calcs[id] ? null : [], columns: [] });
  const data = (id) => {
    if (calcs[id]) {
      if (!(id in memo)) {
        const ins = calcs[id].inputs.map((i) => data(i));
        if (ins.some((d) => d.status === 'error')) return { status: 'error', data: null };
        if (ins.some((d) => d.status !== 'ok')) return vazio(id);
        try { memo[id] = calcs[id].fn(...ins.map((d) => d.data)); } catch (e) { console.error('cálculo', id, e); return { status: 'error', data: null, message: String(e) }; }
      }
      const v = memo[id];
      return { status: 'ok', data: v, columns: Array.isArray(v) && v[0] ? Object.keys(v[0]) : [] };
    }
    return fontes[id] || vazio(id);
  };

  const rodarDesenho = (nome) => {
    const d = desenhos[nome]; if (!d) return;
    document.querySelectorAll(`[data-draw="${nome}"]`).forEach((el) => {
      if (el.closest('[hidden]') && !el.matches('select')) { /* desenha mesmo escondido, para ficar pronto */ }
      try {
        if (typeof d === 'function') { d(el); return; }
        if (!montados.has(el)) { el.replaceChildren(); montados.set(el, d.mount ? d.mount(el) : undefined); }
        if (d.update) d.update(el, montados.get(el));
      } catch (e) { console.error('desenho', nome, e); }
    });
  };
  const tudo = () => {
    if (!pronto) return;
    for (const k of Object.keys(memo)) delete memo[k];
    ouvintes.forEach((fn) => { try { fn(); } catch (e) { console.error(e); } });
    Object.keys(desenhos).forEach(rodarDesenho);
  };

  window.dash = {
    data,
    calc: (id, def) => { calcs[id] = def; },
    loader: () => {},
    onData: (fn) => { ouvintes.push(fn); if (pronto) fn(); },
    draw: (nome, def) => { if (def === undefined) { if (pronto) rodarDesenho(nome); return; } desenhos[nome] = def; if (pronto) rodarDesenho(nome); },
    params: () => ({ ...params }),
    setParams: (obj) => { params = { ...params, ...obj }; salvar(); tudo(); },
    resetParams: () => { params = { ...PADRAO }; salvar(); tudo(); },
    setLink: () => {},
    refresh: () => {},
    colors: [],
  };
  window.claude = {
    use: async (nome) => nome === 'downloads' ? {
      save: async ({ filename, data: conteudo }) => {
        const url = URL.createObjectURL(new Blob([conteudo], { type: 'text/csv;charset=utf-8' }));
        const a = document.createElement('a'); a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
      },
    } : null,
  };

  const carregar = Object.entries(FONTES).map(async ([id, url]) => {
    try {
      const j = await (await fetch(url)).json();
      fontes[id] = Array.isArray(j.rows) ? { status: 'ok', data: j.rows, columns: j.rows[0] ? Object.keys(j.rows[0]) : [] } : { status: 'ok', data: j };
    } catch (e) { fontes[id] = { status: 'error', data: [], message: String(e) }; }
  });
  window.addEventListener('DOMContentLoaded', () => {
    Promise.all(carregar).then(() => {
      pronto = true;
      document.querySelectorAll('.dash-skeleton').forEach((el) => el.classList.remove('dash-skeleton'));
      tudo();
    });
  });
  let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => { if (pronto) Object.keys(desenhos).forEach(rodarDesenho); }, 150); });
})();
