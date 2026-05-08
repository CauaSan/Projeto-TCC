/**
 * PIP-AGRO — app.js
 * Lógica principal: boot, tabs, clock, glitch e integração com API
 * TCC UNIMARÍLIA 2025
 */

// ══════════════════════════════════════════════════
// BOOT SEQUENCE
// ══════════════════════════════════════════════════
const BOOT_MSGS = [
  '> Inicializando VAULT-AGRO v2.4.1...',
  '> Conectando ao satélite Sentinel-2...',
  '> Carregando polígono UNIMARÍLIA...',
  '> Calculando NDVI — (B8-B4)/(B8+B4)...',
  '> Aplicando máscara SCL (nuvens)...',
  '> Executando KMeans (k=4, seed=42)...',
  '> Análise de outliers z-score (σ=2)...',
  '> Carregando heurísticas agrícolas...',
  '> Conectando Open-Meteo API...',
  '> Sistema pronto. Bem-vindo, Agente.',
];

function runBoot() {
  const logEl  = document.getElementById('boot-log');
  const fillEl = document.getElementById('boot-fill');
  let i = 0;

  function step() {
    if (i < BOOT_MSGS.length) {
      logEl.innerHTML += BOOT_MSGS[i] + '<br>';
      logEl.scrollTop = logEl.scrollHeight;
      fillEl.style.width = ((i + 1) / BOOT_MSGS.length * 100) + '%';
      i++;
      setTimeout(step, 200 + Math.random() * 180);
    } else {
      setTimeout(() => {
        const boot = document.getElementById('boot-screen');
        boot.classList.add('hidden');
        setTimeout(() => { boot.style.display = 'none'; onBootComplete(); }, 600);
      }, 350);
    }
  }
  setTimeout(step, 300);
}

// ══════════════════════════════════════════════════
// CLOCK
// ══════════════════════════════════════════════════
function startClock() {
  function update() {
    const now = new Date();
    document.getElementById('pip-clock').textContent =
      String(now.getHours()).padStart(2,'0') + ':' +
      String(now.getMinutes()).padStart(2,'0') + ':' +
      String(now.getSeconds()).padStart(2,'0');
  }
  update();
  setInterval(update, 1000);
}

// ══════════════════════════════════════════════════
// TABS
// ══════════════════════════════════════════════════
const TAB_LOADERS = {};   // funções chamadas uma vez por aba

