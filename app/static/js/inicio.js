// Inicio: tinta que llena la tarjeta desde donde entra el puntero y tarjetas que se ordenan
// arrastrando su asa (o con las flechas del teclado sobre ella). El orden se guarda por usuario
// en el servidor (hub.orden) y el menú lateral lo sigue. Sin este archivo, el inicio funciona
// igual: solo no se puede reordenar.

const contenedor = document.querySelector("[data-tarjetas-orden]");
const aviso = document.querySelector("[data-tarjetas-aviso]");
const sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)");

document.querySelectorAll(".tarjeta-modulo").forEach((tarjeta) => {
  tarjeta.addEventListener("pointerenter", (e) => {
    const r = tarjeta.getBoundingClientRect();
    tarjeta.style.setProperty("--tinta-x", `${e.clientX - r.left}px`);
    tarjeta.style.setProperty("--tinta-y", `${e.clientY - r.top}px`);
  });
});

if (contenedor) {
  const csrf = document.body.getAttribute("data-csrf");
  const celdas = () => [...contenedor.querySelectorAll(".tarjeta-celda")];
  const ids = () => celdas().map((c) => c.dataset.modulo);
  const nombre = (celda) => celda.querySelector(".card-title").firstChild.textContent.trim();

  function anunciar(texto) {
    if (aviso) aviso.textContent = texto;
  }

  // FLIP: las otras tarjetas se deslizan a su nuevo lugar en vez de saltar. Así se ve qué se movió.
  function moverConAnimacion(cambio) {
    if (sinMovimiento.matches) { cambio(); return; }
    const antes = new Map(celdas().map((c) => [c, c.getBoundingClientRect()]));
    cambio();
    celdas().forEach((c) => {
      const a = antes.get(c), d = c.getBoundingClientRect();
      const dx = a.left - d.left, dy = a.top - d.top;
      if (!dx && !dy) return;
      c.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }],
        { duration: 180, easing: "ease-out" });
    });
  }

  function ordenarMenu(orden) {
    const items = orden.map((id) => document.querySelector(`[data-menu-modulo="${id}"]`)).filter(Boolean);
    if (items.length < 2) return;
    const lista = items[0].parentNode;
    // Lo que sigue al último módulo tal como está ahora en pantalla (la sección Administración):
    // tomarlo del orden nuevo daría un módulo que también se mueve.
    const enPantalla = lista.querySelectorAll(":scope > [data-menu-modulo]");
    const ancla = enPantalla[enPantalla.length - 1].nextElementSibling;
    items.forEach((li) => lista.insertBefore(li, ancla));
  }

  function guardar(original) {
    const orden = ids();
    if (orden.join() === original.join()) return;
    fetch(contenedor.dataset.tarjetasOrden, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ modulos: orden }),
    }).then((r) => {
      if (!r.ok) throw new Error(String(r.status));
      ordenarMenu(orden);
    }).catch(() => {
      // Vuelve a como estaba: lo que se ve debe ser lo que quedó guardado.
      moverConAnimacion(() => original.forEach((id) =>
        contenedor.appendChild(contenedor.querySelector(`[data-modulo="${id}"]`))));
      anunciar("No se pudo guardar el orden. Inténtalo de nuevo.");
    });
  }

  // Arrastrar con el puntero (mouse o dedo) desde el asa.
  let arrastre = null;
  contenedor.addEventListener("pointerdown", (e) => {
    const asa = e.target.closest("[data-tarjeta-asa]");
    if (!asa || e.button !== 0) return;
    e.preventDefault();
    const celda = asa.closest(".tarjeta-celda");
    arrastre = { asa, celda, original: ids() };
    asa.setPointerCapture(e.pointerId);
    celda.classList.add("arrastrando");
    contenedor.classList.add("ordenando");
  });
  // La celda bajo el puntero según su lugar en la cuadrícula (offset*), no según lo que se ve:
  // durante la animación las tarjetas van de paso y el orden rebotaría entre dos de ellas.
  function celdaEn(x, y) {
    const base = contenedor.getBoundingClientRect();
    const px = x - base.left + contenedor.offsetLeft, py = y - base.top + contenedor.offsetTop;
    return celdas().find((c) => px >= c.offsetLeft && px < c.offsetLeft + c.offsetWidth
      && py >= c.offsetTop && py < c.offsetTop + c.offsetHeight);
  }
  contenedor.addEventListener("pointermove", (e) => {
    if (!arrastre) return;
    const destino = celdaEn(e.clientX, e.clientY);
    if (!destino || destino === arrastre.celda) return;
    const lista = celdas();
    const antes = lista.indexOf(destino) < lista.indexOf(arrastre.celda);
    moverConAnimacion(() => contenedor.insertBefore(arrastre.celda, antes ? destino : destino.nextSibling));
  });
  function soltar() {
    if (!arrastre) return;
    arrastre.celda.classList.remove("arrastrando");
    contenedor.classList.remove("ordenando");
    const { celda, original } = arrastre;
    arrastre = null;
    anunciar(`${nombre(celda)}: posición ${celdas().indexOf(celda) + 1} de ${celdas().length}.`);
    guardar(original);
  }
  contenedor.addEventListener("pointerup", soltar);
  contenedor.addEventListener("pointercancel", soltar);

  // Teclado: con el foco en el asa, flechas mueven una posición; Inicio y Fin, a los extremos.
  contenedor.addEventListener("keydown", (e) => {
    const asa = e.target.closest("[data-tarjeta-asa]");
    if (!asa) return;
    const celda = asa.closest(".tarjeta-celda");
    const lista = celdas(), i = lista.indexOf(celda);
    const destino = { ArrowLeft: i - 1, ArrowUp: i - 1, ArrowRight: i + 1, ArrowDown: i + 1,
      Home: 0, End: lista.length - 1 }[e.key];
    if (destino === undefined) return;
    e.preventDefault();
    if (destino < 0 || destino >= lista.length || destino === i) return;
    const original = ids();
    moverConAnimacion(() => contenedor.insertBefore(celda, destino < i ? lista[destino] : lista[destino].nextSibling));
    asa.focus();
    anunciar(`${nombre(celda)}: posición ${destino + 1} de ${lista.length}.`);
    guardar(original);
  });
}
