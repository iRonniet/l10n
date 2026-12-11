'use strict';

const MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni',
  'juli', 'augustus', 'september', 'oktober', 'november', 'december'];
const DAGEN_IN_MAAND = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

const state = {
  data: new Map(),
  huidig: null,
  filterFavorieten: false,
  favorieten: new Set(JSON.parse(localStorage.getItem('vv-favorieten') || '[]')),
};

function slaFavorietenOp() {
  localStorage.setItem('vv-favorieten', JSON.stringify([...state.favorieten].sort()));
}

function isSchrikkeljaar(j) {
  return (j % 4 === 0 && j % 100 !== 0) || j % 400 === 0;
}

function vandaagKey() {
  const fmt = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Europe/Amsterdam',
    year: 'numeric', month: '2-digit', day: '2-digit',
  });
  const [y, m, d] = fmt.format(new Date()).split('-');
  if (m === '02' && d === '29' && !isSchrikkeljaar(Number(y))) return '02-28';
  return `${m}-${d}`;
}

function verschuif(key, richting) {
  let [m, d] = key.split('-').map(Number);
  d += richting;
  if (d < 1) {
    m -= 1;
    if (m < 1) m = 12;
    d = DAGEN_IN_MAAND[m - 1];
  } else if (d > DAGEN_IN_MAAND[m - 1]) {
    m += 1;
    if (m > 12) m = 1;
    d = 1;
  }
  return `${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

function naarTitel(key) {
  const [m, d] = key.split('-').map(Number);
  return `${d} ${MAANDEN[m - 1]}`;
}

/* ---------- weergave ---------- */

const el = (id) => document.getElementById(id);

function toonDag(key) {
  state.huidig = key;
  const item = state.data.get(key);

  el('dag-label').textContent = item ? 'Voor vandaag' : 'Voor vandaag';
  el('dag-titel').textContent = naarTitel(key);
  el('melding').hidden = Boolean(item);

  const citaat = el('citaat');
  if (item && item.citaat) {
    el('citaat-tekst').textContent = item.citaat;
    const auteur = el('citaat-auteur');
    auteur.textContent = item.auteur ? `— ${item.auteur}` : '';
    auteur.hidden = !item.auteur;
    citaat.hidden = false;
  } else {
    citaat.hidden = true;
  }

  const tekst = el('dag-tekst');
  tekst.textContent = '';
  const paragrafen = item ? item.tekst.split('\n\n').filter(Boolean) : [];
  for (const p of paragrafen) {
    const node = document.createElement('p');
    node.textContent = p;
    tekst.appendChild(node);
  }

  const voornemen = el('voornemen');
  if (item && item.voornemen) {
    el('voornemen-tekst').textContent = item.voornemen;
    voornemen.hidden = false;
  } else {
    voornemen.hidden = true;
  }

  updateHart();
  window.scrollTo({ top: 0 });
}

function updateHart() {
  const knop = el('btn-favoriet');
  const actief = state.favorieten.has(state.huidig);
  knop.setAttribute('aria-pressed', String(actief));
  knop.setAttribute('aria-label',
    actief ? 'Verwijder deze dag uit favorieten' : 'Bewaar deze dag bij favorieten');
}

function bouwLijst() {
  const inhoud = el('lijst-inhoud');
  inhoud.textContent = '';
  const huidigeMaand = Number(state.huidig.slice(0, 2));

  const perMaand = new Map();
  for (const item of state.data.values()) {
    if (state.filterFavorieten && !state.favorieten.has(item.datum)) continue;
    const m = Number(item.datum.slice(0, 2));
    if (!perMaand.has(m)) perMaand.set(m, []);
    perMaand.get(m).push(item);
  }

  const maanden = [...perMaand.keys()].sort((a, b) => a - b);
  if (!maanden.length) {
    const p = document.createElement('p');
    p.className = 'lijst-leeg';
    p.textContent = 'Nog geen favorieten bewaard. Tik op het hartje bovenaan een dag.';
    inhoud.appendChild(p);
    return;
  }

  for (const m of maanden) {
    const kop = document.createElement('h3');
    kop.className = 'maand-kop';
    kop.textContent = MAANDEN[m - 1];
    inhoud.appendChild(kop);

    for (const item of perMaand.get(m)) {
      const knop = document.createElement('button');
      knop.className = 'dag-item' + (m === huidigeMaand ? ' huidig' : '');
      knop.type = 'button';

      const datum = document.createElement('span');
      datum.className = 'datum';
      const [_, d] = item.datum.split('-');
      datum.textContent = `${Number(d)} ${MAANDEN[m - 1].slice(0, 3)}`;

      const fragment = document.createElement('span');
      fragment.className = 'fragment';
      fragment.textContent = item.citaat || item.voornemen || item.tekst || '';

      knop.append(datum, fragment);

      if (state.favorieten.has(item.datum)) {
        const hart = document.createElement('span');
        hart.className = 'mini-hart';
        hart.textContent = '♥';
        knop.appendChild(hart);
      }

      knop.addEventListener('click', () => {
        toonDag(item.datum);
        wisselWeergave('dag');
      });
      inhoud.appendChild(knop);
    }
  }
}

function wisselWeergave(weergave) {
  const dag = el('view-dag');
  const lijst = el('view-lijst');
  if (weergave === 'lijst') {
    bouwLijst();
    dag.hidden = true;
    lijst.hidden = false;
  } else {
    lijst.hidden = true;
    dag.hidden = false;
  }
  window.scrollTo({ top: 0 });
}

/* ---------- events ---------- */

el('btn-gisteren').addEventListener('click', () => toonDag(verschuif(state.huidig, -1)));
el('btn-morgen').addEventListener('click', () => toonDag(verschuif(state.huidig, 1)));
el('btn-vandaag').addEventListener('click', () => toonDag(vandaagKey()));
el('btn-overzicht').addEventListener('click', () => {
  const inLijst = el('view-lijst').hidden === false;
  wisselWeergave(inLijst ? 'dag' : 'lijst');
});
el('btn-favoriet').addEventListener('click', () => {
  if (state.favorieten.has(state.huidig)) state.favorieten.delete(state.huidig);
  else state.favorieten.add(state.huidig);
  slaFavorietenOp();
  updateHart();
});
el('filter-alle').addEventListener('click', () => zetFilter(false));
el('filter-favorieten').addEventListener('click', () => zetFilter(true));

function zetFilter(favorieten) {
  state.filterFavorieten = favorieten;
  el('filter-alle').classList.toggle('actief', !favorieten);
  el('filter-alle').setAttribute('aria-selected', String(!favorieten));
  el('filter-favorieten').classList.toggle('actief', favorieten);
  el('filter-favorieten').setAttribute('aria-selected', String(favorieten));
  bouwLijst();
}

document.addEventListener('keydown', (e) => {
  if (el('view-lijst').hidden === false) return;
  if (e.key === 'ArrowLeft') toonDag(verschuif(state.huidig, -1));
  if (e.key === 'ArrowRight') toonDag(verschuif(state.huidig, 1));
});

let touchX = null;
document.addEventListener('touchstart', (e) => {
  touchX = e.touches[0].clientX;
}, { passive: true });
document.addEventListener('touchend', (e) => {
  if (touchX === null || el('view-lijst').hidden === false) { touchX = null; return; }
  const dx = e.changedTouches[0].clientX - touchX;
  if (Math.abs(dx) > 70) toonDag(verschuif(state.huidig, dx < 0 ? 1 : -1));
  touchX = null;
}, { passive: true });

/* ---------- start ---------- */

async function start() {
  const resp = await fetch('data/voor-vandaag.json');
  const entries = await resp.json();
  for (const item of entries) state.data.set(item.datum, item);
  toonDag(vandaagKey());
  if ('serviceWorker' in navigator &&
      (location.protocol === 'https:' || location.hostname === 'localhost')) {
    navigator.serviceWorker.register('sw.js');
  }
}

start();