function switchTab(name) {
  document.querySelectorAll('.pip-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

  document.querySelector(`[data-tab="${name}"]`).classList.add('active');
  document.getElementById(`tab-${name}`).classList.add('active');

  if (TAB_LOADERS[name] && !TAB_LOADERS[name].loaded) {
    TAB_LOADERS[name].fn();
    TAB_LOADERS[name].loaded = true;
  }
}

// ══════════════════════════════════════════════════
// GLITCH EFFECT
// ══════════════════════════════════════════════════
function startGlitch() {
  setInterval(() => {
    if (Math.random() > 0.94) {
      const el = document.getElementById('hdr-ndvi');
      if (!el) return;
      const orig = el.textContent;
      el.style.color = 'var(--pip-amber)';
      el.textContent = (Math.random() * 0.15 + 0.55).toFixed(2);
      setTimeout(() => { el.style.color = ''; el.textContent = orig; }, 110);
    }
  }, 2800);
}

// ══════════════════════════════════════════════════
// STATUS TAB
// ══════════════════════════════════════════════════
async function loadStatus() {
  const data = await PipAPI.fetchStatus();
  if (!data) return;

  // Header
  document.getElementById('hdr-ndvi').textContent   = data.ndvi_atual?.toFixed(2) ?? '--';
  document.getElementById('hdr-alertas').textContent = data.alertas_ativos ?? '0';

  // Cards
  setEl('status-ndvi',    data.ndvi_atual?.toFixed(2) ?? '--');
  setEl('status-estado',  data.estado_plantacao ?? '--');
  setEl('status-area',    data.area_monitorada_ha?.toFixed(1) ?? '48.3');
  setEl('status-img',     data.ultima_imagem ?? '--');

  // NDVI bar
  const pct = ((data.ndvi_atual ?? 0.5) + 1) / 2 * 100;
  document.getElementById('ndvi-bar').style.width = pct + '%';

  // Cor do estado
  const estadoEl = document.getElementById('status-estado');
  if (estadoEl) {
    if (data.estado_plantacao === 'CRÍTICO') estadoEl.classList.add('red');
    else if (data.estado_plantacao === 'ALERTA') estadoEl.classList.add('amber');
  }
}

async function loadZonas() {
  const data = await PipAPI.fetchNDVI();
  if (!data || !data.zonas) return;

  const grid = document.getElementById('zone-grid');
  grid.innerHTML = '';

  data.zonas.forEach(z => {
    const cls = z.ndvi_medio >= 0.55 ? 'good' : z.ndvi_medio >= 0.35 ? 'warn' : 'bad';
    const label = z.estado.replace('_',' ');
    const div = document.createElement('div');
    div.className = 'zone-item';
    div.innerHTML = `
      <div style="font-size:9px;color:var(--pip-green-dark);letter-spacing:1px">${z.zona_id}</div>
      <div class="zone-ndvi ${cls}">${z.ndvi_medio.toFixed(2)}</div>
      <div style="font-size:9px;color:var(--pip-green-dark)">${label}</div>`;
    grid.appendChild(div);
  });

  // Atualiza alerta
  const alertEl = document.getElementById('status-alert-text');
  if (alertEl && data.zonas) {
    const problemas = data.zonas.filter(z => z.problema_detectado && z.problema_detectado !== 'SAUDAVEL');
    if (problemas.length > 0) {
      alertEl.textContent = `IA detectou ${problemas.length} zona(s) com anomalia: ` +
        problemas.map(z => `${z.zona_id} (NDVI ${z.ndvi_medio.toFixed(2)})`).join(', ') + '.';
    }
  }
}

// ══════════════════════════════════════════════════
// MAPA TAB
// ══════════════════════════════════════════════════
let mapInstance = null;

async function loadMapa() {
  if (mapInstance) return;

  mapInstance = L.map('map', { zoomControl: true, attributionControl: false });

  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    maxZoom: 19
  }).addTo(mapInstance);

  // Polígono da fazenda
  const coords = [
    [-22.250608,-49.985839],[-22.250642,-49.985523],[-22.250781,-49.985292],
    [-22.250786,-49.984981],[-22.250672,-49.984710],[-22.250657,-49.984439],
    [-22.250697,-49.984257],[-22.250727,-49.983988],[-22.250598,-49.983693],
    [-22.249704,-49.983071],[-22.249773,-49.982991],[-22.250037,-49.983151],
    [-22.250444,-49.982910],[-22.250816,-49.982594],[-22.250980,-49.982331],
    [-22.251039,-49.982100],[-22.250918,-49.981805],[-22.250836,-49.981499],
    [-22.250856,-49.981387],[-22.250925,-49.981295],[-22.251022,-49.981226],
    [-22.251129,-49.981210],[-22.251466,-49.981290],[-22.251779,-49.981000],
    [-22.252013,-49.980636],[-22.250476,-49.978686],[-22.249623,-49.977689],
    [-22.249251,-49.977175],[-22.249011,-49.976971],[-22.248911,-49.976955],
    [-22.248820,-49.976972],[-22.248304,-49.977369],[-22.248001,-49.976736],
    [-22.247782,-49.976489],[-22.247455,-49.976339],[-22.246496,-49.976226],
    [-22.245250,-49.976416],[-22.244630,-49.976439],[-22.243989,-49.976537],
    [-22.243692,-49.976586],[-22.243395,-49.976677],[-22.243030,-49.977064],
    [-22.242150,-49.977892],[-22.250472,-49.986046]
  ];

  const poly = L.polygon(coords, {
    color: '#00FF41', weight: 2,
    fillColor: '#00FF41', fillOpacity: 0.07, dashArray: '5 5'
  }).addTo(mapInstance);

  mapInstance.fitBounds(poly.getBounds(), { padding: [20,20] });

  // Busca zonas e plota círculos coloridos
  const ndviData = await PipAPI.fetchNDVI();
  if (ndviData && ndviData.zonas) {
    plotZonaCircles(ndviData.zonas);
  } else {
    plotDefaultCircles();
  }

  // Filtro visual Pip-Boy
  document.getElementById('map').style.filter =
    'hue-rotate(85deg) saturate(0.55) brightness(0.85)';
}

function ndviColor(v) {
  if (v >= 0.70) return '#00FF41';
  if (v >= 0.55) return '#00CC33';
  if (v >= 0.40) return '#CCFF00';
  if (v >= 0.25) return '#FFB000';
  return '#FF3333';
}

const ZONE_CENTERS = {
  'N-1':[-22.2482,-49.9832],'N-2':[-22.2488,-49.9821],
  'N-3':[-22.2478,-49.9841],'N-4':[-22.2494,-49.9812],
  'S-1':[-22.2499,-49.9836],'S-2':[-22.2468,-49.9821],
  'O-1':[-22.2463,-49.9803],'O-2':[-22.2474,-49.9852],
};

