/* ============================================================
   CHASKI GO — Monumentos en 3D
   ============================================================
   Modela la arquitectura de Puno para que se reconozca en el mapa:
   templos coloniales con torres y campanario, la Catedral, el Arco
   Deustua, chullpas de Sillustani y Cutimbo, casonas con patio y
   balcon, el condor del Kuntur Wasi, el puma de Puma Uta y el buque
   Yavari.

   Cada modelo son piezas (poligonos en metros) que el mapa levanta con
   una capa fill-extrusion: base y altura propias por pieza. Una pieza
   con base > 0 queda "flotando", y asi se forman arcos y campanarios
   abiertos. Todo se calcula una sola vez al cargar los lugares.
   ============================================================ */
window.ChaskiMonumentos = (() => {
  'use strict';

  const M_GRADO = 111320;                        // metros por grado de latitud
  const COLOR = {
    cal: '#f1e9da', piedra: '#c7b28b', piedraOscura: '#a8946f', rosa: '#e3a49c',
    teja: '#a5462d', madera: '#6b4423', oro: '#d6a531', bronce: '#3a3633',
    casco: '#1f2a33', blanco: '#ffffff',
  };

  // ── Geometria en metros locales: u = derecha, v = hacia la fachada ──
  const caja = (x, y, w, l) => [[x - w / 2, y - l / 2], [x + w / 2, y - l / 2], [x + w / 2, y + l / 2], [x - w / 2, y + l / 2]];
  function anillo(x, y, r, n = 12) {
    const pts = [];
    for (let i = 0; i < n; i++) { const a = (i / n) * 2 * Math.PI; pts.push([x + r * Math.cos(a), y + r * Math.sin(a)]); }
    return pts;
  }
  // pieza: anillos (el primero es el contorno, los demas son huecos), base, techo y color
  const pieza = (anillos, b, h, c) => ({ anillos: Array.isArray(anillos[0][0]) ? anillos : [anillos], b, h, c });

  function cruz(p, x, y, z, c = COLOR.oro) {
    p.push(pieza(caja(x, y, 0.35, 0.35), z, z + 2.6, c));
    p.push(pieza(caja(x, y, 1.6, 0.35), z + 1.6, z + 2, c));
  }
  function cupula(p, x, y, r, z, c) {
    p.push(pieza(anillo(x, y, r), z, z + r * 0.8, c));                   // tambor
    let zz = z + r * 0.8;
    for (const k of [1, 0.9, 0.75, 0.55, 0.3]) {                         // media naranja escalonada
      p.push(pieza(anillo(x, y, r * k), zz, zz + r * 0.2, c));
      zz += r * 0.2;
    }
    p.push(pieza(anillo(x, y, r * 0.2, 8), zz, zz + r * 0.5, c));         // linterna
    cruz(p, x, y, zz + r * 0.5);
  }
  // torre con cornisa, campanario abierto (4 pilares + campana) y cupulin
  function torre(p, x, y, t, h, c) {
    p.push(pieza(caja(x, y, t, t), 0, h, c));
    p.push(pieza(caja(x, y, t + 0.8, t + 0.8), h, h + 0.7, c));
    const e = t / 2 - 0.7, z0 = h + 0.7, z1 = z0 + t * 0.8;
    for (const [dx, dy] of [[-e, -e], [e, -e], [-e, e], [e, e]]) p.push(pieza(caja(x + dx, y + dy, 1.4, 1.4), z0, z1, c));
    p.push(pieza(caja(x, y, t * 0.3, t * 0.3), z0 + t * 0.15, z0 + t * 0.5, COLOR.oro));
    p.push(pieza(caja(x, y, t + 0.6, t + 0.6), z1, z1 + 0.6, c));
    let z = z1 + 0.6;
    for (const k of [0.45, 0.36, 0.24, 0.12]) { p.push(pieza(anillo(x, y, t * k, 10), z, z + t * 0.22, c)); z += t * 0.22; }
    cruz(p, x, y, z);
  }

  // ── Modelos ──
  function templo({ torres = 1, largo = 32, ancho = 12, alto = 11, muro = COLOR.cal, piedra = COLOR.piedra, domo = true }) {
    const p = [], fz = largo / 2;
    p.push(pieza(caja(0, 0, ancho, largo), 0, alto, muro));                               // nave
    p.push(pieza(caja(0, -1, ancho * 0.8, largo - 2), alto, alto + 1.3, COLOR.teja));      // techo a dos aguas
    p.push(pieza(caja(0, -1, ancho * 0.45, largo - 2), alto + 1.3, alto + 2.5, COLOR.teja));
    p.push(pieza(caja(0, -fz - 2, ancho * 0.7, 4), 0, alto - 1, muro));                    // abside
    p.push(pieza(caja(0, fz - 1.5, ancho * 0.62, 3), 0, alto + 4, piedra));                // portada de piedra
    p.push(pieza(caja(0, fz - 1.5, ancho * 0.3, 3), alto + 4, alto + 6, piedra));          // remate (espadana)
    cruz(p, 0, fz - 1.5, alto + 6);
    p.push(pieza(caja(0, fz + 0.15, 2.6, 0.5), 0, 4.6, COLOR.madera));                     // puerta
    p.push(pieza(caja(0, fz + 0.15, 1.2, 0.5), 5.8, 7.2, COLOR.madera));                   // ventana del coro
    const t = Math.max(4.5, ancho * 0.42);
    for (const lado of torres === 2 ? [-1, 1] : [1]) torre(p, lado * (ancho / 2 + t / 2 - 1), fz - t / 2, t, alto * 1.45, piedra);
    if (domo) cupula(p, 0, -largo * 0.28, ancho * 0.34, alto, piedra);
    return p;
  }

  function chullpa(p, x, y, r, h, c = COLOR.piedraOscura) {
    // las chullpas del altiplano son mas anchas arriba que abajo
    for (let i = 0; i < 4; i++) p.push(pieza(anillo(x, y, r * (1 + i * 0.08), 14), (h / 4) * i, (h / 4) * (i + 1), c));
    p.push(pieza(anillo(x, y, r * 1.36, 14), h, h + 0.5, COLOR.piedra));                  // cornisa
    p.push(pieza(anillo(x, y, r * 1.1, 14), h + 0.5, h + 1.1, c));                         // boveda
    p.push(pieza(anillo(x, y, r * 0.65, 14), h + 1.1, h + 1.6, c));
    p.push(pieza(caja(x, y + r + 0.05, 0.9, 0.3), 0, 0.9, '#2a241c'));                     // vano de entrada (al este)
  }
  function chullpas(n, semilla) {
    const p = [];
    for (let i = 0; i < n; i++) {
      const a = i * 2.4 + semilla, d = i === 0 ? 0 : 9 + (i % 3) * 7;                     // espiral: no se tocan
      chullpa(p, d * Math.cos(a), d * Math.sin(a), 2.6 + ((semilla + i * 7) % 5) * 0.4, 7 + ((semilla + i * 3) % 4) * 1.8);
    }
    return p;
  }

  function arco() {
    // Arco Deustua: dos pilastras de piedra, arco escalonado, entablamento y atico
    const p = [], c = COLOR.piedra;
    for (const x of [-5, 5]) {
      p.push(pieza(caja(x, 0, 4.2, 4.2), 0, 1.2, COLOR.piedraOscura));
      p.push(pieza(caja(x, 0, 3.2, 3.2), 1.2, 10, c));
    }
    p.push(pieza(caja(0, 0, 4.4, 3.2), 7.8, 10, c));
    p.push(pieza(caja(0, 0, 6.8, 3.2), 8.9, 10, c));
    p.push(pieza(caja(0, 0, 14, 3.8), 10, 11.8, COLOR.piedraOscura));
    p.push(pieza(caja(0, 0, 9.5, 3), 11.8, 14.2, c));
    p.push(pieza(caja(0, 0, 4, 2.6), 14.2, 15.6, c));
    return p;
  }

  function casona({ ancho = 16, fondo = 16, alto = 8, balcon = false, muro = COLOR.cal }) {
    const p = [], fz = fondo / 2;
    const hueco = caja(0, -1, ancho * 0.45, fondo * 0.45).reverse();                       // patio central
    p.push(pieza([caja(0, 0, ancho, fondo), hueco], 0, alto, muro));
    p.push(pieza([caja(0, 0, ancho + 0.8, fondo + 0.8), caja(0, -1, ancho * 0.45 - 0.8, fondo * 0.45 - 0.8).reverse()], alto, alto + 0.9, COLOR.teja));
    p.push(pieza(caja(0, fz + 0.2, 4, 0.6), 0, 5.2, COLOR.piedra));                         // portada de piedra
    p.push(pieza(caja(0, fz + 0.4, 2.4, 0.5), 0, 3.8, COLOR.madera));                       // zaguan
    if (balcon) {                                                                          // balcon de cajon tallado
      p.push(pieza(caja(ancho * 0.18, fz + 0.9, ancho * 0.55, 1.6), 3.6, 6.8, COLOR.madera));
      p.push(pieza(caja(ancho * 0.18, fz + 0.9, ancho * 0.6, 1.9), 6.8, 7.3, COLOR.madera));
    } else {
      for (const x of [-ancho * 0.3, ancho * 0.3]) p.push(pieza(caja(x, fz + 0.1, 1.6, 0.4), 4.4, 6.6, COLOR.madera));
    }
    return p;
  }

  function plataforma(p, r) {
    p.push(pieza(anillo(0, 0, r, 16), 0, 1, COLOR.piedraOscura));
    p.push(pieza(anillo(0, 0, r * 0.75, 16), 1, 1.8, COLOR.piedra));
  }
  function condor() {
    // Kuntur Wasi: el condor con las alas abiertas sobre su pedestal
    const p = [], c = COLOR.bronce;
    plataforma(p, 9);
    p.push(pieza(caja(0, 0, 4, 4), 1.8, 6, COLOR.piedra));
    p.push(pieza(anillo(0, 0, 1.6, 10), 6, 9, c));                                         // cuerpo
    p.push(pieza(anillo(0, 0.4, 1.4, 10), 9, 9.7, COLOR.blanco));                           // collar blanco
    p.push(pieza(caja(0, 1.4, 0.9, 1.8), 9.5, 10.6, c));                                    // cabeza
    p.push(pieza(caja(0, 2.4, 0.5, 0.6), 10, 10.4, COLOR.oro));                             // pico
    for (const s of [-1, 1]) {
      p.push(pieza([[s * 1.4, -1.2], [s * 7, -0.6], [s * 7, 1.8], [s * 1.4, 1.6]], 7.6, 8.2, c));
      p.push(pieza([[s * 7, -0.6], [s * 11.5, 0.6], [s * 11, 1.8], [s * 7, 1.8]], 8, 8.6, c));   // punta alzada
    }
    p.push(pieza([[-1.2, -1.2], [1.2, -1.2], [1.8, -4], [-1.8, -4]], 7, 7.5, c));             // cola
    return p;
  }
  function puma() {
    // Puma Uta: el puma echado mirando al lago
    const p = [], c = '#a57a3b';
    plataforma(p, 8);
    p.push(pieza(caja(0, 0, 4.4, 10), 1.8, 4.5, COLOR.piedra));
    p.push(pieza(caja(0, -0.5, 2.6, 7.5), 4.5, 7, c));                                      // lomo
    p.push(pieza(caja(0, 3.8, 3, 2.8), 5.5, 8.8, c));                                       // cabeza
    for (const x of [-0.9, 0.9]) p.push(pieza(caja(x, 4, 0.7, 0.6), 8.8, 9.6, c));           // orejas
    p.push(pieza(caja(0, -5.6, 0.7, 3), 5.2, 5.9, c));                                       // cola
    return p;
  }
  function barco() {
    // Buque Yavari (1862): casco negro, superestructura blanca, chimenea y dos mastiles
    const p = [];
    const casco = [[0, 26], [3.2, 19], [3.6, 8], [3.6, -18], [2.8, -23], [0, -24.5], [-2.8, -23], [-3.6, -18], [-3.6, 8], [-3.2, 19]];
    p.push(pieza(casco, 0, 3.2, COLOR.casco));
    p.push(pieza(casco.map(([x, y]) => [x * 0.94, y * 0.97]), 3.2, 3.5, '#8b2a1f'));        // borda roja
    p.push(pieza(caja(0, -2, 4.6, 20), 3.5, 6, COLOR.blanco));
    p.push(pieza(caja(0, 6, 4, 4.5), 6, 8.2, COLOR.blanco));                                // puente
    p.push(pieza(anillo(0, -3, 0.9, 10), 6, 12, COLOR.casco));                              // chimenea
    p.push(pieza(anillo(0, -3, 0.95, 10), 10.6, 11.4, COLOR.oro));
    for (const y of [15, -14]) p.push(pieza(caja(0, y, 0.4, 0.4), 3.5, 18, COLOR.madera));  // mastiles
    return p;
  }

  // ── Que modelo lleva cada lugar ──
  const normal = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const hash = (s) => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return h; };

  // modelos a medida de los monumentos mas conocidos (rumbo = hacia donde mira la fachada)
  const A_MEDIDA = {
    catedral_de_puno: { rumbo: 78, piezas: () => templo({ torres: 2, largo: 50, ancho: 21, alto: 15, muro: COLOR.piedra, piedra: COLOR.piedraOscura }) },
    arco_deustua: { rumbo: 0, escala: 1.2, piezas: arco },
    mirador_kuntur_wasi: { rumbo: 20, escala: 1.7, piezas: condor },
    mirador_puma_uta: { rumbo: 70, escala: 1.5, piezas: puma },
    buque_museo_yavari: { rumbo: 35, piezas: barco },
    chullpas_de_sillustani: { rumbo: 0, piezas: () => chullpas(7, 3) },
    templo_santiago_apostol_y_catacumbas: { rumbo: 90, piezas: () => templo({ largo: 46, ancho: 18, alto: 14, muro: COLOR.rosa, piedra: COLOR.rosa }) },   // Lampa, la ciudad rosada
    balcon_del_conde_de_lemos: { rumbo: 180, piezas: () => casona({ ancho: 14, fondo: 12, balcon: true }) },
  };

  function modeloDe(l) {
    if (l.tipo === 'gastronomia' || l.tipo === 'mio') return null;
    if (A_MEDIDA[l.id]) return A_MEDIDA[l.id];
    const n = normal(l.nombre), h = hash(l.id), zona = normal(l.zona);
    if (/inca uyo|taller|arco punco/.test(n)) return null;
    const muro = /lampa/.test(zona) ? COLOR.rosa : /juli/.test(zona) ? COLOR.piedra : COLOR.cal;
    if (/catedral|templo|iglesia/.test(n)) return { rumbo: (h % 4) * 90, piezas: () => templo({ torres: /templos|iglesias/.test(n) ? 2 : 1, muro }) };
    if (/capilla/.test(n)) return { rumbo: (h % 4) * 90, piezas: () => templo({ largo: 20, ancho: 8, alto: 8, muro, domo: false }) };
    if (/chullpa/.test(n)) return { rumbo: 0, piezas: () => chullpas(/chullpas/.test(n) ? 4 : 1, h % 7) };
    if (/museo|casa |casona|balcon/.test(n)) return { rumbo: (h % 4) * 90, piezas: () => casona({ balcon: /balcon|corregidor/.test(n), muro }) };
    return null;
  }

  // metros locales (girados segun el rumbo y escalados) -> [lon, lat]
  function aMapa(l, rumbo, k) {
    const r = (rumbo * Math.PI) / 180, cos = Math.cos(r) * k, sin = Math.sin(r) * k;
    const mLon = M_GRADO * Math.cos((l.lat * Math.PI) / 180);
    return ([u, v]) => [l.lon + (u * cos + v * sin) / mLon, l.lat + (-u * sin + v * cos) / M_GRADO];
  }

  function metros(a, b) {
    const dy = (a.lat - b.lat) * M_GRADO, dx = (a.lon - b.lon) * M_GRADO * Math.cos((a.lat * Math.PI) / 180);
    return Math.hypot(dx, dy);
  }

  function geojson(lugares) {
    const features = [], puestos = [];
    const orden = (l) => (A_MEDIDA[l.id] ? 0 : l.tipo === 'principal' ? 1 : 2);   // los conocidos se ponen primero
    for (const l of [...lugares].sort((a, b) => orden(a) - orden(b))) {
      const m = modeloDe(l);
      if (!m) continue;
      const piezas = m.piezas();
      const k = m.escala || 1;
      let radio = 0;
      for (const pz of piezas) for (const [u, v] of pz.anillos[0]) radio = Math.max(radio, Math.hypot(u, v) * k);
      // si choca con un modelo ya puesto (dos fichas del mismo edificio o vecinos pegados), queda el primero
      if (puestos.some((q) => metros(q.l, l) < q.radio + radio * 0.8)) continue;
      puestos.push({ l, radio });
      const llevar = aMapa(l, m.rumbo, k);
      for (const pz of piezas) {
        features.push({
          type: 'Feature',
          properties: { id: l.id, c: pz.c, b: pz.b * k, h: pz.h * k },
          geometry: { type: 'Polygon', coordinates: pz.anillos.map((a) => { const g = a.map(llevar); g.push(g[0]); return g; }) },
        });
      }
    }
    return { type: 'FeatureCollection', features };
  }

  return { geojson };
})();
