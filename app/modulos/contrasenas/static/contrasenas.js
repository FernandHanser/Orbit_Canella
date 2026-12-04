// Contraseñas de pago: un filtro marcado con data-enviar-al-cambiar se aplica al elegirlo, como en el
// panel del prototipo. Sin JavaScript el botón «Filtrar» sigue funcionando.
document.addEventListener("change", (evento) => {
  const campo = evento.target.closest("[data-enviar-al-cambiar]");
  if (campo && campo.form) campo.form.requestSubmit();
});

// Paquete de impresión (documentos.html): elegir hojas, verlas en grande, escribir notas con el lápiz e imprimir.
// Las notas viven solo en esta página: viajan en el enlace del PDF y no se guardan (como en el prototipo).
const paquete = document.querySelector("[data-paquete]");
if (paquete) {
  const notas = {};   // número de hoja → [[x, y, texto]] con x, y de 0 a 1 sobre la hoja
  const casillas = () => [...paquete.querySelectorAll("[data-hoja-elegida]")];
  const modal = document.getElementById("modal-hoja");
  const lienzo = modal.querySelector("[data-lienzo-hoja]");
  const imagen = modal.querySelector("[data-imagen-hoja]");
  const campo = modal.querySelector("#nota-texto");
  let actual = null;

  const resumen = () => paquete.querySelectorAll("[data-notas-de]").forEach((d) => {
    const n = (notas[d.dataset.notasDe] || []).length;
    d.textContent = n ? `✎ ${n} nota${n > 1 ? "s" : ""}` : "";
  });

  // El tamaño de la nota en pantalla es el que tendrá impresa: puntos de la hoja escalados al ancho de la imagen.
  const pintar = () => {
    lienzo.querySelectorAll(".nota-hoja").forEach((n) => n.remove());
    const puntosPorPixel = imagen.naturalWidth ? (imagen.naturalWidth * 72 / 130) / imagen.clientWidth : 1;
    for (const [x, y, texto] of notas[actual] || []) {
      const nota = document.createElement("span");
      nota.className = "nota-hoja position-absolute fw-bold text-nowrap";
      nota.textContent = texto;
      Object.assign(nota.style, { left: `${x * 100}%`, top: `${y * 100}%`, transform: "translateY(-50%)",
        color: "rgb(29, 63, 154)", fontSize: `${paquete.dataset.notaPt / puntosPorPixel}px`, pointerEvents: "none" });
      lienzo.append(nota);
    }
  };

  paquete.addEventListener("click", (evento) => {
    const marcar = evento.target.closest("[data-marcar-hojas]");
    if (marcar) casillas().forEach((c) => { c.checked = marcar.dataset.marcarHojas === "todas"; });
    if (!evento.target.closest("[data-imprimir-paquete]")) return;
    const elegidas = casillas().filter((c) => c.checked).map((c) => c.value);
    if (!elegidas.length) {
      casillas()[0]?.focus();
      return;
    }
    const url = new URL(paquete.dataset.pdf, window.location.href);
    url.searchParams.set("paginas", elegidas.join(","));
    url.searchParams.set("compaginar", paquete.dataset.compaginar);
    const conNotas = Object.fromEntries(Object.entries(notas).filter(([n, l]) => l.length && elegidas.includes(n)));
    if (Object.keys(conNotas).length) url.searchParams.set("notas", JSON.stringify(conNotas));
    window.open(url, "_blank", "noopener");
  });

  modal.addEventListener("show.bs.modal", (evento) => {
    actual = evento.relatedTarget.dataset.hojaN;
    modal.querySelector("#modal-hoja-titulo").textContent = `Hoja ${actual}`;
    imagen.alt = `Hoja ${actual} ampliada`;
    imagen.src = evento.relatedTarget.dataset.hojaGrande;
    pintar();
  });
  imagen.addEventListener("load", pintar);
  window.addEventListener("resize", pintar);

  lienzo.addEventListener("click", (evento) => {
    const texto = campo.value.trim();
    if (!texto) {
      campo.focus();
      return;
    }
    const caja = imagen.getBoundingClientRect();
    const x = Math.min(Math.max((evento.clientX - caja.left) / caja.width, 0), 1);
    const y = Math.min(Math.max((evento.clientY - caja.top) / caja.height, 0), 1);
    (notas[actual] ||= []).push([+x.toFixed(4), +y.toFixed(4), texto]);
    pintar();
    resumen();
  });
  modal.querySelector("[data-borrar-notas]").addEventListener("click", () => {
    delete notas[actual];
    pintar();
    resumen();
  });
}


// Validación del detalle: el botón pulsado decide la acción. Va en un campo oculto porque el modal de confirmación
// del hub vuelve a enviar el formulario sin el botón.
document.querySelectorAll("[data-accion]").forEach((boton) => boton.addEventListener("click", () => {
  const campo = boton.form && boton.form.querySelector("input[name=accion]");
  if (campo) campo.value = boton.dataset.accion;
}));

// Autorizadores: el buscador filtra los gerentes mientras se escribe y despliega los que coinciden; al borrarlo
// se vuelven a plegar. Sin JavaScript, el botón «Buscar» filtra en el servidor.
const filtroGerentes = document.querySelector("[data-filtro-gerentes]");
if (filtroGerentes) {
  const sinTildes = (texto) => texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
  const tarjetas = [...document.querySelectorAll("details[data-gerente]")];
  const conteo = document.querySelector("[data-conteo-gerentes]");
  const vacio = document.querySelector("[data-sin-resultados]");
  const textoInicial = conteo.textContent;
  filtroGerentes.addEventListener("input", () => {
    const buscado = sinTildes(filtroGerentes.value.trim().replace(/\s+/g, " "));
    let visibles = 0;
    for (const tarjeta of tarjetas) {
      const coincide = !buscado || sinTildes(tarjeta.dataset.gerente).includes(buscado);
      tarjeta.hidden = !coincide;
      tarjeta.open = Boolean(buscado) && coincide;
      visibles += coincide;
    }
    conteo.textContent = buscado ? `${visibles} de ${conteo.dataset.total} gerentes` : textoInicial;
    vacio.classList.toggle("d-none", visibles > 0 || !tarjetas.length);
  });
}