function plotZonaCircles(zonas) {
  zonas.forEach(z => {
    const center = ZONE_CENTERS[z.zona_id];
    if (!center) return;
    const col = ndviColor(z.ndvi_medio);
    L.circle(center, { radius:130, color:col, fillColor:col, fillOpacity:0.38, weight:1 })
      .addTo(mapInstance)
      .bindPopup(
        `<b style="font-family:monospace;color:#00FF41">${z.zona_id}</b><br>` +
        `NDVI: <b>${z.ndvi_medio.toFixed(3)}</b><br>` +
        `Estado: ${z.estado}`
      );
  });
}

function plotDefaultCircles() {
  const defaults = [
    {id:'N-1',ndvi:0.71},{id:'N-2',ndvi:0.68},{id:'N-3',ndvi:0.34},
    {id:'N-4',ndvi:0.62},{id:'S-1',ndvi:0.12},{id:'S-2',ndvi:0.74},
    {id:'O-1',ndvi:0.59},{id:'O-2',ndvi:0.41},
  ];
  defaults.forEach(z => {
    const center = ZONE_CENTERS[z.id];
    const col = ndviColor(z.ndvi);
    L.circle(center, { radius:130, color:col, fillColor:col, fillOpacity:0.38, weight:1 })
      .addTo(mapInstance)
      .bindPopup(`<b style="font-family:monospace;color:#00FF41">${z.id}</b><br>NDVI: <b>${z.ndvi.toFixed(2)}</b>`);
  });
}

// ══════════════════════════════════════════════════
// HISTÓRICO TAB
// ══════════════════════════════════════════════════
let chartInstance = null;

async function loadHistorico() {
  const data = await PipAPI.fetchHistorico(8);
  const serie = data?.serie ?? fallbackSerie();

  const labels = serie.map(p => {
    const d = new Date(p.data);
    return d.toLocaleDateString('pt-BR', { day:'2-digit', month:'short' });
  });
  const ndvis  = serie.map(p => p.ndvi_medio);

  const ctx = document.getElementById('hist-chart').getContext('2d');
  if (chartInstance) chartInstance.destroy();

  chartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'NDVI Médio',
        data: ndvis,
        borderColor: '#00FF41',
        backgroundColor: 'rgba(0,255,65,0.09)',
        borderWidth: 2,
        pointBackgroundColor: '#00FF41',
        pointRadius: 5,
        fill: true,
        tension: 0.35,
      }]
    },
    options: {
      responsive: true,
      animation: { duration: 900 },
      plugins: {
        legend: { labels: { color:'#00CC33', font:{ family:'Share Tech Mono', size:11 } } }
      },
      scales: {
        x: { ticks:{ color:'#007A1F', font:{ family:'Share Tech Mono', size:10 } },
             grid:{ color:'rgba(0,122,31,0.18)' } },
        y: { min:0, max:1,
             ticks:{ color:'#007A1F', font:{ family:'Share Tech Mono', size:10 } },
             grid:{ color:'rgba(0,122,31,0.18)' } }
      }
    }
  });

  // Estatísticas
  if (data) {
    setEl('hist-tendencia', data.tendencia?.toUpperCase() ?? '--');
    setEl('hist-variacao',  (data.variacao_total >= 0 ? '+' : '') + data.variacao_total?.toFixed(3));
    setEl('hist-nimagens',  data.n_imagens ?? '--');
  }
}

function fallbackSerie() {
  return [
    {data:'2025-01-15',ndvi_medio:0.31},
    {data:'2025-02-10',ndvi_medio:0.78},
    {data:'2025-02-28',ndvi_medio:0.74},
    {data:'2025-03-18',ndvi_medio:0.68},
    {data:'2025-04-05',ndvi_medio:0.62},
  ];
}

// ══════════════════════════════════════════════════
// IA TAB
// ══════════════════════════════════════════════════
async function loadIA() {
  const data = await PipAPI.fetchDiagnostico();
  if (!data) return;

  setEl('ia-risco',   data.indice_risco_geral?.toFixed(0) + '%');
  setEl('ia-estado',  data.estado_geral);
  setEl('ia-outliers',data.outliers_zscore);
  setEl('ia-resumo',  data.resumo_executivo);

  const list = document.getElementById('ia-list');
  list.innerHTML = '';

  (data.diagnosticos ?? []).forEach(d => {
    const cls = d.nivel_risco === 'CRITICO' ? 'danger'
              : d.nivel_risco === 'ALTO'    ? 'warn'
              : d.nivel_risco === 'MODERADO'? 'warn' : '';
    const confCls = cls === 'danger' ? 'red' : cls === 'warn' ? 'amber' : '';
    const pct = Math.round(d.confianca * 100);

    const div = document.createElement('div');
    div.className = `ia-item ${cls}`;
    div.innerHTML = `
      <div class="ia-item-title">${riskIcon(d.nivel_risco)} ${formatTipo(d.tipo)}</div>
      <div class="ia-item-desc">${d.descricao}</div>
      <div class="conf-bar">
        <span class="conf-label">CONFIANÇA</span>
        <div class="conf-track"><div class="conf-fill ${confCls}" style="width:${pct}%"></div></div>
        <span class="conf-pct">${pct}%</span>
      </div>
      <div class="ia-item-rec">► ${d.recomendacao}</div>`;
    list.appendChild(div);
  });
}

