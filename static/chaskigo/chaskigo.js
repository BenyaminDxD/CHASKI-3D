/* ============================================================
   CHASKI GO — Exploracion de Puno en un mapa interactivo
   Universidad Nacional del Altiplano — Programacion Orientada a Objetos
   ============================================================
   Todo lo que se dibuja sale de /api/mapa (app.py), que a su vez lee
   la BD SQLite y las clases POO. Las recomendaciones "Para ti" vienen
   del MISMO sistema experto (Forward Chaining + score hibrido).

   Piezas:
     - Mapa vectorial MapLibre GL (OpenFreeMap) recoloreado con la
       paleta CHASKI GO, TERRENO 3D de los Andes (montanas con altura
       real), edificios en 3D, monumentos modelados (monumentos.js)
       y modo dia/noche.
     - Ruta en el mapa: Dijkstra en el servidor (/api/ruta) + trazado
       por las calles reales con OSRM.
     - Marcadores flotantes por categoria + agrupacion por zoom.
     - Tarjeta flotante -> ficha completa en panel inferior.
     - Ubicacion GPS en tiempo real, radar de cercanos y busqueda.
   ============================================================ */
(() => {
  'use strict';

  const CFG = window.CHASKI_GO;
  const $ = (sel, raiz = document) => raiz.querySelector(sel);

  // ── Presentacion de las categorias del mapa (claves de modelos.CATEGORIAS_MAPA) ──
  const CATS = {
    arqueologia: { nombre: 'Sitios arqueológicos', corto: 'Arqueología', color: '#b45309', icono: 'chullpa' },
    historia: { nombre: 'Lugares históricos', corto: 'Historia', color: '#7c3aed', icono: 'templo' },
    museo: { nombre: 'Museos', corto: 'Museos', color: '#4338ca', icono: 'museo' },
    plaza: { nombre: 'Plazas y parques', corto: 'Plazas', color: '#16a34a', icono: 'plaza' },
    mirador: { nombre: 'Miradores', corto: 'Miradores', color: '#ea580c', icono: 'condor' },
    naturaleza: { nombre: 'Naturaleza', corto: 'Naturaleza', color: '#0d9488', icono: 'nevado' },
    lago: { nombre: 'Lago e islas', corto: 'Lago', color: '#0284c7', icono: 'totora' },
    restaurante: { nombre: 'Restaurantes y cafés', corto: 'Comer', color: '#dc2626', icono: 'plato' },
    cantina: { nombre: 'Cantinas y bares', corto: 'Cantinas', color: '#9d174d', icono: 'copa' },
    cultura: { nombre: 'Cultura viva y otros', corto: 'Cultura', color: '#db2777', icono: 'mascara' },
    mio: { nombre: 'Mis lugares', corto: 'Mis lugares', color: '#f59e0b', icono: 'estrella' },
  };

  // Iconos propios (24x24): chullpa, templo colonial, museo, pileta,
  // condor, nevado, balsa de totora, cubiertos, copa y mascara de diablada.
  const ICONOS = {
    estrella: '<path d="m12 2.6 2.8 5.8 6.3.9-4.6 4.4 1.1 6.3L12 17l-5.6 3 1.1-6.3-4.6-4.4 6.3-.9z"/>',
    chullpa: '<path d="M6.5 8.7C6.5 6.4 9 4.6 12 4.6s5.5 1.8 5.5 4.1V10h-11z"/><path d="M7.2 11h9.6l-1.3 10.2h-7z"/><path d="M11 21.2v-3.4a1 1 0 0 1 2 0v3.4z" fill="#000" fill-opacity=".3"/><path d="M7.5 13.6h9" stroke="#000" stroke-opacity=".2"/>',
    templo: '<path d="M11.3 1.6h1.4v1.5H14v1.4h-1.3v2h-1.4v-2H10V3.1h1.3z"/><path d="M3.5 21.2V11.4l2.2-2.6 2.2 2.6v9.8z"/><path d="M16.1 21.2v-9.8l2.2-2.6 2.2 2.6v9.8z"/><path d="M8.6 21.2v-8.4L12 8.4l3.4 4.4v8.4z"/><path d="M10.8 21.2v-3.5a1.2 1.2 0 0 1 2.4 0v3.5z" fill="#000" fill-opacity=".3"/><path d="M5 13.2h1.4v2H5zM17.6 13.2H19v2h-1.4z" fill="#000" fill-opacity=".25"/>',
    museo: '<path d="M12 2.8 21 8v1.6H3V8z"/><path d="M4.6 10.8h3v7h-3zM10.5 10.8h3v7h-3zM16.4 10.8h3v7h-3z"/><path d="M3 18.6h18v2.6H3z"/>',
    plaza: '<path d="M12 2.4c-1.4 1.7-1.6 3.4-.6 5.3h1.2c1-1.9.8-3.6-.6-5.3z"/><path d="M7.4 8.6h9.2c0 1.6-2 2.8-4.6 2.8s-4.6-1.2-4.6-2.8z"/><path d="M11 11h2v4h-2z"/><path d="M3 14.6h18v1.1c0 2.6-4 4.4-9 4.4s-9-1.8-9-4.4z"/><path d="M7 20.4h10V22H7z"/>',
    condor: '<path d="M1.4 9.4c3.6-.5 6.7.5 9.1 3l1.5-1 1.5 1c2.4-2.5 5.5-3.5 9.1-3-1.2 1.9-3 3.1-5.3 3.7l1.7 1.4c-1.7.5-3.4.3-4.9-.5l-1.1 2.8L12 19.4l-1-2.6-1.1-2.8c-1.5.8-3.2 1-4.9.5l1.7-1.4C4.4 12.5 2.6 11.3 1.4 9.4z"/><circle cx="12" cy="9" r="1.8"/>',
    nevado: '<path d="M1.4 20.6 8.6 7.8l3.7 6.4 2.4-3.6 7.9 10z"/><path d="m8.6 7.8 3.7 6.4-1.7 2.7z" fill="#000" fill-opacity=".18"/><circle cx="17.6" cy="5.4" r="2.5"/>',
    totora: '<path d="M2.2 9.4c.9 3.7 4.4 6.8 9.8 6.8s8.9-3.1 9.8-6.8c-1.2.7-2.3 1-3.3 1.1-1.4 1.6-3.7 2.5-6.5 2.5s-5.1-.9-6.5-2.5c-1-.1-2.1-.4-3.3-1.1z"/><path d="M12.2 3.4v9" stroke="currentColor" stroke-width="1.4"/><path d="M12.9 4.2c2.5.9 4 2.8 4.4 5.7h-4.4z"/><path d="M2 20c1.7 0 1.7-1.1 3.3-1.1S7 20 8.7 20s1.7-1.1 3.3-1.1 1.7 1.1 3.3 1.1 1.7-1.1 3.4-1.1S20.3 20 22 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    plato: '<path d="M6.4 2.4h1.3v5.4h1V2.4H10v5.4h1V2.4h1.3v6.4c0 1.4-.9 2.4-2.1 2.7v10.1H8.5V11.5c-1.2-.3-2.1-1.3-2.1-2.7z"/><path d="M16.6 2.4c-2 1.4-2.9 3.8-2.9 6.8v4.3h2.1v8.1h1.9V2.4z"/>',
    copa: '<path d="M4 3.6h16l-7 8.4v7h3.6v1.8H7.4V19H11v-7z"/><circle cx="15.2" cy="6.1" r="1.4" fill="#000" fill-opacity=".25"/>',
    mascara: '<path d="M12 6.2c-3.9 0-6.4 2.7-6.4 6.3 0 4.1 2.8 8.1 6.4 8.1s6.4-4 6.4-8.1c0-3.6-2.5-6.3-6.4-6.3z"/><path d="M6.3 9.4C4.2 8.4 3.1 6.1 3.3 3.3 4.8 5 6.5 5.8 8.2 6.3zm11.4 0c2.1-1 3.2-3.3 3-6.1-1.5 1.7-3.2 2.5-4.9 3z"/><path d="m8.5 11.4 2.7 1-.5 1.6-2.5-.6zm7 0-2.7 1 .5 1.6 2.5-.6z" fill="#000" fill-opacity=".35"/><path d="M9.3 16.3c1.8 1.2 3.6 1.2 5.4 0" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="1.4" stroke-linecap="round"/>',
  };

  // Etiquetas de ficha() (vienen sin tildes desde modelos.py)
  const ETIQUETAS = {
    Provincia: 'Provincia', Distancia: 'Distancia', Entrada: 'Entrada', Duracion: 'Duración',
    Dificultad: 'Dificultad', Transporte: 'Cómo llegar', Consejo: 'Consejo', Zona: 'Zona',
    Precio: 'Precio', Nota: 'Nota', Tip: 'Dato útil', Direccion: 'Dirección', Calificacion: 'Calificación',
    Fecha: 'Fecha', Distrito: 'Distrito', Tipo: 'Tipo', Agregado: 'Agregado el', Puntuacion: 'Mi puntuación', 'Tipo de lugar': 'Tipo de lugar', 'Entrada estimada': 'Entrada estimada',
  };
  const ANCHAS = new Set(['Consejo', 'Nota', 'Tip', 'Transporte', 'Fecha']);
  const INTERESES = {
    arqueologia: 'Arqueología', naturaleza: 'Naturaleza', cultura: 'Cultura andina', misticismo: 'Misticismo',
    aventura: 'Aventura', fotografia: 'Fotografía', historia: 'Historia', colonial: 'Colonial', vivencial: 'Vivencial',
  };

  const REGION = { latMin: -17.6, latMax: -12.9, lonMin: -71.6, lonMax: -68.4 };
  const CENTRO_PUNO = [-70.0283, -15.8405];
  const ESTILO = 'https://tiles.openfreemap.org/styles/liberty';
  const ESTILO_RESPALDO = {
    version: 8,
    sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, maxzoom: 19, attribution: '© OpenStreetMap' } },
    layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
  };
  const PALETAS = {
    dia: {
      fondo: '#cfe8a9', tierra: '#c6e49e', parque: '#a3d681', bosque: '#8dcb73', pasto: '#b7de90', hielo: '#f4fbff',
      humedal: '#a9dcc2', arena: '#efe0ae', residencial: '#d8ecbb', agua: '#4ec4dd', aguaLinea: '#3fb6d2',
      via: '#ffffff', viaMayor: '#fff1bd', borde: '#a5cd88', edificio: '#e7dec6', edificio3d: '#f0e7d0',
      texto: '#24433a', halo: 'rgba(255,255,255,0.9)', textoAgua: '#0b5d7e', limite: '#8f80c2',
      sombra: '#3e6a35', luz: '#ffffff', acento: '#2f5a2a',
    },
    noche: {
      fondo: '#1b2f4d', tierra: '#1e3352', parque: '#1f4553', bosque: '#1c4650', pasto: '#213d57', hielo: '#2c4468',
      humedal: '#1f405a', arena: '#2a3a55', residencial: '#22395a', agua: '#0b2241', aguaLinea: '#0f2b50',
      via: '#4865a2', viaMayor: '#6a86c8', borde: '#142741', edificio: '#2a4268', edificio3d: '#31517d',
      texto: '#d6e4ff', halo: 'rgba(8,18,36,0.9)', textoAgua: '#6fb8e6', limite: '#7c6fc0',
      sombra: '#02060f', luz: '#3d5f95', acento: '#0a1426',
    },
  };
  // Lineas "hormiga" animadas para las rutas
  const DASH = [[0, 4, 3], [0.5, 4, 2.5], [1, 4, 2], [1.5, 4, 1.5], [2, 4, 1], [2.5, 4, 0.5], [3, 4, 0],
    [0, 0.5, 3, 3.5], [0, 1, 3, 3], [0, 1.5, 3, 2.5], [0, 2, 3, 2], [0, 2.5, 3, 1.5], [0, 3, 3, 1], [0, 3.5, 3, 0.5]];

  // ── Estado de la aplicacion ──
  const estado = {
    lugares: [], porId: {}, equivalentes: {},
    favoritos: new Set(), usuario: null,
    paraTi: { activo: false },
    filtro: 'todo',                 // 'todo' | 'parati' | Set(categorias)
    sel: null,
    yo: null, gps: false, primerFix: false,
    noche: false, modoNoche: 'auto',
    listo: false,
    tiposMarcador: [],              // iconos para los lugares propios
    agregando: false,               // modo "toca el mapa para agregar tu lugar"
    relieve: 1.5,                   // exageracion del terreno 3D
  };
  let animCamara = null;            // vista 360 o recorrido aereo en curso
  const pines = {};                 // id -> Marker (persistentes)
  const grupos = {};                // '#grupo-N' -> Marker (se rehacen al filtrar)
  let enPantalla = {};
  let map = null;
  let marcaYo = null, marcaSuelo = null;
  let animDash = null;
  const lineas = { ruta: false, parati: false };   // que lineas animadas hay dibujadas

  const panelFicha = $('#cg-ficha');
  const panelCentro = $('#cg-centro');
  const tarjeta = $('#cg-tarjeta');

  // ─────────────────────────────────────────────────────────
  // UTILIDADES
  // ─────────────────────────────────────────────────────────
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  const cat = (l) => CATS[l.cat] || CATS.cultura;
  const icono = (nombre, extra = '') => `<svg viewBox="0 0 24 24" aria-hidden="true" ${extra}>${ICONOS[nombre] || ''}</svg>`;
  const hash = (s) => { let h = 0; for (const ch of s) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return h; };
  const normalizar = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const esEscritorio = () => window.matchMedia('(min-width: 960px)').matches;
  const enRegion = (lat, lon) => lat >= REGION.latMin && lat <= REGION.latMax && lon >= REGION.lonMin && lon <= REGION.lonMax;
  const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* almacenamiento bloqueado */ } };
  const leer = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };

  function km(a, b) {
    const R = 6371, rad = Math.PI / 180;
    const dLat = (b.lat - a.lat) * rad, dLon = (b.lon - a.lon) * rad;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function distTxt(d) {
    if (d < 1) return `${Math.max(10, Math.round(d * 100) * 10)} m`;
    return d < 10 ? `${d.toFixed(1)} km` : `${Math.round(d)} km`;
  }
  function tiempoTxt(d) {
    if (d < 3) return `~${Math.max(1, Math.round(d / 4.5 * 60))} min a pie`;
    const h = d / 40;
    return h < 1 ? `~${Math.round(h * 60)} min en auto` : `~${h.toFixed(1).replace('.0', '')} h en auto`;
  }
  const yoEnPuno = () => estado.yo && enRegion(estado.yo.lat, estado.yo.lon);
  const distanciaA = (l) => (yoEnPuno() ? km(estado.yo, l) : null);
  const paraTiDe = (id) => (estado.paraTi.activo && estado.paraTi.lugares[id]) || null;

  // ilustracion propia cuando el lugar no tiene foto
  function ilustracion(l) {
    const c = cat(l);
    return `<div class="cg-ilus" style="--c:${c.color}">
      <svg class="cg-ilus__fondo" viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <circle cx="252" cy="50" r="22" fill="rgba(255,238,175,.85)"/>
        <path d="M0 122 60 72l35 28 55-58 50 52 40-26 80 52v60H0z" fill="rgba(255,255,255,.26)"/>
        <path d="m150 42 16 18-8-2-8 6-8-7-6 2z" fill="rgba(255,255,255,.85)"/>
        <path d="m0 140 70-34 50 22 70-34 70 32 60-16v70H0z" fill="rgba(0,0,0,.16)"/>
        <rect y="150" width="320" height="30" fill="rgba(255,255,255,.2)"/>
        <path d="M24 162h36M96 170h46M206 160h56" stroke="rgba(255,255,255,.55)" stroke-width="3" stroke-linecap="round"/>
      </svg>
      <span class="cg-ilus__icono">${icono(c.icono)}</span></div>`;
  }
  function mediaHTML(l) {
    const f = l.fotos && l.fotos[0];
    return f ? `<img src="${esc(f.url)}" alt="${esc(l.nombre)}" data-cg-id="${esc(l.id)}">` : ilustracion(l);
  }
  // si una foto remota falla, se reemplaza por la ilustracion
  function protegerImagenes(raiz) {
    raiz.querySelectorAll('img[data-cg-id]').forEach((img) => {
      img.addEventListener('error', () => {
        const l = estado.porId[img.dataset.cgId];
        if (!l) return;
        const t = document.createElement('div');
        t.innerHTML = ilustracion(l);
        img.replaceWith(t.firstElementChild);
      }, { once: true });
    });
  }
  function etiquetaCat(l) {
    const c = cat(l);
    return `<span class="cg-etq" style="--c:${c.color}"><i>${icono(c.icono)}</i>${esc(c.nombre)}</span>`;
  }

  // ─────────────────────────────────────────────────────────
  // AVISOS
  // ─────────────────────────────────────────────────────────
  let avisoTimer = null;
  function aviso(texto, duracion = 3200, accion = null) {
    const el = $('#cg-aviso');
    el.innerHTML = `<span>${esc(texto)}</span>`;
    if (accion) {
      const b = accion.href ? document.createElement('a') : document.createElement('button');
      b.textContent = accion.texto;
      if (accion.href) { b.href = accion.href; if (/^https?:/.test(accion.href)) b.target = '_blank'; }
      else b.addEventListener('click', () => { el.classList.remove('is-on'); accion.fn(); });
      el.appendChild(b);
    }
    el.classList.add('is-on');
    clearTimeout(avisoTimer);
    avisoTimer = setTimeout(() => el.classList.remove('is-on'), duracion);
  }

  // ─────────────────────────────────────────────────────────
  // MAPA: estilo CHASKI GO
  // ─────────────────────────────────────────────────────────
  function pintar(id, prop, valor) {
    try { map.setPaintProperty(id, prop, valor); } catch (e) { /* capa sin esa propiedad */ }
  }
  function pintarMapa() {
    const style = map && map.getStyle();
    if (!style || !style.layers) return;
    const p = estado.noche ? PALETAS.noche : PALETAS.dia;
    for (const ly of style.layers) {
      const id = ly.id, sl = ly['source-layer'] || '', t = ly.type;
      if (id.startsWith('cg-') || id.startsWith('lugares')) continue;
      if (t === 'background') pintar(id, 'background-color', p.fondo);
      else if (t === 'raster') {            // mapa de respaldo: solo se oscurece de noche
        pintar(id, 'raster-brightness-max', estado.noche ? 0.55 : 1);
        pintar(id, 'raster-saturation', estado.noche ? -0.35 : 0);
      } else if (t === 'fill') {
        if (sl === 'water') pintar(id, 'fill-color', p.agua);
        else if (sl === 'landcover') pintar(id, 'fill-color', /ice|glacier/.test(id) ? p.hielo : /wood|forest/.test(id) ? p.bosque : /wetland/.test(id) ? p.humedal : /sand|beach/.test(id) ? p.arena : p.pasto);
        else if (sl === 'park') pintar(id, 'fill-color', p.parque);
        else if (sl === 'landuse') pintar(id, 'fill-color', /residential|suburb|neighbourhood/.test(id) ? p.residencial : p.tierra);
        else if (sl === 'building') pintar(id, 'fill-color', p.edificio);
        else if (sl === 'aeroway' || sl === 'transportation') pintar(id, 'fill-color', p.via);
      } else if (t === 'fill-extrusion') {
        pintar(id, 'fill-extrusion-color', p.edificio3d);
      } else if (t === 'line') {
        if (sl === 'water' || sl === 'waterway') pintar(id, 'line-color', p.aguaLinea);
        else if (sl === 'transportation') pintar(id, 'line-color', /casing/.test(id) ? p.borde : /motorway|trunk|primary/.test(id) ? p.viaMayor : p.via);
        else if (sl === 'boundary') pintar(id, 'line-color', p.limite);
        else if (sl === 'park') pintar(id, 'line-color', p.parque);
      } else if (t === 'symbol') {
        // mapa limpio: sin iconos de negocios ni numeros de casa (los lugares son nuestros marcadores)
        if (['poi', 'aerodrome_label', 'housenumber'].includes(sl) || /shield/.test(id)) {
          try { map.setLayoutProperty(id, 'visibility', 'none'); } catch (e) { /* sin capa */ }
        } else if (ly.layout && ly.layout['text-field']) {
          pintar(id, 'text-color', sl === 'water_name' ? p.textoAgua : p.texto);
          pintar(id, 'text-halo-color', p.halo);
          if (['place', 'water_name', 'mountain_peak', 'park'].includes(sl)) {   // nombres en espanol
            try { map.setLayoutProperty(id, 'text-field', ['coalesce', ['get', 'name:es'], ['get', 'name']]); } catch (e) { /* sin nombre */ }
          }
        }
      }
    }
    if (map.getLayer('cg-relieve')) {
      pintar('cg-relieve', 'hillshade-shadow-color', p.sombra);
      pintar('cg-relieve', 'hillshade-highlight-color', p.luz);
      pintar('cg-relieve', 'hillshade-accent-color', p.acento);
    }
  }

  function agregarRelieve() {
    // Relieve de los Andes (modelo de elevacion abierto de Mapzen/AWS)
    try {
      map.addSource('cg-dem', {
        type: 'raster-dem', encoding: 'terrarium', tileSize: 256, maxzoom: 12,
        tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
        attribution: 'Relieve: Mapzen / AWS Terrain Tiles',
      });
      const agua = map.getStyle().layers.find((l) => l['source-layer'] === 'water' && l.type === 'fill');
      map.addLayer({
        id: 'cg-relieve', type: 'hillshade', source: 'cg-dem',
        paint: { 'hillshade-exaggeration': 0.42, 'hillshade-illumination-direction': 315 },
      }, agua ? agua.id : undefined);
    } catch (e) { /* sin relieve: el mapa sigue funcionando */ }
    // Terreno 3D: las montanas y el altiplano se levantan con su altura real
    try {
      map.addSource('cg-dem3d', {
        type: 'raster-dem', encoding: 'terrarium', tileSize: 256, maxzoom: 12,
        tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'],
      });
      map.setTerrain({ source: 'cg-dem3d', exaggeration: 1.5 });
      if (map.setSky) map.setSky({ 'sky-color': '#7cc6ec', 'horizon-color': '#d9f1ff', 'fog-color': '#e8f6ff', 'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.6, 'fog-ground-blend': 0.4 });
    } catch (e) { /* navegador sin terreno 3D: queda el relieve sombreado */ }
  }

  const vacio = () => ({ type: 'FeatureCollection', features: [] });
  function geojson(lista) {
    return {
      type: 'FeatureCollection',
      features: lista.map((l) => ({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: [l.lon, l.lat] },
        properties: { id: l.id, cat: l.cat },
      })),
    };
  }

  function prepararCapas() {
    agregarRelieve();
    pintarMapa();

    const sumas = {};
    for (const k of Object.keys(CATS)) sumas[k] = ['+', ['case', ['==', ['get', 'cat'], k], 1, 0]];
    map.addSource('lugares', {
      type: 'geojson', data: geojson(visibles()),
      cluster: true, clusterMaxZoom: 16, clusterRadius: 46, clusterProperties: sumas,
    });
    // capa invisible: obliga a cargar la fuente para construir los marcadores HTML
    map.addLayer({ id: 'lugares-ancla', type: 'circle', source: 'lugares', paint: { 'circle-radius': 1, 'circle-opacity': 0 } });

    map.addSource('cg-precision', { type: 'geojson', data: vacio() });
    map.addLayer({ id: 'cg-precision', type: 'fill', source: 'cg-precision', paint: { 'fill-color': '#19b3d6', 'fill-opacity': 0.12 } }, 'lugares-ancla');
    map.addLayer({ id: 'cg-precision-borde', type: 'line', source: 'cg-precision', paint: { 'line-color': '#19b3d6', 'line-opacity': 0.55, 'line-width': 1.5 } }, 'lugares-ancla');

    const linea = { 'line-cap': 'round', 'line-join': 'round' };
    map.addSource('cg-rutas', { type: 'geojson', data: vacio() });
    map.addLayer({ id: 'cg-rutas-borde', type: 'line', source: 'cg-rutas', layout: linea, paint: { 'line-color': '#ffffff', 'line-width': 8, 'line-opacity': 0.85 } });
    map.addLayer({ id: 'cg-rutas', type: 'line', source: 'cg-rutas', layout: linea, paint: { 'line-color': '#f0a400', 'line-width': 4.5, 'line-dasharray': DASH[0] } });
    map.addSource('cg-ruta', { type: 'geojson', data: vacio() });
    map.addLayer({ id: 'cg-ruta-borde', type: 'line', source: 'cg-ruta', layout: linea, paint: { 'line-color': '#ffffff', 'line-width': 9, 'line-opacity': 0.9 } });
    map.addLayer({ id: 'cg-ruta', type: 'line', source: 'cg-ruta', layout: linea, paint: { 'line-color': '#0b78a8', 'line-width': 5, 'line-dasharray': DASH[0] } });
    map.addSource('cg-ruta-lancha', { type: 'geojson', data: vacio() });
    map.addLayer({ id: 'cg-ruta-lancha', type: 'line', source: 'cg-ruta-lancha', layout: linea, paint: { 'line-color': '#0284c7', 'line-width': 4, 'line-dasharray': [2, 2] } });

    // Arquitectura en 3D (static/chaskigo/monumentos.js): templos, catedral, arco, chullpas...
    if (window.ChaskiMonumentos) {
      map.addSource('cg-monumentos', { type: 'geojson', data: window.ChaskiMonumentos.geojson(estado.lugares) });
      map.addLayer({
        id: 'cg-monumentos', type: 'fill-extrusion', source: 'cg-monumentos', minzoom: 13,
        paint: {
          'fill-extrusion-color': ['get', 'c'], 'fill-extrusion-base': ['get', 'b'], 'fill-extrusion-height': ['get', 'h'],
          'fill-extrusion-opacity': ['interpolate', ['linear'], ['zoom'], 13, 0, 14, 1],
          'fill-extrusion-vertical-gradient': true,
        },
      });
      map.on('mouseenter', 'cg-monumentos', () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', 'cg-monumentos', () => { map.getCanvas().style.cursor = ''; });
    }

    // Marcadores: se recalculan al terminar cada movimiento y, mientras dura, como maximo cada 150 ms
    let ultimo = 0;
    map.on('move', () => { const t = performance.now(); if (t - ultimo > 150) { ultimo = t; programarMarcadores(); } });
    map.on('moveend', programarMarcadores);
    map.on('sourcedata', (e) => { if (e.sourceId === 'lugares' && e.isSourceLoaded) programarMarcadores(); });
    // mientras el mapa se mueve los pines no flotan (el navegador solo dibuja el mapa)
    map.on('movestart', () => document.body.classList.add('cg-moviendo'));
    map.on('moveend', () => document.body.classList.remove('cg-moviendo'));
    map.on('click', (e) => {
      if (e.originalEvent && e.originalEvent.target.closest && e.originalEvent.target.closest('.cg-pin, .cg-grupo')) return;
      if (estado.agregando) { elegirPunto(e.lngLat); return; }
      const mon = map.getLayer('cg-monumentos') && map.queryRenderedFeatures(e.point, { layers: ['cg-monumentos'] })[0];
      if (mon) { seleccionar(mon.properties.id); return; }       // tocar un edificio 3D abre su lugar
      if (estado.sel) deseleccionar();
    });
    // clic derecho (PC) o mantener presionado (celular): agregar un lugar ahi mismo
    map.on('contextmenu', (e) => { e.preventDefault && e.preventDefault(); iniciarAgregar(e.lngLat); });
    // cualquier gesto del usuario detiene la vista 360 o el recorrido aereo
    ['mousedown', 'touchstart', 'wheel'].forEach((ev) => map.on(ev, detenerCamara));
    map.on('rotate', actualizarBrujula);
    map.on('pitch', actualizarBrujula);
    map.on('moveend', actualizarRadar);
    refrescarRutasParaTi();
  }

  // ─────────────────────────────────────────────────────────
  // MARCADORES (pines flotantes + grupos)
  // ─────────────────────────────────────────────────────────
  let programado = false;
  function programarMarcadores() {
    if (programado) return;
    programado = true;
    requestAnimationFrame(() => { programado = false; actualizarMarcadores(); });
  }

  function actualizarMarcadores() {
    if (!map.getSource('lugares') || !map.isSourceLoaded('lugares')) return;
    const nuevos = {};
    for (const f of map.querySourceFeatures('lugares')) {
      const p = f.properties;
      let id, m;
      if (p.cluster) {
        id = '#grupo-' + p.cluster_id;
        if (nuevos[id]) continue;
        m = grupos[id] || (grupos[id] = crearGrupo(p, f.geometry.coordinates));
      } else {
        id = p.id;
        if (nuevos[id] || !estado.porId[id]) continue;
        m = pines[id] || (pines[id] = crearPin(estado.porId[id]));
      }
      nuevos[id] = m;
      if (!enPantalla[id]) m.addTo(map);
    }
    for (const id in enPantalla) if (!nuevos[id]) enPantalla[id].remove();
    enPantalla = nuevos;
  }

  function crearPin(l) {
    const c = cat(l);
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'cg-pin cg-pin--entra';
    el.style.setProperty('--c', c.color);
    el.style.setProperty('--d', `${(hash(l.id) % 3200) / 1000}s`);   // cada pin flota a su ritmo
    el.setAttribute('aria-label', `${l.nombre}. ${c.nombre}`);
    el.innerHTML = `<span class="cg-pin__sombra"></span><span class="cg-pin__poste"></span>
      <span class="cg-pin__flota"><span class="cg-pin__disco">${l.simbolo ? `<span class="material-symbols-outlined cg-lleno">${esc(l.simbolo)}</span>` : icono(c.icono)}</span>
      <span class="cg-pin__insignia"></span>
      <span class="cg-pin__fav"><span class="material-symbols-outlined cg-lleno">favorite</span></span></span>
      <span class="cg-pin__nombre">${esc(l.nombre)}</span>`;
    el.addEventListener('click', (ev) => { ev.stopPropagation(); seleccionar(l.id); });
    setTimeout(() => el.classList.remove('cg-pin--entra'), 700);
    const m = new maplibregl.Marker({ element: el, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport' })
      .setLngLat([l.lon, l.lat]);
    pines[l.id] = m;
    decorarPin(l.id);
    return m;
  }

  function decorarPin(id) {
    const m = pines[id];
    if (!m) return;
    const el = m.getElement();
    const pt = paraTiDe(id);
    const esTop = !!pt && estado.paraTi.top === id;
    el.classList.toggle('is-parati', !!pt);
    el.classList.toggle('is-top', esTop);
    el.classList.toggle('is-fav', estado.favoritos.has(id));
    el.classList.toggle('is-sel', estado.sel === id);
    el.classList.toggle('is-mio', (estado.porId[id] || {}).tipo === 'mio');
    el.querySelector('.cg-pin__insignia').textContent = pt ? (esTop ? '★ Tu #1' : pt.origen === 'experto' ? `★ ${pt.score}%` : '★') : '';
  }
  // Texto del puntaje: el experto da un score hibrido; el catalogo, % de intereses en comun
  const puntajeTxt = (pt) => (pt.origen === 'experto' ? `IA ${pt.score}%` : `${pt.score}% de tus intereses`);
  const decorarTodos = () => Object.keys(pines).forEach(decorarPin);

  function crearGrupo(p, coords) {
    const total = p.point_count;
    let acum = 0;
    const segmentos = Object.keys(CATS).filter((k) => p[k]).map((k) => {
      const a = (acum / total) * 360; acum += p[k];
      return `${CATS[k].color} ${a}deg ${(acum / total) * 360}deg`;
    });
    const s = total < 10 ? 50 : total < 30 ? 58 : 66;
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'cg-grupo';
    el.setAttribute('aria-label', `${total} lugares en esta zona. Acercar`);
    el.innerHTML = `<span class="cg-grupo__aro" style="--s:${s}px;background:conic-gradient(${segmentos.join(',')})"><span class="cg-grupo__in"><b>${total}</b><small>lugares</small></span></span>`;
    el.addEventListener('click', async (ev) => {
      ev.stopPropagation();
      let z = map.getZoom() + 2;
      try { z = await map.getSource('lugares').getClusterExpansionZoom(p.cluster_id); } catch (e) { /* zoom por defecto */ }
      map.easeTo({ center: coords, zoom: Math.min(z + 0.4, 18), pitch: Math.max(map.getPitch(), 40), duration: 900 });
    });
    return new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat(coords);
  }

  // ─────────────────────────────────────────────────────────
  // FILTROS
  // ─────────────────────────────────────────────────────────
  function pasaFiltro(l) {
    const f = estado.filtro;
    if (f === 'todo') return true;
    if (f === 'parati') return !!paraTiDe(l.id);
    return f.has(l.cat);
  }
  const visibles = () => estado.lugares.filter(pasaFiltro);

  function refrescarFuente() {
    const src = map && map.getSource('lugares');
    if (!src) return;
    src.setData(geojson(visibles()));
    for (const id in grupos) { grupos[id].remove(); delete grupos[id]; delete enPantalla[id]; }
    refrescarRutasParaTi();
  }

  function refrescarRutasParaTi() {
    const src = map && map.getSource('cg-rutas');
    if (!src) return;
    let features = [];
    if (estado.filtro === 'parati' && estado.paraTi.activo) {
      features = (estado.paraTi.rutas || []).map((r) => ({
        type: 'Feature',
        properties: { id: r.id },
        geometry: { type: 'LineString', coordinates: r.claves.map((c) => estado.porId[c]).filter(Boolean).map((l) => [l.lon, l.lat]) },
      })).filter((f) => f.geometry.coordinates.length > 1);
    }
    src.setData({ type: 'FeatureCollection', features });
    lineas.parati = features.length > 0;
    animarLineas();
  }

  function chipHTML(f, etiqueta, ico, n, clase = '', color = '') {
    return `<button type="button" class="cg-chip ${clase}" data-f="${f}" aria-pressed="false" ${color ? `style="--c:${color}"` : ''}>
      <span class="cg-chip__ico">${ico}</span>${esc(etiqueta)}${n !== '' ? `<span class="cg-chip__n">${n}</span>` : ''}</button>`;
  }
  function renderChips() {
    const conteo = {};
    for (const l of estado.lugares) conteo[l.cat] = (conteo[l.cat] || 0) + 1;
    const nParaTi = estado.paraTi.activo ? Object.keys(estado.paraTi.lugares).length : '';
    let html = chipHTML('todo', 'Todo', '<span class="material-symbols-outlined">apps</span>', estado.lugares.length, 'cg-chip--todo');
    html += chipHTML('parati', 'Para ti', '<span class="material-symbols-outlined cg-lleno">auto_awesome</span>', nParaTi, 'cg-chip--parati');
    for (const [k, c] of Object.entries(CATS)) if (conteo[k]) html += chipHTML(k, c.corto, icono(c.icono), conteo[k], '', c.color);
    const cont = $('#cg-chips');
    cont.innerHTML = html;
    cont.querySelectorAll('.cg-chip').forEach((b) => b.addEventListener('click', () => alPulsarChip(b.dataset.f)));
    marcarChips();
  }
  function marcarChips() {
    document.querySelectorAll('.cg-chip').forEach((b) => {
      const f = b.dataset.f, actual = estado.filtro;
      const on = f === actual || (actual instanceof Set && actual.has(f));
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function alPulsarChip(f) {
    if (f === 'todo') estado.filtro = 'todo';
    else if (f === 'parati') {
      if (!estado.paraTi.activo) { abrirInvitacionParaTi(); return; }
      estado.filtro = estado.filtro === 'parati' ? 'todo' : 'parati';
    } else {
      const s = estado.filtro instanceof Set ? new Set(estado.filtro) : new Set();
      if (s.has(f)) s.delete(f); else s.add(f);
      estado.filtro = s.size ? s : 'todo';
    }
    aplicarFiltro();
  }
  function aplicarFiltro({ encuadrar = true } = {}) {
    marcarChips();
    refrescarFuente();
    renderBanda();
    actualizarRadar();
    if (estado.sel && !pasaFiltro(estado.porId[estado.sel])) deseleccionar();
    if (encuadrar && estado.filtro !== 'todo') encuadrarSiNoSeVen();
  }
  // Si ninguno de los lugares filtrados esta a la vista, el mapa vuela hacia ellos
  function encuadrarSiNoSeVen() {
    const lista = visibles();
    if (!lista.length) { aviso('No hay lugares con ese filtro.'); return; }
    const b = map.getBounds();
    if (lista.some((l) => b.contains([l.lon, l.lat]))) return;
    const caja = new maplibregl.LngLatBounds();
    lista.forEach((l) => caja.extend([l.lon, l.lat]));
    map.fitBounds(caja, { padding: { top: 170, bottom: 150, left: 50, right: 50 }, maxZoom: 15.5, duration: 1600 });
  }

  function renderBanda() {
    const el = $('#cg-banda');
    if (estado.filtro !== 'parati' || !estado.paraTi.activo) { el.hidden = true; return; }
    const pt = estado.paraTi;
    const n = Object.keys(pt.lugares).length;
    const intereses = (pt.intereses || []).slice(0, 3).join(', ');
    el.innerHTML = `<span class="material-symbols-outlined cg-lleno">auto_awesome</span>
      <span><b>${n} lugares para ti</b> · elegidos por el sistema experto${intereses ? ` según: ${esc(intereses)}` : ''}${pt.rutas && pt.rutas.length ? ' · rutas en dorado' : ''}</span>
      <a href="${CFG.urls.resultado}">¿Por qué?</a>`;
    el.hidden = false;
  }

  // ─────────────────────────────────────────────────────────
  // SELECCION: tarjeta flotante
  // ─────────────────────────────────────────────────────────
  function seleccionar(id, { volar = true } = {}) {
    id = estado.equivalentes[id] || id;
    const l = estado.porId[id];
    if (!l) return;
    if (!pasaFiltro(l)) { estado.filtro = 'todo'; aplicarFiltro({ encuadrar: false }); }
    const previo = estado.sel;
    estado.sel = id;
    if (previo) decorarPin(previo);
    decorarPin(id);
    limpiarRuta();
    mostrarTarjeta(l);
    if (volar) {
      map.flyTo({
        center: [l.lon, l.lat],
        zoom: Math.max(map.getZoom(), 17.3),   // > clusterMaxZoom: todos los pines sueltos
        pitch: Math.max(map.getPitch(), 52),
        bearing: map.getBearing(),
        offset: [0, esEscritorio() ? 0 : -90],
        speed: 1.15, curve: 1.45, essential: true,
      });
    }
    try { history.replaceState(null, '', `?lugar=${encodeURIComponent(id)}`); } catch (e) { /* sin historial */ }
  }

  function deseleccionar() {
    const previo = estado.sel;
    estado.sel = null;
    if (previo) decorarPin(previo);
    tarjeta.classList.remove('is-on');
    tarjeta.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('cg-con-tarjeta');
    limpiarRuta();
    try { history.replaceState(null, '', location.pathname); } catch (e) { /* sin historial */ }
  }

  function mostrarTarjeta(l) {
    const d = distanciaA(l);
    const pt = paraTiDe(l.id);
    tarjeta.innerHTML = `
      <span class="cg-tarjeta__media">${mediaHTML(l)}</span>
      <span class="cg-tarjeta__cuerpo">
        <span class="cg-tarjeta__meta">${etiquetaCat(l)}${d !== null ? `<span class="cg-dist"><span class="material-symbols-outlined">near_me</span>${distTxt(d)}</span>` : ''}</span>
        <span class="cg-tarjeta__titulo">${esc(l.nombre)}</span>
        ${l.puntuacion ? `<span class="cg-estrellas cg-estrellas--tarjeta" aria-label="${l.puntuacion} de 5 estrellas">${'★'.repeat(l.puntuacion)}${'☆'.repeat(5 - l.puntuacion)}</span>` : ''}
        ${l.fecha ? `<span class="cg-fecha"><span class="material-symbols-outlined">event</span>${esc(l.fecha)}</span>` : ''}
        <span class="cg-tarjeta__desc">${esc(l.desc || l.zona || '')}</span>
        <span class="cg-tarjeta__pie">
          ${pt ? `<span class="cg-parati-etq"><span class="material-symbols-outlined cg-lleno">auto_awesome</span>${estado.paraTi.top === l.id ? 'Tu #1 · ' : 'Para ti · '}${esc(puntajeTxt(pt))}</span>` : `<span class="cg-dist">${esc(l.zona || '')}</span>`}
          <span class="cg-tarjeta__mas">Ver ficha<span class="material-symbols-outlined">chevron_right</span></span>
        </span>
      </span>
      <button type="button" class="cg-cerrar" aria-label="Cerrar" data-cerrar-tarjeta><span class="material-symbols-outlined">close</span></button>`;
    protegerImagenes(tarjeta);
    tarjeta.setAttribute('aria-label', `${l.nombre}: ver ficha completa`);
    tarjeta.setAttribute('aria-hidden', 'false');
    // reinicia la animacion de entrada
    tarjeta.classList.remove('is-on');
    void tarjeta.offsetWidth;
    tarjeta.classList.add('is-on');
    document.body.classList.add('cg-con-tarjeta');
  }

  tarjeta.addEventListener('click', (ev) => {
    if (ev.target.closest('[data-cerrar-tarjeta]')) { ev.stopPropagation(); deseleccionar(); return; }
    const l = estado.porId[estado.sel];
    if (l) abrirFicha(l);
  });
  tarjeta.addEventListener('keydown', (ev) => {
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target === tarjeta) {
      ev.preventDefault();
      const l = estado.porId[estado.sel];
      if (l) abrirFicha(l);
    }
  });
  // deslizar la tarjeta hacia abajo la cierra
  (() => {
    let y0 = null;
    tarjeta.addEventListener('touchstart', (e) => { y0 = e.touches[0].clientY; }, { passive: true });
    tarjeta.addEventListener('touchend', (e) => {
      if (y0 !== null && e.changedTouches[0].clientY - y0 > 60) deseleccionar();
      y0 = null;
    });
  })();

  // ─────────────────────────────────────────────────────────
  // PANELES (ficha, menu, cuenta, radar)
  // ─────────────────────────────────────────────────────────
  function abrirPanel(panel, html) {
    [panelFicha, panelCentro].forEach((p) => { if (p !== panel) cerrarPanel(p); });
    const scroll = $('.cg-panel__scroll', panel);
    scroll.innerHTML = html;
    scroll.scrollTop = 0;
    protegerImagenes(scroll);
    panel.classList.add('is-on');
    panel.setAttribute('aria-hidden', 'false');
    if (panel === panelFicha) document.body.classList.add('cg-con-ficha');
    setTimeout(() => { const f = $('[data-foco]', panel); if (f) f.focus({ preventScroll: true }); }, 60);
  }
  function cerrarPanel(panel) {
    if (!panel.classList.contains('is-on')) return;
    panel.classList.remove('is-on');
    panel.setAttribute('aria-hidden', 'true');
    if (panel === panelFicha) document.body.classList.remove('cg-con-ficha');
  }
  const hayPanelAbierto = () => panelFicha.classList.contains('is-on') || panelCentro.classList.contains('is-on');

  [panelFicha, panelCentro].forEach((panel) => {
    panel.addEventListener('click', (ev) => {
      if (ev.target.classList.contains('cg-panel__fondo') || ev.target.closest('[data-cerrar]')) cerrarPanel(panel);
    });
    // arrastrar hacia abajo desde arriba del panel para cerrarlo (movil)
    const hoja = $('.cg-panel__hoja', panel);
    const scroll = $('.cg-panel__scroll', panel);
    let y0 = null, dy = 0;
    hoja.addEventListener('touchstart', (e) => {
      if (scroll.scrollTop > 0 || esEscritorio()) { y0 = null; return; }
      y0 = e.touches[0].clientY; dy = 0;
    }, { passive: true });
    hoja.addEventListener('touchmove', (e) => {
      if (y0 === null) return;
      dy = Math.max(0, e.touches[0].clientY - y0);
      if (dy > 0) { hoja.style.transition = 'none'; hoja.style.transform = `translateY(${dy}px)`; }
    }, { passive: true });
    hoja.addEventListener('touchend', () => {
      if (y0 === null) return;
      hoja.style.transition = ''; hoja.style.transform = '';
      if (dy > 110) cerrarPanel(panel);
      y0 = null;
    });
  });

  // ── Ficha completa ──
  function abrirFicha(l) {
    const c = cat(l);
    const pt = paraTiDe(l.id);
    const d = distanciaA(l);
    const foto = l.fotos && l.fotos[0];
    const esGastro = l.tipo === 'gastronomia';
    const esMio = l.tipo === 'mio';
    const fav = estado.favoritos.has(l.id);

    const datos = (l.ficha || [])
      .filter(([k]) => !(esGastro && ['Calificacion', 'Direccion', 'Tip'].includes(k)))   // ya se muestran arriba
      .map(([k, v]) => `<div class="cg-dato${ANCHAS.has(k) ? ' cg-dato--ancho' : ''}"><small>${esc(ETIQUETAS[k] || k)}</small><span>${esc(v)}</span></div>`)
      .join('');

    const rutas = pt ? (estado.paraTi.rutas || []).filter((r) => r.claves.includes(l.id)) : [];
    const porque = pt ? `<div class="cg-porque">
        <div class="cg-porque__t"><span class="material-symbols-outlined cg-lleno">auto_awesome</span>${estado.paraTi.top === l.id ? 'Tu destino #1' : 'Recomendado para ti'}
          <span class="cg-porque__score" title="${pt.origen === 'experto' ? 'Coincidencia IA (score híbrido)' : 'Intereses en común'}">${pt.score}%</span></div>
        <p>${pt.origen === 'experto'
          ? `El sistema experto activó la <b>regla ${esc(pt.regla)}</b>: SI ${esc(pt.motivo)} ENTONCES te recomienda este lugar. Coincidencia IA (score híbrido): ${pt.score}%.`
          : `Según la base de datos de lugares, ${esc(pt.motivo)}.`}</p>
        ${rutas.map((r) => `<div class="cg-porque__ruta">${esc(r.detalle)}</div>`).join('')}
        <a href="${CFG.urls.resultado}">Ver explicación completa<span class="material-symbols-outlined">chevron_right</span></a>
      </div>` : '';

    let rating = '';
    if (esGastro && l.rating) {
      const llenas = Math.round(l.rating);
      rating = `<p style="margin-bottom:8px"><span class="cg-estrellas">${'★'.repeat(llenas)}${'☆'.repeat(5 - llenas)}</span>
        <b>${l.rating.toFixed(1)}</b> <span class="cg-suave">(${Number(l.resenas || 0).toLocaleString('es-PE')} reseñas en Google Maps)</span></p>`;
    }

    const intereses = (l.intereses || []).map((i) => `<span class="cg-tag">${esc(INTERESES[i] || i)}</span>`).join('');
    const nota = `${l.lat.toFixed(5)}, ${l.lon.toFixed(5)}`;

    const html = `<article class="cg-ficha">
      <div class="cg-ficha__hero">
        ${mediaHTML(l)}
        <button type="button" class="cg-cerrar" data-cerrar aria-label="Cerrar ficha" data-foco><span class="material-symbols-outlined">close</span></button>
        ${foto && foto.credito ? `<a class="cg-ficha__credito" href="${esc(foto.enlace)}" target="_blank" rel="noopener">Foto: ${esc(foto.credito)}</a>` : ''}
        <div class="cg-ficha__sobre">
          ${etiquetaCat(l)}
          <h2 class="cg-ficha__nombre">${esc(l.nombre)}</h2>
          <div class="cg-ficha__zona"><span class="material-symbols-outlined">location_on</span>${esc(l.zona || 'Puno')}</div>
          ${l.fecha ? `<div class="cg-fecha cg-fecha--ficha"><span class="material-symbols-outlined">event</span>${esc(l.fecha)}</div>` : ''}
        </div>
      </div>
      <div class="cg-ficha__textil"></div>
      <div class="cg-acciones">
        <a class="cg-accion cg-accion--pri" href="${esc(l.maps)}" target="_blank" rel="noopener"><span class="cg-accion__ico"><span class="material-symbols-outlined">directions</span></span>Cómo llegar</a>
        <button type="button" class="cg-accion" data-accion="ruta"><span class="cg-accion__ico"><span class="material-symbols-outlined">route</span></span>Ver ruta</button>
        ${esMio
          ? `<button type="button" class="cg-accion" data-accion="editar"><span class="cg-accion__ico"><span class="material-symbols-outlined">edit</span></span>Editar</button>
             <button type="button" class="cg-accion" data-accion="borrar"><span class="cg-accion__ico"><span class="material-symbols-outlined">delete</span></span><span data-borrar-txt>Borrar</span></button>`
          : `<button type="button" class="cg-accion${fav ? ' is-on' : ''}" data-accion="fav" ${esGastro ? 'disabled title="Disponible para lugares turísticos"' : ''}><span class="cg-accion__ico"><span class="material-symbols-outlined${fav ? ' cg-lleno' : ''}">favorite</span></span>${fav ? 'Guardado' : 'Guardar'}</button>
             <button type="button" class="cg-accion" data-accion="compartir"><span class="cg-accion__ico"><span class="material-symbols-outlined">share</span></span>Compartir</button>`}
        <button type="button" class="cg-accion" data-accion="360"><span class="cg-accion__ico"><span class="material-symbols-outlined">360</span></span>Vista 360°</button>
      </div>
      ${d !== null ? `<div class="cg-distancia-fila"><span class="material-symbols-outlined">near_me</span><span><b>${distTxt(d)}</b> en línea recta · ${tiempoTxt(d)}</span></div>` : ''}
      ${porque}
      <section class="cg-sec">
        <h3 class="cg-sec__t"><span class="material-symbols-outlined">info</span>Sobre este lugar</h3>
        ${rating}
        <p>${esc(l.desc || 'Lugar de la región Puno.')}</p>
      </section>
      ${datos ? `<section class="cg-sec"><h3 class="cg-sec__t"><span class="material-symbols-outlined">fact_check</span>Datos para tu visita</h3><div class="cg-datos">${datos}</div></section>` : ''}
      ${intereses ? `<section class="cg-sec"><h3 class="cg-sec__t"><span class="material-symbols-outlined">interests</span>Ideal si te gusta</h3><div class="cg-tags">${intereses}</div></section>` : ''}
      <section class="cg-sec">
        <h3 class="cg-sec__t"><span class="material-symbols-outlined">pin_drop</span>Ubicación</h3>
        <div class="cg-ubic"><span class="cg-ubic__ico"><span class="material-symbols-outlined">${esGastro ? 'storefront' : 'landscape'}</span></span>
          <div><b>${esc(l.direccion || l.zona || 'Región Puno')}</b><small>${esc(nota)}</small></div></div>
      </section>
      <section class="cg-sec" data-galeria hidden>
        <h3 class="cg-sec__t"><span class="material-symbols-outlined">photo_library</span>Fotografías</h3>
        <div class="cg-galeria"></div>
        <div class="cg-wiki"></div>
      </section>
      <section class="cg-sec"><p class="cg-suave">${esc(c.nombre)} · Datos de la base CHASKI${foto && foto.credito ? ' · Fotos libres de Wikimedia Commons' : ''} · Mapa © OpenStreetMap</p></section>
    </article>`;

    abrirPanel(panelFicha, html);
    const raiz = $('.cg-panel__scroll', panelFicha);
    raiz.querySelector('[data-accion="ruta"]').addEventListener('click', () => trazarRuta(l));
    raiz.querySelector('[data-accion="360"]').addEventListener('click', () => vista360(l));
    if (esMio) {
      raiz.querySelector('[data-accion="editar"]').addEventListener('click', () => abrirFormMarcador({ lat: l.lat, lon: l.lon }, l));
      raiz.querySelector('[data-accion="borrar"]').addEventListener('click', (e) => borrarMarcador(l, e.currentTarget));
    } else {
      raiz.querySelector('[data-accion="fav"]').addEventListener('click', (e) => alternarFavorito(l, e.currentTarget));
      raiz.querySelector('[data-accion="compartir"]').addEventListener('click', () => compartir(l));
    }
    cargarGaleria(l, raiz.querySelector('[data-galeria]'));
  }

  // Galeria: fotos propias extra + fotos libres del articulo de Wikipedia
  const nombreArchivo = (s) => normalizar(decodeURIComponent(String(s).split('/').pop().split('?')[0]).replace(/^(file|archivo):/i, '').replace(/ /g, '_'));
  async function cargarGaleria(l, seccion) {
    const fotos = (l.fotos || []).slice(1).map((f) => ({ src: f.url, href: f.enlace || f.url }));
    const portada = l.fotos && l.fotos[0] ? nombreArchivo(l.fotos[0].url) : '';
    let resumen = null;
    if (l.wiki) {
      const [lang, ...resto] = l.wiki.split(':');
      const titulo = encodeURIComponent(resto.join(':').replace(/ /g, '_'));
      const base = `https://${lang}.wikipedia.org/api/rest_v1/page`;
      try {
        const [medios, sum] = await Promise.all([
          fetch(`${base}/media-list/${titulo}`).then((r) => (r.ok ? r.json() : null)),
          fetch(`${base}/summary/${titulo}`).then((r) => (r.ok ? r.json() : null)),
        ]);
        resumen = sum;
        for (const it of (medios && medios.items) || []) {
          if (it.type !== 'image' || it.showInGallery === false || !it.srcset || !it.srcset.length) continue;
          if (/\.(svg|tif|tiff)$/i.test(it.title) || nombreArchivo(it.title) === portada) continue;
          fotos.push({ src: `https:${it.srcset[0].src}`, href: `https://commons.wikimedia.org/wiki/${encodeURIComponent(it.title)}` });
          if (fotos.length >= 8) break;
        }
      } catch (e) { /* sin conexion a Wikipedia: no se muestra la galeria */ }
    }
    if (!seccion.isConnected || estado.sel !== l.id) return;
    if (fotos.length) {
      seccion.querySelector('.cg-galeria').innerHTML = fotos.map((f) =>
        `<a href="${esc(f.href)}" target="_blank" rel="noopener"><img src="${esc(f.src)}" alt="Foto de ${esc(l.nombre)}" loading="lazy"></a>`).join('');
      seccion.querySelectorAll('.cg-galeria img').forEach((img) => img.addEventListener('error', () => img.parentElement.remove(), { once: true }));
    } else {
      seccion.querySelector('.cg-galeria').remove();
    }
    if (resumen && resumen.extract) {
      const url = resumen.content_urls && resumen.content_urls.desktop ? resumen.content_urls.desktop.page : '#';
      const texto = resumen.extract.length > 320 ? `${resumen.extract.slice(0, 320).replace(/\s+\S*$/, '')}…` : resumen.extract;
      seccion.querySelector('.cg-wiki').innerHTML = `<b>${esc(resumen.title)}</b> — ${esc(texto)} <a href="${esc(url)}" target="_blank" rel="noopener">Leer en Wikipedia</a>`;
    }
    if (fotos.length || (resumen && resumen.extract)) seccion.hidden = false;
  }

  // ── Favoritos (tabla Favorito de la BD, mismo endpoint de siempre) ──
  async function alternarFavorito(l, boton) {
    if (l.tipo === 'gastronomia') return;
    try {
      const r = await fetch(CFG.urls.favorito.replace('__CLAVE__', encodeURIComponent(l.id)), {
        method: 'POST', headers: { Accept: 'application/json' }, credentials: 'same-origin',
      });
      if (r.status === 401) {
        aviso('Inicia sesión para guardar lugares en tu viaje.', 4500, { texto: 'Iniciar sesión', href: CFG.urls.login });
        return;
      }
      const d = await r.json();
      if (!d.ok) throw new Error(d.error);
      if (d.guardado) estado.favoritos.add(l.id); else estado.favoritos.delete(l.id);
      decorarPin(l.id);
      if (boton) {
        boton.classList.toggle('is-on', d.guardado);
        boton.innerHTML = `<span class="cg-accion__ico"><span class="material-symbols-outlined${d.guardado ? ' cg-lleno' : ''}">favorite</span></span>${d.guardado ? 'Guardado' : 'Guardar'}`;
      }
      aviso(d.guardado ? `${l.nombre} se guardó en Mi viaje.` : 'Lo quitaste de Mi viaje.', 2800,
        d.guardado ? { texto: 'Ver Mi viaje', href: CFG.urls.favoritos } : null);
      renderAvatar();
    } catch (e) {
      aviso('No se pudo guardar. Revisa tu conexión.');
    }
  }

  async function compartir(l) {
    const url = `${location.origin}${CFG.urls.inicio}?lugar=${encodeURIComponent(l.id)}`;
    if (navigator.share) {
      try { await navigator.share({ title: `${l.nombre} · CHASKI GO`, text: l.desc || l.nombre, url }); return; } catch (e) { /* cancelado */ }
    }
    try { await navigator.clipboard.writeText(url); aviso('Enlace copiado. ¡Compártelo!'); } catch (e) { aviso(url, 6000); }
  }

  // ── Ruta en el mapa: Dijkstra (servidor) + calles reales (OSRM) ──
  const OSRM = 'https://router.project-osrm.org/route/v1/driving/';
  async function porCalles(seg) {
    // tramo por tierra -> geometria real de las calles; si falla, queda recto
    if (seg.tipo === 'lancha') return seg.puntos;
    const [a, b] = seg.puntos;
    try {
      const r = await fetch(`${OSRM}${a[0]},${a[1]};${b[0]},${b[1]}?overview=full&geometries=geojson`);
      const d = await r.json();
      if (d.code === 'Ok' && d.routes.length) return [a, ...d.routes[0].geometry.coordinates, b];
    } catch (e) { /* sin OSRM: linea directa */ }
    return seg.puntos;
  }
  async function trazarRuta(l) {
    const q = yoEnPuno() ? `?lat=${estado.yo.lat.toFixed(6)}&lon=${estado.yo.lon.toFixed(6)}` : '';
    aviso('Calculando la ruta más rápida (Dijkstra)…', 2500);
    let r;
    try {
      const resp = await fetch(CFG.urls.ruta.replace('__ID__', encodeURIComponent(l.id)) + q, { headers: { Accept: 'application/json' } });
      r = await resp.json();
      if (!r.ok) throw new Error(r.error || 'sin ruta');
    } catch (e) {
      aviso('No se pudo calcular la ruta hacia este lugar.', 4000, { texto: 'Google Maps', href: l.maps });
      return;
    }
    const lineasRuta = await Promise.all(r.segmentos.map(porCalles));
    const features = r.segmentos.map((seg, i) => ({
      type: 'Feature', properties: { tipo: seg.tipo },
      geometry: { type: 'LineString', coordinates: lineasRuta[i] },
    }));
    map.getSource('cg-ruta').setData({ type: 'FeatureCollection', features: features.filter((f) => f.properties.tipo !== 'lancha') });
    map.getSource('cg-ruta-lancha').setData({ type: 'FeatureCollection', features: features.filter((f) => f.properties.tipo === 'lancha') });
    lineas.ruta = true;
    animarLineas();
    if (!esEscritorio()) cerrarPanel(panelFicha);
    const caja = new maplibregl.LngLatBounds();
    lineasRuta.flat().forEach((c) => caja.extend(c));
    map.fitBounds(caja, { padding: { top: 150, bottom: 300, left: esEscritorio() ? 480 : 60, right: 70 }, maxZoom: 16.5, pitch: 50, duration: 1500 });
    const lancha = r.segmentos.some((s2) => s2.tipo === 'lancha') ? ' · incluye lancha' : '';
    aviso(`${r.km} km · ${r.tiempo}${lancha}${r.desde_puno ? ' · desde la Plaza de Armas de Puno' : ''}`, 7000, { texto: 'Google Maps', href: r.maps });
  }
  function limpiarRuta() {
    const src = map && map.getSource('cg-ruta');
    if (src && lineas.ruta) src.setData(vacio());
    const lan = map && map.getSource('cg-ruta-lancha');
    if (lan && lineas.ruta) lan.setData(vacio());
    lineas.ruta = false;
  }
  function animarLineas() {
    const hayLineas = () => lineas.ruta || lineas.parati;
    if (animDash || !hayLineas()) return;
    let paso = 0;
    animDash = setInterval(() => {
      if (!hayLineas()) { clearInterval(animDash); animDash = null; return; }
      if (document.hidden || map.isMoving()) return;   // cada paso repinta el mapa: se salta durante gestos
      paso = (paso + 1) % DASH.length;
      pintar('cg-ruta', 'line-dasharray', DASH[paso]);
      pintar('cg-rutas', 'line-dasharray', DASH[paso]);
    }, 90);
  }

  // ── Menu chakana ──
  function abrirMenu() {
    const pt = estado.paraTi.activo;
    const boton = (accion, icon, texto, color, href) => href
      ? `<a class="cg-menu-btn" href="${href}"><span class="cg-menu-btn__ico" style="--c:${color}"><span class="material-symbols-outlined">${icon}</span></span>${texto}</a>`
      : `<button type="button" class="cg-menu-btn" data-menu="${accion}"><span class="cg-menu-btn__ico" style="--c:${color}"><span class="material-symbols-outlined">${icon}</span></span>${texto}</button>`;
    const html = `<header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
        <h2 class="cg-panel__titulo">Explora Puno</h2>
        <p class="cg-panel__sub">Elige cómo quieres descubrir el altiplano y el lago Titicaca.</p></header>
      <div class="cg-menu-grid">
        ${boton('parati', 'auto_awesome', pt ? 'Ver lo que es<br>para ti' : 'Recomiéndame<br>lugares', 'linear-gradient(135deg,#f7b52c,#ff8a1f)')}
        ${boton('', 'forest', 'Recomendación<br>rápida', '#16a34a', CFG.urls.arbol)}
        ${boton('comer', 'restaurant', 'Comer y<br>salir', '#dc2626')}
        ${boton('buscar', 'search', 'Buscar un<br>lugar', '#0b78a8')}
        ${boton('', 'view_list', `Lista de los<br>${CFG.nLugares} lugares`, '#4338ca', CFG.urls.explorar)}
        ${boton('', 'local_dining', 'Guía<br>gastronómica', '#9d174d', CFG.urls.gastronomia)}
        ${boton('', 'favorite', 'Mi viaje', '#db2777', CFG.urls.favoritos)}
        ${boton('', 'tune', 'Mis<br>preferencias', '#0d9488', CFG.urls.preferencias)}
        ${boton('noche', estado.noche ? 'light_mode' : 'dark_mode', estado.noche ? 'Modo<br>día' : 'Modo<br>noche', '#0b1830')}
        ${boton('agregar', 'add_location_alt', 'Agregar un<br>lugar mío', 'linear-gradient(135deg,#fbbf24,#f59e0b)')}
        ${boton('mios', 'star', 'Mis<br>lugares', '#d97706')}
        ${boton('tour', 'flight', 'Recorrido<br>aéreo 3D', '#0284c7')}
        ${boton('relieve', 'landscape', estado.relieve > 2 ? 'Relieve<br>normal' : 'Montañas<br>más altas', '#0d9488')}
      </div>`;
    abrirPanel(panelCentro, html);
    $('.cg-panel__scroll', panelCentro).querySelectorAll('[data-menu]').forEach((b) => b.addEventListener('click', () => {
      const a = b.dataset.menu;
      cerrarPanel(panelCentro);
      if (a === 'parati') { if (pt) { estado.filtro = 'parati'; aplicarFiltro(); } else abrirInvitacionParaTi(); }
      else if (a === 'comer') { estado.filtro = new Set(['restaurante', 'cantina']); aplicarFiltro(); }
      else if (a === 'buscar') abrirBusqueda();
      else if (a === 'noche') alternarNoche();
      else if (a === 'agregar') iniciarAgregar();
      else if (a === 'mios') verMisLugares();
      else if (a === 'tour') recorridoAereo();
      else if (a === 'relieve') cambiarRelieve();
    }));
  }

  function abrirInvitacionParaTi() {
    const logueado = !!estado.usuario;
    abrirPanel(panelCentro, `<header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
        <h2 class="cg-panel__titulo">Lugares para ti</h2>
        <p class="cg-panel__sub">El sistema experto de CHASKI marca en dorado los lugares ideales para tu viaje.</p></header>
      <div class="cg-cuenta">
        <p class="cg-panel__sub" style="color:var(--cg-ink)">Cuéntanos qué te interesa, cuánto tiempo y presupuesto tienes. Las reglas SI…ENTONCES y el filtrado híbrido elegirán tus lugares y rutas, y los verás brillar en el mapa.</p>
        ${logueado
          ? `<a class="cg-boton cg-boton--oro" href="${CFG.urls.preferencias}" data-foco><span class="material-symbols-outlined">auto_awesome</span>Elegir mis intereses</a>`
          : `<a class="cg-boton cg-boton--pri" href="${CFG.urls.login}" data-foco><span class="material-symbols-outlined">login</span>Iniciar sesión</a>
             <a class="cg-boton" href="${CFG.urls.registro}"><span class="material-symbols-outlined">person_add</span>Crear cuenta gratis</a>`}
      </div>`);
  }

  // ── Cuenta ──
  function renderAvatar() {
    const b = $('#cg-avatar');
    const u = estado.usuario;
    b.innerHTML = u && u.nombre
      ? `${esc(u.nombre.trim().charAt(0).toUpperCase())}<span class="cg-avatar__punto"></span>`
      : '<span class="material-symbols-outlined">directions_run</span>';
    b.setAttribute('aria-label', u ? `Tu cuenta: ${u.nombre}` : 'Iniciar sesión');
  }
  function abrirCuenta() {
    const u = estado.usuario;
    const nFav = estado.favoritos.size;
    const html = u ? `<header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
          <div class="cg-cuenta__perfil"><span class="cg-avatar">${esc(u.nombre.trim().charAt(0).toUpperCase())}</span>
          <div><h2 class="cg-panel__titulo">Hola, ${esc(u.nombre.split(' ')[0])}</h2>
          <p class="cg-panel__sub">${nFav} lugar${nFav === 1 ? '' : 'es'} en tu viaje${estado.paraTi.activo ? ' · recomendaciones activas' : ''}</p></div></div></header>
        <div class="cg-cuenta">
          <a class="cg-boton cg-boton--pri" href="${CFG.urls.favoritos}" data-foco><span class="material-symbols-outlined">favorite</span>Mi viaje</a>
          ${estado.paraTi.activo ? `<a class="cg-boton cg-boton--oro" href="${CFG.urls.resultado}"><span class="material-symbols-outlined">auto_awesome</span>Mi recomendación</a>` : ''}
          <a class="cg-boton" href="${CFG.urls.preferencias}"><span class="material-symbols-outlined">tune</span>Mis preferencias</a>
          <a class="cg-boton" href="${CFG.urls.logout}"><span class="material-symbols-outlined">logout</span>Cerrar sesión</a>
        </div>`
      : `<header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
          <div class="cg-cuenta__perfil"><span class="cg-avatar"><span class="material-symbols-outlined">directions_run</span></span>
          <div><h2 class="cg-panel__titulo">Viajero chaski</h2><p class="cg-panel__sub">Explora libremente. Con tu cuenta guardas lugares y recibes recomendaciones.</p></div></div></header>
        <div class="cg-cuenta">
          <a class="cg-boton cg-boton--pri" href="${CFG.urls.login}" data-foco><span class="material-symbols-outlined">login</span>Iniciar sesión</a>
          <a class="cg-boton" href="${CFG.urls.registro}"><span class="material-symbols-outlined">person_add</span>Crear cuenta</a>
        </div>`;
    abrirPanel(panelCentro, html);
  }

  // ── Radar: lugares cercanos ──
  function origenRadar() {
    if (yoEnPuno()) return { lat: estado.yo.lat, lon: estado.yo.lon, deTi: true };
    const c = map.getCenter();
    return { lat: c.lat, lon: c.lng, deTi: false };
  }
  function actualizarRadar() {
    if (!map || !estado.lugares.length) return;
    const o = origenRadar();
    $('#cg-radar-n').textContent = visibles().filter((l) => km(o, l) <= 2).length;
  }
  function filaHTML(l, der) {
    const c = cat(l);
    return `<li><button type="button" class="cg-fila" data-ir="${esc(l.id)}">
      <span class="cg-fila__ico" style="--c:${c.color}">${icono(c.icono)}</span>
      <span class="cg-fila__txt"><b>${esc(l.nombre)}</b><small>${esc(c.nombre)}${l.zona ? ` · ${esc(l.zona)}` : ''}</small></span>
      ${der ? `<span class="cg-fila__der">${der}</span>` : ''}</button></li>`;
  }
  function conectarFilas(raiz, alElegir) {
    raiz.querySelectorAll('[data-ir]').forEach((b) => b.addEventListener('click', () => { alElegir(); seleccionar(b.dataset.ir); }));
  }
  function abrirRadar() {
    const o = origenRadar();
    const lista = visibles().map((l) => ({ l, d: km(o, l) })).sort((a, b) => a.d - b.d).slice(0, 20);
    abrirPanel(panelCentro, `<header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
        <h2 class="cg-panel__titulo">${o.deTi ? 'Cerca de ti' : 'Cerca del centro del mapa'}</h2>
        <p class="cg-panel__sub">${o.deTi ? 'Según tu ubicación GPS en tiempo real' : 'Mueve el mapa o activa tu ubicación para ver lo que tienes alrededor'}${estado.filtro !== 'todo' ? ' · con tu filtro actual' : ''}</p></header>
      <ul class="cg-lista">${lista.map(({ l, d }) => filaHTML(l, distTxt(d))).join('') || '<li class="cg-vacio">No hay lugares con este filtro.</li>'}</ul>`);
    conectarFilas($('.cg-panel__scroll', panelCentro), () => cerrarPanel(panelCentro));
  }

  // ── Busqueda ──
  const busqueda = $('#cg-buscar');
  const campo = $('#cg-buscar-campo');
  function abrirBusqueda() {
    cerrarPanel(panelCentro);
    busqueda.classList.add('is-on');
    busqueda.setAttribute('aria-hidden', 'false');
    campo.value = '';
    renderBusqueda();
    setTimeout(() => campo.focus(), 50);
  }
  function cerrarBusqueda() {
    busqueda.classList.remove('is-on');
    busqueda.setAttribute('aria-hidden', 'true');
  }
  function renderBusqueda() {
    const q = normalizar(campo.value.trim());
    const res = $('#cg-buscar-res');
    let lista, titulo;
    if (!q) {
      const pt = estado.paraTi.activo ? estado.lugares.filter((l) => paraTiDe(l.id)) : [];
      lista = pt.length ? pt : estado.lugares.filter((l) => l.tipo === 'principal');
      titulo = pt.length ? 'Para ti' : 'Imperdibles de Puno';
    } else {
      const palabras = q.split(/\s+/);           // "templo juli" encuentra los templos de Juli
      lista = estado.lugares.filter((l) => {
        const texto = normalizar(`${l.nombre} ${l.zona || ''} ${cat(l).nombre} ${l.subtipo || ''}`);
        return palabras.every((p) => texto.includes(p));
      }).slice(0, 40);
      titulo = `${lista.length} resultado${lista.length === 1 ? '' : 's'}`;
    }
    res.innerHTML = `<p class="cg-panel__sub" style="padding:6px 20px 0">${titulo}</p>
      <ul class="cg-lista">${lista.map((l) => filaHTML(l, distanciaA(l) !== null ? distTxt(distanciaA(l)) : '')).join('') || '<li class="cg-vacio">No encontramos ese lugar. Prueba con otro nombre o provincia.</li>'}</ul>`;
    conectarFilas(res, cerrarBusqueda);
  }
  campo.addEventListener('input', renderBusqueda);
  campo.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { const b = $('#cg-buscar-res [data-ir]'); if (b) b.click(); }
  });
  $('#cg-buscar-cerrar').addEventListener('click', cerrarBusqueda);

  // ─────────────────────────────────────────────────────────
  // UBICACION EN TIEMPO REAL
  // ─────────────────────────────────────────────────────────
  function circulo(lat, lon, metros) {
    const pts = [], R = 6371000;
    for (let i = 0; i <= 48; i++) {
      const a = (i / 48) * 2 * Math.PI;
      const dLat = (metros * Math.cos(a)) / R, dLon = (metros * Math.sin(a)) / (R * Math.cos(lat * Math.PI / 180));
      pts.push([lon + dLon * 180 / Math.PI, lat + dLat * 180 / Math.PI]);
    }
    return { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [pts] } };
  }
  function dibujarYo() {
    const { lat, lon, acc } = estado.yo;
    if (!marcaYo) {
      const suelo = document.createElement('div');
      suelo.className = 'cg-yo-suelo';
      suelo.innerHTML = '<i></i><i></i><b></b>';
      marcaSuelo = new maplibregl.Marker({ element: suelo, anchor: 'center', pitchAlignment: 'map', rotationAlignment: 'map' });
      const yo = document.createElement('div');
      yo.className = 'cg-yo';
      yo.innerHTML = '<span class="cg-yo__cuerpo"><span class="material-symbols-outlined">directions_run</span></span><span class="cg-yo__pico"></span>';
      yo.setAttribute('aria-label', 'Tu ubicación');
      marcaYo = new maplibregl.Marker({ element: yo, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport', offset: [0, -4] });
    }
    marcaSuelo.setLngLat([lon, lat]).addTo(map);
    marcaYo.setLngLat([lon, lat]).addTo(map);
    const src = map.getSource('cg-precision');
    if (src) src.setData(acc && acc < 1500 ? circulo(lat, lon, acc) : vacio());
  }
  function volarAMi() {
    if (!estado.yo) return;
    map.flyTo({ center: [estado.yo.lon, estado.yo.lat], zoom: 16.6, pitch: 55, duration: 2600, essential: true });
  }
  function alUbicar(pos) {
    const { latitude: lat, longitude: lon, accuracy } = pos.coords;
    estado.yo = { lat, lon, acc: accuracy };
    const dentro = enRegion(lat, lon);
    if (dentro && map && map.getSource('cg-precision')) dibujarYo();
    if (!estado.primerFix) {
      estado.primerFix = true;
      if (dentro) {
        if (estado.listo && !estado.sel) volarAMi();
        aviso('¡Te encontramos! Mira qué hay a tu alrededor.', 3000, { texto: 'Cerca de mí', fn: abrirRadar });
      } else {
        aviso('Estás fuera de la región Puno: explora el mapa libremente.', 4200);
      }
    }
    actualizarRadar();
  }
  function localizar(manual = false) {
    if (estado.yo && manual) {
      if (yoEnPuno()) volarAMi(); else aviso('Tu ubicación está fuera de la región Puno.', 3500);
      return;
    }
    if (!('geolocation' in navigator)) { if (manual) aviso('Tu navegador no permite obtener tu ubicación.'); return; }
    if (estado.gps) { if (manual) aviso('Buscando tu ubicación…'); return; }
    estado.gps = true;
    if (manual) aviso('Buscando tu ubicación…');
    navigator.geolocation.watchPosition(alUbicar, (err) => {
      estado.gps = false;
      if (manual || err.code !== err.PERMISSION_DENIED) {
        aviso(err.code === err.PERMISSION_DENIED ? 'Activa el permiso de ubicación del navegador para verte en el mapa.' : 'No pudimos obtener tu ubicación ahora.', 4200);
      }
    }, { enableHighAccuracy: true, maximumAge: 15000, timeout: 25000 });
  }

  // ─────────────────────────────────────────────────────────
  // MIS LUGARES: el usuario agrega sus propios marcadores
  // ─────────────────────────────────────────────────────────
  let marcaNueva = null;            // marcador temporal (arrastrable) del punto elegido
  function pedirLogin(texto) {
    aviso(texto, 5000, { texto: 'Iniciar sesión', href: CFG.urls.login });
  }
  function iniciarAgregar(lngLat) {
    if (!map) return;
    if (!estado.usuario) { pedirLogin('Inicia sesión para guardar tus propios lugares en el mapa.'); return; }
    deseleccionar();
    cerrarPanel(panelCentro);
    if (lngLat) { elegirPunto(lngLat); return; }
    estado.agregando = true;
    document.body.classList.add('cg-modo-agregar');
    $('#cg-agregar').classList.add('is-on');
    aviso('Toca el mapa en el punto donde está tu lugar.', 600000,
      { texto: 'Cancelar', fn: cancelarAgregar });
  }
  function cancelarAgregar() {
    estado.agregando = false;
    document.body.classList.remove('cg-modo-agregar');
    $('#cg-agregar').classList.remove('is-on');
    $('#cg-aviso').classList.remove('is-on');
    if (marcaNueva) { marcaNueva.remove(); marcaNueva = null; }
  }
  function ponerMarcaNueva(lat, lon) {
    if (!marcaNueva) {
      const el = document.createElement('div');
      el.className = 'cg-nuevo';
      el.innerHTML = '<span class="cg-nuevo__salta"><span class="material-symbols-outlined cg-lleno">add_location_alt</span></span>';
      marcaNueva = new maplibregl.Marker({ element: el, anchor: 'bottom', draggable: true });
      marcaNueva.on('dragend', () => {          // al arrastrarlo se actualiza el formulario
        const p = marcaNueva.getLngLat();
        const f = $('#cg-form-marcador');
        if (f) { f.dataset.lat = p.lat; f.dataset.lon = p.lng; $('[data-coords]', f).textContent = `${p.lat.toFixed(5)}, ${p.lng.toFixed(5)}`; }
      });
    }
    marcaNueva.setLngLat([lon, lat]).addTo(map);
  }
  function elegirPunto(lngLat) {
    estado.agregando = false;
    document.body.classList.remove('cg-modo-agregar');
    $('#cg-agregar').classList.remove('is-on');
    $('#cg-aviso').classList.remove('is-on');
    if (!enRegion(lngLat.lat, lngLat.lng)) { aviso('Elige un punto dentro de la región Puno.'); return; }
    abrirFormMarcador({ lat: lngLat.lat, lon: lngLat.lng });
  }

  function abrirFormMarcador(punto, l = null) {
    ponerMarcaNueva(punto.lat, punto.lon);
    if (l && pines[l.id]) pines[l.id].getElement().style.visibility = 'hidden';   // al editar se ve solo el arrastrable
    const tipos = estado.tiposMarcador;
    const actual = (l && l.tipo_marcador) || 'favorito';
    const nota = l ? (l.desc || '') : '';
    const puntos = (l && l.puntuacion) || 0;
    const fotoActual = l && l.fotos && l.fotos[0] ? l.fotos[0].url : '';
    abrirPanel(panelFicha, `<form id="cg-form-marcador" class="cg-form" data-lat="${punto.lat}" data-lon="${punto.lon}" novalidate>
      <header class="cg-panel__cabeza"><div class="cg-panel__asa"></div>
        <h2 class="cg-panel__titulo">${l ? 'Editar mi lugar' : 'Nuevo lugar de interés'}</h2>
        <p class="cg-panel__sub">Solo tú lo ves. Puedes arrastrar el marcador amarillo para ajustar el punto.</p></header>
      <div class="cg-form__cuerpo">
        <label class="cg-form__campo"><span>Nombre</span>
          <input name="nombre" maxlength="80" required placeholder="Ej. Mi hotel, mirador secreto…" value="${esc(l ? l.nombre : '')}" data-foco/></label>
        <fieldset class="cg-form__tipos"><legend>Icono <small data-tipo-nombre>${esc((tipos.find((t) => t.clave === actual) || {}).nombre || '')}</small></legend>
          <div class="cg-form__iconos">
          ${tipos.map((t) => `<label class="cg-form__icono" title="${esc(t.nombre)}"><input type="radio" name="tipo" value="${esc(t.clave)}" data-nombre="${esc(t.nombre)}" ${t.clave === actual ? 'checked' : ''}/>
            <span><span class="material-symbols-outlined cg-lleno">${esc(t.simbolo)}</span><small>${esc(t.nombre)}</small></span></label>`).join('')}
          </div>
        </fieldset>
        <fieldset class="cg-form__puntos"><legend>Puntuación de referencia (opcional)</legend>
          <div class="cg-form__estrellas" data-puntos="${puntos}" role="radiogroup" aria-label="Puntuación de 1 a 5 estrellas">
            ${[1, 2, 3, 4, 5].map((n) => `<button type="button" role="radio" data-estrella="${n}" aria-label="${n} estrella${n > 1 ? 's' : ''}" aria-checked="${n === puntos}">★</button>`).join('')}
            <span class="cg-form__puntos-txt" data-puntos-txt>${puntos ? `${puntos}/5` : 'Sin puntuar'}</span>
          </div>
        </fieldset>
        <div class="cg-form__foto">
          <span class="cg-form__foto-t">Foto (opcional)</span>
          <div class="cg-form__foto-caja" data-foto-caja>${fotoActual ? `<img src="${esc(fotoActual)}" alt="Foto actual">` : '<span class="material-symbols-outlined">add_a_photo</span>'}</div>
          <div class="cg-form__foto-btns">
            <label class="cg-form__gps cg-form__subir"><input type="file" accept="image/*" data-foto-input hidden/>${fotoActual ? 'Cambiar foto' : 'Subir foto'}</label>
            <button type="button" class="cg-form__quitar" data-foto-quitar ${fotoActual ? '' : 'hidden'}>Quitar</button>
          </div>
        </div>
        <label class="cg-form__campo"><span>Nota (opcional)</span>
          <textarea name="nota" maxlength="300" rows="3" placeholder="¿Qué hay aquí? ¿Cuándo ir?">${esc(nota)}</textarea></label>
        <p class="cg-form__coords"><span class="material-symbols-outlined">pin_drop</span><span data-coords>${punto.lat.toFixed(5)}, ${punto.lon.toFixed(5)}</span>
          ${yoEnPuno() ? '<button type="button" class="cg-form__gps" data-gps>Usar mi ubicación</button>' : ''}</p>
        <p class="cg-form__error" data-error hidden></p>
        <button type="submit" class="cg-boton cg-boton--oro"><span class="material-symbols-outlined">save</span>${l ? 'Guardar cambios' : 'Guardar lugar'}</button>
        <button type="button" class="cg-boton" data-cancelar>Cancelar</button>
      </div></form>`);
    const f = $('#cg-form-marcador');
    // icono elegido: muestra su nombre
    f.querySelectorAll('input[name="tipo"]').forEach((r) => r.addEventListener('change', () => { $('[data-tipo-nombre]', f).textContent = r.dataset.nombre; }));
    // estrellas: tocar la misma otra vez la quita
    const caja = $('.cg-form__estrellas', f);
    const pintarEstrellas = () => {
      const n = Number(caja.dataset.puntos);
      caja.querySelectorAll('[data-estrella]').forEach((b) => { const on = Number(b.dataset.estrella) <= n; b.classList.toggle('is-on', on); b.setAttribute('aria-checked', String(Number(b.dataset.estrella) === n)); });
      $('[data-puntos-txt]', f).textContent = n ? `${n}/5` : 'Sin puntuar';
    };
    caja.querySelectorAll('[data-estrella]').forEach((b) => b.addEventListener('click', () => {
      caja.dataset.puntos = caja.dataset.puntos === b.dataset.estrella ? '0' : b.dataset.estrella;
      pintarEstrellas();
    }));
    pintarEstrellas();
    // foto: se reduce en el navegador (max 1280 px, JPEG) antes de enviarla
    let fotoNueva = null, quitarFoto = false;
    $('[data-foto-input]', f).addEventListener('change', async (ev) => {
      const archivo = ev.target.files && ev.target.files[0];
      if (!archivo) return;
      if (!archivo.type.startsWith('image/')) { aviso('Elige un archivo de imagen.'); return; }
      try {
        fotoNueva = await reducirFoto(archivo);
        quitarFoto = false;
        $('[data-foto-caja]', f).innerHTML = `<img src="${fotoNueva}" alt="Vista previa">`;
        $('[data-foto-quitar]', f).hidden = false;
      } catch (e) { aviso('No se pudo leer esa imagen. Prueba con otra.'); }
    });
    $('[data-foto-quitar]', f).addEventListener('click', () => {
      fotoNueva = null; quitarFoto = true;
      $('[data-foto-caja]', f).innerHTML = '<span class="material-symbols-outlined">add_a_photo</span>';
      $('[data-foto-quitar]', f).hidden = true;
      $('[data-foto-input]', f).value = '';
    });
    const gps = $('[data-gps]', f);
    if (gps) gps.addEventListener('click', () => {
      f.dataset.lat = estado.yo.lat; f.dataset.lon = estado.yo.lon;
      $('[data-coords]', f).textContent = `${estado.yo.lat.toFixed(5)}, ${estado.yo.lon.toFixed(5)}`;
      ponerMarcaNueva(estado.yo.lat, estado.yo.lon);
    });
    const salir = () => {
      cerrarPanel(panelFicha);
      if (marcaNueva) { marcaNueva.remove(); marcaNueva = null; }
      if (l && pines[l.id]) pines[l.id].getElement().style.visibility = '';
    };
    $('[data-cancelar]', f).addEventListener('click', salir);
    f.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const datos = {
        nombre: f.nombre.value, nota: f.nota.value,
        tipo: (f.querySelector('input[name="tipo"]:checked') || {}).value || 'otro',
        lat: Number(f.dataset.lat), lon: Number(f.dataset.lon),
        puntuacion: Number(caja.dataset.puntos) || null,
      };
      if (fotoNueva) datos.foto = fotoNueva;
      else if (quitarFoto) datos.quitar_foto = true;
      const guardarBtn = f.querySelector('button[type="submit"]');
      guardarBtn.disabled = true;
      const err = $('[data-error]', f);
      if (!datos.nombre.trim()) { err.textContent = 'Ponle un nombre a tu lugar.'; err.hidden = false; return; }
      try {
        const url = l ? `${CFG.urls.marcadores}/${l.marcador}` : CFG.urls.marcadores;
        const r = await fetch(url, {
          method: l ? 'PUT' : 'POST', credentials: 'same-origin',
          headers: { Accept: 'application/json', 'Content-Type': 'application/json' }, body: JSON.stringify(datos),
        });
        if (r.status === 401) { salir(); pedirLogin('Tu sesión terminó. Inicia sesión otra vez.'); return; }
        const d = await r.json();
        if (!d.ok) { err.textContent = d.error || 'No se pudo guardar.'; err.hidden = false; guardarBtn.disabled = false; return; }
        salir();
        ponerLugar(d.lugar);
        aviso(l ? 'Cambios guardados.' : '¡Listo! Tu lugar quedó en el mapa.');
        setTimeout(() => seleccionar(d.lugar.id), 150);
      } catch (e) {
        err.textContent = 'Sin conexión. Inténtalo de nuevo.'; err.hidden = false;
        guardarBtn.disabled = false;
      }
    });
  }

  // reduce la foto (lado mayor 1280 px) y la convierte a JPEG para que suba rapido
  function reducirFoto(archivo) {
    return new Promise((res, rej) => {
      const url = URL.createObjectURL(archivo);
      const img = new Image();
      img.onload = () => {
        const max = 1280, k = Math.min(1, max / Math.max(img.width, img.height));
        const c = document.createElement('canvas');
        c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
        c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        res(c.toDataURL('image/jpeg', 0.82));
      };
      img.onerror = () => { URL.revokeObjectURL(url); rej(new Error('imagen')); };
      img.src = url;
    });
  }

  // agrega o reemplaza un lugar en el estado y redibuja sus marcadores
  function ponerLugar(l) {
    const i = estado.lugares.findIndex((x) => x.id === l.id);
    if (i >= 0) estado.lugares[i] = l; else estado.lugares.push(l);
    estado.porId[l.id] = l;
    quitarPin(l.id);
    refrescarFuente();
    renderChips();
  }
  function quitarPin(id) {
    if (pines[id]) { pines[id].remove(); delete pines[id]; delete enPantalla[id]; }
  }
  async function borrarMarcador(l, boton) {
    if (!boton.dataset.confirmar) {               // primer toque: pide confirmacion
      boton.dataset.confirmar = '1';
      boton.classList.add('is-peligro');
      $('[data-borrar-txt]', boton).textContent = '¿Seguro?';
      setTimeout(() => { if (boton.isConnected) { delete boton.dataset.confirmar; boton.classList.remove('is-peligro'); $('[data-borrar-txt]', boton).textContent = 'Borrar'; } }, 4000);
      return;
    }
    try {
      const r = await fetch(`${CFG.urls.marcadores}/${l.marcador}`, { method: 'DELETE', credentials: 'same-origin', headers: { Accept: 'application/json' } });
      const d = await r.json();
      if (!d.ok) throw new Error(d.error);
    } catch (e) { aviso('No se pudo borrar. Inténtalo de nuevo.'); return; }
    cerrarPanel(panelFicha);
    deseleccionar();
    estado.lugares = estado.lugares.filter((x) => x.id !== l.id);
    delete estado.porId[l.id];
    quitarPin(l.id);
    refrescarFuente();
    renderChips();
    aviso('Lugar borrado.');
  }
  function verMisLugares() {
    if (!estado.usuario) { pedirLogin('Inicia sesión para ver y agregar tus propios lugares.'); return; }
    const mios = estado.lugares.filter((l) => l.tipo === 'mio');
    if (!mios.length) {
      aviso('Aún no tienes lugares. Toca "+" y luego el mapa para agregar uno.', 5000, { texto: 'Agregar', fn: () => iniciarAgregar() });
      return;
    }
    estado.filtro = new Set(['mio']);
    aplicarFiltro();
  }

  // ─────────────────────────────────────────────────────────
  // CAMARA 3D: vista 360, recorrido aereo y relieve
  // ─────────────────────────────────────────────────────────
  function detenerCamara() {
    if (!animCamara) return;
    animCamara.activo = false;
    cancelAnimationFrame(animCamara.raf);
    animCamara = null;
    document.body.classList.remove('cg-cine');
  }
  function vista360(l) {
    detenerCamara();
    if (!esEscritorio()) cerrarPanel(panelFicha);
    const anim = animCamara = { activo: true, raf: 0 };
    map.flyTo({ center: [l.lon, l.lat], zoom: 16.2, pitch: 68, duration: 1800, essential: true });
    map.once('moveend', () => {
      if (!anim.activo) return;
      let t0 = null;
      const b0 = map.getBearing();
      const girar = (t) => {
        if (!anim.activo) return;
        if (t0 === null) t0 = t;
        map.rotateTo(b0 + ((t - t0) / 1000) * 14, { duration: 0 });   // 14 grados por segundo
        anim.raf = requestAnimationFrame(girar);
      };
      anim.raf = requestAnimationFrame(girar);
    });
    aviso('Vista 360°: toca el mapa para detenerla.', 3500);
  }
  async function recorridoAereo() {
    detenerCamara();
    deseleccionar();
    const pt = estado.paraTi.activo ? estado.lugares.filter((l) => paraTiDe(l.id)) : [];
    const ruta = (pt.length >= 3 ? pt : estado.lugares.filter((l) => l.tipo === 'principal')).slice(0, 8);
    if (!ruta.length) return;
    const anim = animCamara = { activo: true, raf: 0 };
    document.body.classList.add('cg-cine');
    aviso(`Recorrido aéreo por ${ruta.length} lugares${pt.length >= 3 ? ' para ti' : ' imperdibles'}. Toca el mapa para detenerlo.`, 5000);
    for (const [i, l] of ruta.entries()) {
      if (!anim.activo) return;
      map.flyTo({ center: [l.lon, l.lat], zoom: 14.8, pitch: 66, bearing: (i * 47) % 360 - 60, duration: 5200, curve: 1.6, essential: true });
      await new Promise((res) => map.once('moveend', res));
      if (!anim.activo) return;
      mostrarTarjeta(l);
      estado.sel = l.id; decorarTodos();
      // giro lento mientras se muestra el lugar
      const b0 = map.getBearing(), t0 = performance.now();
      await new Promise((res) => {
        const girar = (t) => {
          if (!anim.activo) { res(); return; }
          map.rotateTo(b0 + ((t - t0) / 1000) * 10, { duration: 0 });
          if (t - t0 < 3500) anim.raf = requestAnimationFrame(girar); else res();
        };
        anim.raf = requestAnimationFrame(girar);
      });
    }
    if (anim.activo) { detenerCamara(); aviso('Fin del recorrido. Toca un lugar para ver su ficha.'); }
  }
  function cambiarRelieve() {
    estado.relieve = estado.relieve > 2 ? 1.5 : 2.8;
    try { map.setTerrain({ source: 'cg-dem3d', exaggeration: estado.relieve }); } catch (e) { /* sin terreno */ }
    if (map.getPitch() < 30) map.easeTo({ pitch: 62, duration: 900 });
    aviso(estado.relieve > 2 ? 'Montañas resaltadas (relieve x2).' : 'Relieve normal.');
  }

  // ─────────────────────────────────────────────────────────
  // BRUJULA Y MODO NOCHE
  // ─────────────────────────────────────────────────────────
  function actualizarBrujula() {
    $('#cg-aguja').style.transform = `rotate(${-map.getBearing()}deg)`;
    $('#cg-modo3d').textContent = map.getPitch() > 5 ? '3D' : '2D';
  }
  function alPulsarBrujula() {
    if (Math.abs(map.getBearing()) > 1 || map.getPitch() > 5) map.easeTo({ bearing: 0, pitch: 0, duration: 800 });
    else map.easeTo({ pitch: 65, bearing: -20, duration: 900 });
  }
  const esHoraNoche = () => { const d = new Date(), h = d.getHours() + d.getMinutes() / 60; return h < 5.75 || h >= 18.25; };
  function aplicarNoche(modo, persistir = true) {
    estado.modoNoche = modo;
    estado.noche = modo === 'noche' || (modo === 'auto' && esHoraNoche());
    document.documentElement.dataset.noche = estado.noche ? '1' : '0';
    const b = $('#cg-noche');
    b.innerHTML = `<span class="material-symbols-outlined">${estado.noche ? 'light_mode' : 'dark_mode'}</span>`;
    b.setAttribute('aria-label', estado.noche ? 'Cambiar a modo día' : 'Cambiar a modo noche');
    if (persistir) guardar('cg-noche', modo);
    if (map && estado.listo) pintarMapa();
  }
  const alternarNoche = () => aplicarNoche(estado.noche ? 'dia' : 'noche');

  // ─────────────────────────────────────────────────────────
  // ARRANQUE
  // ─────────────────────────────────────────────────────────
  function webglDisponible() {
    try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch (e) { return false; }
  }

  function cargarDatos(d) {
    estado.lugares = d.lugares || [];
    estado.porId = Object.fromEntries(estado.lugares.map((l) => [l.id, l]));
    estado.equivalentes = d.equivalentes || {};
    estado.favoritos = new Set(d.favoritos || []);
    estado.usuario = d.usuario;
    estado.paraTi = d.para_ti && d.para_ti.activo ? d.para_ti : { activo: false };
    estado.tiposMarcador = d.tipos_marcador || [];
    renderChips();
    renderAvatar();
  }

  function intro() {
    estado.listo = true;
    pintarMapa();
    const ini = CFG.inicial || {};
    if (ini.modo === 'parati' && estado.paraTi.activo) { estado.filtro = 'parati'; aplicarFiltro({ encuadrar: false }); }
    const pedido = estado.equivalentes[ini.lugar] || ini.lugar;
    if (pedido && estado.porId[pedido]) { setTimeout(() => seleccionar(pedido), 250); return; }
    if (estado.filtro === 'parati') {          // vista general de todo lo recomendado y sus rutas
      const caja = new maplibregl.LngLatBounds();
      visibles().forEach((l) => caja.extend([l.lon, l.lat]));
      map.fitBounds(caja, { padding: { top: 190, bottom: 150, left: 60, right: 60 }, maxZoom: 13, pitch: 35, duration: 3200 });
      return;
    }
    if (yoEnPuno()) { volarAMi(); return; }
    // aterrizaje cinematografico: del lago Titicaca a las calles de Puno
    map.flyTo({ center: CENTRO_PUNO, zoom: 15.4, pitch: 55, bearing: -18, duration: 4200, curve: 1.7, essential: true });
  }

  async function iniciar() {
    aplicarNoche(leer('cg-noche') || 'auto', false);
    const splash = $('#cg-splash');
    let visto = false;
    try { visto = sessionStorage.getItem('cg-splash') === '1'; sessionStorage.setItem('cg-splash', '1'); } catch (e) { /* sin sesion */ }
    const minimo = espera(visto ? 300 : 1900);

    if (!webglDisponible() || !window.maplibregl) {
      $('#cg-splash-nota').innerHTML = `Tu navegador no puede mostrar el mapa 3D. <a href="${CFG.urls.explorar}" style="color:#ffd257">Ver la lista de lugares</a>`;
      return;
    }

    map = new maplibregl.Map({
      container: 'cg-mapa', style: ESTILO,
      center: [-69.95, -15.45], zoom: 6.8, pitch: 0, bearing: 0,
      minZoom: 5.5, maxZoom: 19, maxPitch: 70,
      maxBounds: [[-73.5, -19.5], [-66.5, -11.5]],
      attributionControl: false, fadeDuration: 200,
      pixelRatio: Math.min(window.devicePixelRatio || 1, 2),
      renderWorldCopies: false,
    });
    map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: 'CHASKI GO · UNA Puno' }), 'bottom-left');

    // si el estilo vectorial no llega (error o servidor caido), se usa el mapa raster de OpenStreetMap
    let estiloRecibido = false, enRespaldo = false;
    const usarRespaldo = () => {
      if (estiloRecibido || enRespaldo) return;
      enRespaldo = true;
      map.setStyle(ESTILO_RESPALDO);
    };
    map.once('styledata', () => { estiloRecibido = true; });
    map.on('error', (e) => { if (!estiloRecibido) { console.warn('CHASKI GO: estilo vectorial no disponible', e.error); usarRespaldo(); } });
    const respaldo = setTimeout(usarRespaldo, 15000);
    const mapaListo = new Promise((res) => map.once('load', () => { clearTimeout(respaldo); res(); }));

    localizar(false);
    try {
      const [datos] = await Promise.all([
        fetch(CFG.api, { headers: { Accept: 'application/json' }, credentials: 'same-origin' }).then((r) => {
          if (!r.ok) throw new Error(`HTTP ${r.status}`);
          return r.json();
        }),
        mapaListo,
      ]);
      map.resize();          // por si la pagina arranco oculta o con tamano 0
      cargarDatos(datos);
      prepararCapas();
      if (estado.yo && yoEnPuno()) dibujarYo();
    } catch (e) {
      console.error('CHASKI GO:', e);
      $('#cg-splash-nota').textContent = 'No pudimos cargar los lugares. Revisa tu conexión y recarga la página.';
      return;
    }
    await minimo;
    splash.classList.add('is-fuera');
    // creditos del mapa plegados en el boton (i): no tapan los controles en el celular
    document.querySelectorAll('.maplibregl-ctrl-attrib.maplibregl-compact-show').forEach((el) => {
      el.classList.remove('maplibregl-compact-show');
      el.removeAttribute('open');
    });
    actualizarBrujula();
    actualizarRadar();
    intro();
  }

  // ── Botones fijos ──
  $('#cg-logo').addEventListener('click', () => {
    deseleccionar();
    map && map.flyTo({ center: CENTRO_PUNO, zoom: 14.6, pitch: 50, bearing: -18, duration: 2200, essential: true });
  });
  $('#cg-btn-buscar').addEventListener('click', abrirBusqueda);
  $('#cg-brujula').addEventListener('click', () => map && alPulsarBrujula());
  $('#cg-ubicar').addEventListener('click', () => localizar(true));
  $('#cg-noche').addEventListener('click', alternarNoche);
  $('#cg-agregar').addEventListener('click', () => (estado.agregando ? cancelarAgregar() : iniciarAgregar()));
  $('#cg-avatar').addEventListener('click', abrirCuenta);
  $('#cg-chakana').addEventListener('click', abrirMenu);
  $('#cg-radar').addEventListener('click', () => map && abrirRadar());

  // el lienzo del mapa debe seguir el tamano de la ventana (rotar el celular, abrir en otra pestana)
  const ajustarTamano = () => { if (map) map.resize(); };
  window.addEventListener('resize', ajustarTamano);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) ajustarTamano(); });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (busqueda.classList.contains('is-on')) cerrarBusqueda();
      else if (panelCentro.classList.contains('is-on')) cerrarPanel(panelCentro);
      else if (panelFicha.classList.contains('is-on')) cerrarPanel(panelFicha);
      else if (estado.sel) deseleccionar();
    } else if (e.key === '/' && !busqueda.classList.contains('is-on') && !hayPanelAbierto() && document.activeElement === document.body) {
      e.preventDefault();
      abrirBusqueda();
    }
  });

  iniciar();
})();
