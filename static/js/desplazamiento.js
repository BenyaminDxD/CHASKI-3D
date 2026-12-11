// ============================================================
// DESPLAZAMIENTO HORIZONTAL reutilizable
// Lo usan las filas de filtros (Explorar, Comida) y el carrusel del
// resultado. Agrega: flechas, rueda del mouse -> horizontal, arrastre
// con el mouse y degradados en los bordes cuando hay mas contenido.
// En el celular el deslizamiento con el dedo funciona solo.
// ============================================================

function activarDesplazamiento(pista, opciones = {}) {
  const fila = pista.closest('[data-fila]') || pista.parentElement;   // contenedor con flechas y degradados
  const anterior = opciones.anterior || fila.querySelector('[data-anterior]');
  const siguiente = opciones.siguiente || fila.querySelector('[data-siguiente]');
  const paso = opciones.paso || (() => pista.clientWidth * 0.7);      // cuanto avanza cada flecha
  const maximo = () => pista.scrollWidth - pista.clientWidth;
  let arrastrando = false, inicioX = 0, inicioScroll = 0, movido = false;

  function actualizar() {
    const m = maximo(), x = pista.scrollLeft;
    const hayIzq = x > 2, hayDer = x < m - 2;
    fila.classList.toggle('puede-izq', hayIzq);                       // muestra el degradado izquierdo
    fila.classList.toggle('puede-der', hayDer);                       // muestra el degradado derecho
    if (anterior) anterior.disabled = !hayIzq;
    if (siguiente) siguiente.disabled = !hayDer;
    if (opciones.alActualizar) {                                      // ej. barra de progreso del carrusel
      opciones.alActualizar(m > 0 ? x / m : 1, pista.clientWidth / pista.scrollWidth);
    }
  }

  function mover(direccion, circular = false) {
    if (circular && direccion > 0 && pista.scrollLeft >= maximo() - 2) {
      pista.scrollTo({ left: 0, behavior: 'smooth' });                // al final vuelve al inicio
    } else {
      pista.scrollBy({ left: direccion * paso(), behavior: 'smooth' });
    }
  }

  [[anterior, -1], [siguiente, 1]].forEach(([boton, dir]) => {
    if (boton) boton.addEventListener('click', () => {
      mover(dir);
      if (opciones.alUsar) opciones.alUsar();                         // ej. reinicia el avance automatico
    });
  });

  // Rueda vertical del mouse -> desplazamiento horizontal (en los bordes deja bajar la pagina)
  pista.addEventListener('wheel', (e) => {
    if (Math.abs(e.deltaY) <= Math.abs(e.deltaX) || maximo() <= 0) return;
    const enBorde = (e.deltaY < 0 && pista.scrollLeft <= 0) ||
                    (e.deltaY > 0 && pista.scrollLeft >= maximo() - 1);
    if (!enBorde) { e.preventDefault(); pista.scrollLeft += e.deltaY; }
  }, { passive: false });

  // Arrastrar con el mouse
  pista.addEventListener('mousedown', (e) => {
    if (maximo() <= 0) return;
    arrastrando = true; movido = false;
    inicioX = e.pageX; inicioScroll = pista.scrollLeft;
    pista.classList.add('arrastrando');
  });
  window.addEventListener('mousemove', (e) => {
    if (!arrastrando) return;
    const dx = e.pageX - inicioX;
    if (Math.abs(dx) > 5) movido = true;
    pista.scrollLeft = inicioScroll - dx;
  });
  window.addEventListener('mouseup', () => {
    if (!arrastrando) return;
    arrastrando = false;
    pista.classList.remove('arrastrando');
  });
  pista.addEventListener('click', (e) => {                            // no abrir un enlace al soltar un arrastre
    if (movido) { e.preventDefault(); e.stopPropagation(); movido = false; }
  }, true);
  pista.addEventListener('dragstart', (e) => e.preventDefault());     // evita "arrastrar el enlace"

  pista.addEventListener('scroll', actualizar, { passive: true });
  window.addEventListener('resize', actualizar);
  actualizar();
  return { mover, estaArrastrando: () => arrastrando };
}

// Toda fila marcada con data-desplazable se activa sola
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-desplazable]').forEach((pista) => {
    const activo = pista.querySelector('[aria-current="true"]');      // filtro elegido: que se vea
    if (activo) pista.scrollLeft = activo.offsetLeft - (pista.clientWidth - activo.offsetWidth) / 2;
    activarDesplazamiento(pista);
  });
});