function riskIcon(r) {
  return { CRITICO:'✖', ALTO:'⚠', MODERADO:'⚠', BAIXO:'✓' }[r] ?? '?';
}
function formatTipo(t) {
  return t.replace(/_/g,' ');
}

// ══════════════════════════════════════════════════
// CLIMA TAB
// ══════════════════════════════════════════════════
const WMO_ICONS = {
  0:'☀',1:'🌤',2:'⛅',3:'☁',45:'🌫',48:'🌫',
  51:'🌦',53:'🌦',55:'🌧',61:'🌦',63:'🌧',65:'🌧',
  80:'🌦',81:'🌧',82:'⛈',95:'⛈',96:'⛈',99:'⛈',
};

async function loadClima() {
  const data = await PipAPI.fetchClima();
  const previsao = data?.previsao ?? fallbackClima();

  const grid = document.getElementById('clima-grid');
  grid.innerHTML = '';

  previsao.forEach((p, i) => {
    const d    = new Date(p.data);
    const nome = i === 0 ? 'HOJE' : i === 1 ? 'AMANHÃ'
               : d.toLocaleDateString('pt-BR',{weekday:'short'}).toUpperCase().replace('.','');
    const icon = WMO_ICONS[p.codigo_weather] ?? '🌡';

    const div = document.createElement('div');
    div.className = 'clima-day';
    div.innerHTML = `
      <div class="clima-day-name">${nome}</div>
      <div class="clima-icon">${icon}</div>
      <div class="clima-temp">${Math.round(p.temperatura_max)}°C</div>
      <div class="clima-desc">${p.descricao}</div>
      <div class="clima-hum">Umid: ${Math.round(p.umidade_relativa_pct)}% · ${p.precipitacao_mm.toFixed(0)}mm</div>`;
    grid.appendChild(div);
  });

  if (data) {
    setEl('clima-precip7d', (data.precipitacao_acumulada_7d?.toFixed(1) ?? '--') + ' mm');
    setEl('clima-tmed7d',   (data.temp_media_7d?.toFixed(1) ?? '--') + ' °C');
    setEl('clima-janela',   data.janela_irrigacao ?? 'Não identificada');
    setEl('clima-alerta',   data.alerta_climatico ?? 'Nenhum alerta ativo');
  }
}

function fallbackClima() {
  const hoje = new Date();
  return [
    {data:hoje.toISOString().slice(0,10), temperatura_max:29, temperatura_min:18, precipitacao_mm:0, umidade_relativa_pct:60, codigo_weather:0, descricao:'Céu limpo'},
    {data:'', temperatura_max:27, temperatura_min:17, precipitacao_mm:0, umidade_relativa_pct:65, codigo_weather:2, descricao:'Parcialmente nublado'},
    {data:'', temperatura_max:24, temperatura_min:16, precipitacao_mm:14, umidade_relativa_pct:78, codigo_weather:63, descricao:'Chuva moderada'},
    {data:'', temperatura_max:26, temperatura_min:17, precipitacao_mm:0, umidade_relativa_pct:62, codigo_weather:1, descricao:'Principalmente limpo'},
  ];
}

// ══════════════════════════════════════════════════
// HELPERS
// ══════════════════════════════════════════════════
function setEl(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val ?? '--';
}

// ══════════════════════════════════════════════════
// INIT
// ══════════════════════════════════════════════════
function onBootComplete() {
  startClock();
  startGlitch();

  // Registra loaders de cada aba
  TAB_LOADERS['status']    = { fn: async () => { await loadStatus(); await loadZonas(); }, loaded: false };
  TAB_LOADERS['mapa']      = { fn: loadMapa,      loaded: false };
  TAB_LOADERS['historico'] = { fn: loadHistorico,  loaded: false };
  TAB_LOADERS['ia']        = { fn: loadIA,         loaded: false };
  TAB_LOADERS['clima']     = { fn: loadClima,      loaded: false };

  // Carrega aba inicial
  TAB_LOADERS['status'].fn();
  TAB_LOADERS['status'].loaded = true;
}

// Inicia boot ao carregar a página
window.addEventListener('DOMContentLoaded', runBoot);
