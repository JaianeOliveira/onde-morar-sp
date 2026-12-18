# Onde morar em SP

Site estático que compara os 96 bairros (distritos) de São Paulo em segurança, transporte perto de casa, acesso à cultura, polos de emprego de tecnologia, comércio, alagamento e áreas verdes.

## Como publicar

É só subir esta pasta inteira em qualquer hospedagem de site estático:

- **GitHub Pages:** crie um repositório, envie os arquivos e ative Pages em Settings > Pages (branch `main`, pasta raiz).
- **Netlify ou Vercel:** arraste a pasta para a área de deploy.

O site não abre com dois cliques no `index.html` (file://), porque o navegador bloqueia a leitura dos arquivos de dados. Para testar no computador, rode `python3 -m http.server` dentro da pasta e abra http://localhost:8000.

## Arquivos

- `index.html`: a página.
- `runtime.js`: carrega os dados, recalcula as notas quando as prioridades mudam e redesenha a página. As prioridades de cada visitante ficam salvas no navegador dele.
- `dados/`: os dados já calculados, em JSON. Cada arquivo traz em `meta` o código e as fontes usados.
- `metodologia/`: os scripts Python que geraram os dados e os extratos do GeoSampa usados por eles.
- A biblioteca d3 é carregada do jsDelivr.

## Fontes e licenças

- SSP-SP, ocorrências por delegacia, via [dadoscrimesp-dados](https://github.com/JeanBR1993/dadoscrimesp-dados) (CC BY-SA 4.0). Por isso os dados derivados aqui também ficam sob CC BY-SA 4.0: cite as fontes e mantenha a mesma licença.
- SSP-SP, SPDadosCriminais nov/2025 a out/2026 (ocorrências com local e horário) e fluxo de pedestres da Pesquisa Origem e Destino 2023 do Metrô, via [mapa-roubos-sp-felt](https://github.com/evandroalampi/mapa-roubos-sp-felt).
- Prefeitura de São Paulo, [GeoSampa](https://geosampa.prefeitura.sp.gov.br/): distritos, estações, equipamentos culturais, parques, praças, alagamentos e uso do solo (IPTU 2021). Limites dos distritos via [codigourbano/distritos-sp](https://github.com/codigourbano/distritos-sp); corredores de ônibus via [nucleo-digital/sp-mapas](https://github.com/nucleo-digital/sp-mapas).
- IBGE, Censo Demográfico 2022.

As notas são relativas (0 = pior bairro, 10 = melhor naquele quesito) e servem para comparar, não como garantia.
