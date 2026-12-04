// Contraseñas de pago: la navegación del panel del prototipo (spec 006) con las ventanas de Tabler.
//   [data-ver-archivos="<url json>"]   ojo de la lista: archivos del trámite, cada uno en otra pestaña
//   [data-ver-correo]                  ojo de una rechazada: qué mandó el correo y por qué se rechazó
//   [data-imprimir-todo="<url pdf>"]   imprime el paquete compaginado sin salir de la página
//   a[data-selector-hojas="<url json>"] selector de hojas (sin JavaScript, el enlace abre la pantalla Documentos)
//   [data-refrescar="<zona>"]          zonas de la lista que se actualizan solas
(function () {
  "use strict";
  var Modal = window.tabler && window.tabler.Modal;

  function abrirVentana(id) {
    var ventana = document.getElementById(id);
    if (ventana && Modal) Modal.getOrCreateInstance(ventana).show();
    return ventana;
  }

  function nodo(etiqueta, clase, texto) {
    var n = document.createElement(etiqueta);
    if (clase) n.className = clase;
    if (texto !== undefined && texto !== null) n.textContent = texto;
    return n;
  }

  function icono(nombre) {
    return nodo("i", "ti ti-" + nombre + " me-2");
  }

  function conParametros(url, extra) {
    return url + (url.indexOf("?") >= 0 ? "&" : "?") + extra;
  }

  // Carga el PDF en un marco invisible y abre el diálogo de impresión; si el navegador no lo permite, otra pestaña.
  function imprimirPdf(url, boton) {
    var contenido = boton ? boton.innerHTML : null;
    if (boton) {
      boton.disabled = true;
      boton.setAttribute("aria-busy", "true");
      boton.textContent = "Preparando…";
    }
    var previo = document.getElementById("marco-imprimir");
    if (previo) previo.remove();
    var marco = document.createElement("iframe");
    marco.id = "marco-imprimir";
    marco.title = "Impresión";
    marco.setAttribute("aria-hidden", "true");
    marco.style.cssText = "position:fixed;right:0;bottom:0;width:1px;height:1px;border:0;opacity:0;";
    marco.addEventListener("load", function () {
      setTimeout(function () {
        try {
          marco.contentWindow.focus();
          marco.contentWindow.print();
        } catch (error) {
          window.open(url, "_blank", "noopener");
        }
        if (boton) {
          boton.innerHTML = contenido;
          boton.removeAttribute("aria-busy");
          boton.disabled = false;
          if (selector.alCambiar) selector.alCambiar();
        }
      }, 400);
    });
    marco.src = url;
    document.body.appendChild(marco);
  }

  // ------------------------------------------------------------------ archivos del trámite y correo rechazado
  function cargarArchivos(lista, url) {
    lista.replaceChildren(nodo("div", "list-group-item text-secondary", "Cargando documentos…"));
    fetch(url, { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (datos) {
        lista.replaceChildren();
        if (datos.error || !datos.archivos.length) {
          lista.append(nodo("div", "list-group-item " + (datos.error ? "text-danger" : "text-secondary"),
                            datos.error || "La carpeta está vacía."));
          return;
        }
        datos.archivos.forEach(function (a) {
          var enlace = nodo("a", "list-group-item list-group-item-action d-flex align-items-center text-break");
          enlace.href = a.url;
          enlace.target = "_blank";
          enlace.rel = "noopener";
          enlace.append(icono(/\.pdf$/i.test(a.nombre) ? "file-type-pdf" : "file"), a.nombre);
          lista.append(enlace);
        });
      })
      .catch(function () {
        lista.replaceChildren(nodo("div", "list-group-item text-danger", "Error de conexión con el servidor."));
      });
  }

  function verCorreo(boton) {
    var d = boton.dataset;
    var ventana = document.getElementById("ventana-correo");
    ventana.querySelector(".modal-title").textContent = d.remitente || "";
    ventana.querySelector("[data-correo-asunto]").textContent = d.asunto || "";
    ventana.querySelector("[data-correo-oc]").textContent = d.oc ? "OC " + d.oc : "Sin orden de compra identificada";
    var facturas = ventana.querySelector("[data-correo-facturas]");
    facturas.textContent = d.facturas ? "Facturas: " + d.facturas : "";
    facturas.hidden = !d.facturas;
    var motivo = ventana.querySelector("[data-correo-motivo]");
    motivo.textContent = d.motivo || "";
    motivo.hidden = !d.motivo;
    var detalle = ventana.querySelector("[data-correo-detalle]");
    detalle.hidden = !d.detalle;
    if (d.detalle) detalle.querySelector("a").href = d.detalle;
    cargarArchivos(ventana.querySelector("[data-lista-archivos]"), d.verCorreo);
    abrirVentana("ventana-correo");
  }

  // ------------------------------------------------------------------ selector de hojas (como _selector_hojas.html)
  var selector = { fuente: null, compaginar: true, hojas: [], pdf: null, notas: {}, cargadoDe: null, visorN: null, lapiz: false };
  var vSelector = document.getElementById("ventana-selector");
  var vAmpliada = document.getElementById("ventana-ampliada");
  var NOTA_PT = 12, DPI_AMPLIADA = 130;   // igual que documentos.NOTA_PT y la miniatura grande

  function botonesHoja() { return vSelector ? Array.prototype.slice.call(vSelector.querySelectorAll(".hoja-boton")) : []; }
  function hojaN(n) { return vSelector.querySelector('.hoja-boton[data-n="' + n + '"]'); }
  function marcadas() { return botonesHoja().filter(function (b) { return b.getAttribute("aria-pressed") === "true"; }); }

  function grupoDe(h) {
    if (h.grupo) return { clave: "g:" + h.grupo, titulo: h.grupo, tipo: h.tipo };
    if (!selector.compaginar || h.tipo === "Contraseña") return { clave: "doc:" + h.documento, titulo: h.documento, tipo: h.tipo };
    if (h.oc) return { clave: "oc:" + h.oc, titulo: "Orden de compra " + h.oc, tipo: "Facturas + OC" };
    return { clave: "sin-oc", titulo: "Hojas sin OC identificada", tipo: "Sin OC" };
  }

  function pieDe(h) {
    var pagina = "Pág. " + h.pagina + (h.de > 1 ? " de " + h.de : "");
    if (h.grupo) return h.documento + " · " + pagina;
    if (!selector.compaginar || h.tipo === "Contraseña") return pagina;
    var doc = h.tipo === "Orden de compra" ? "OC" : h.tipo === "Factura" ? h.documento.replace(/^FAC-/i, "Fac. ").replace(/\.pdf$/i, "") : h.documento;
    return doc + " · " + pagina;
  }

  function actualizarConteo() {
    var n = marcadas().length;
    var conteo = vSelector.querySelector("[data-selector-conteo]");
    conteo.replaceChildren();
    if (n) conteo.append(nodo("strong", "", String(n)), " hoja" + (n === 1 ? "" : "s") + " seleccionada" + (n === 1 ? "" : "s"));
    else conteo.textContent = "Ninguna hoja seleccionada";
    vSelector.querySelector("[data-selector-imprimir]").disabled = !n;
    vSelector.querySelectorAll(".hojas-grupo").forEach(function (g) {
      var todas = Array.prototype.every.call(g.querySelectorAll(".hoja-boton"), function (b) { return b.getAttribute("aria-pressed") === "true"; });
      g.querySelector("[data-grupo-todas]").textContent = todas ? "Quitar documento" : "Seleccionar documento";
    });
    botonesHoja().forEach(function (b) {
      b.closest(".hoja-celda").classList.toggle("con-notas", !!(selector.notas[b.dataset.clave] || []).length);
    });
  }
  selector.alCambiar = function () { if (vSelector) actualizarConteo(); };

  function marcar(boton, valor) {
    boton.setAttribute("aria-pressed", String(valor === undefined ? boton.getAttribute("aria-pressed") !== "true" : valor));
  }

  function pintarHojas(seleccion) {
    var cuerpo = vSelector.querySelector("[data-selector-hojas]");
    cuerpo.replaceChildren();
    var grupos = [];
    selector.hojas.forEach(function (h) {
      var g = grupoDe(h);
      if (!grupos.length || grupos[grupos.length - 1].clave !== g.clave) grupos.push({ clave: g.clave, titulo: g.titulo, tipo: g.tipo, hojas: [] });
      grupos[grupos.length - 1].hojas.push(h);
    });
    grupos.forEach(function (g) {
      var seccion = nodo("section", "hojas-grupo");
      var cabeza = nodo("div", "d-flex flex-wrap align-items-center gap-2 mb-2");
      cabeza.append(nodo("span", "badge bg-azure-lt", g.tipo), nodo("strong", "text-break", g.titulo),
                    nodo("span", "text-secondary small", g.hojas.length + " hoja" + (g.hojas.length === 1 ? "" : "s")));
      var todas = nodo("button", "btn btn-sm btn-ghost-primary ms-auto", "Seleccionar documento");
      todas.type = "button";
      todas.setAttribute("data-grupo-todas", "");
      cabeza.append(todas);
      var rejilla = nodo("div", "hojas-rejilla");
      g.hojas.forEach(function (h) {
        var celda = nodo("div", "hoja-celda");
        var boton = nodo("button", "hoja-boton");
        boton.type = "button";
        boton.dataset.n = h.n;
        boton.dataset.clave = h.clave;
        boton.dataset.titulo = g.titulo + " · " + pieDe(h);
        boton.dataset.miniatura = h.miniatura;
        boton.setAttribute("aria-pressed", String(!seleccion || seleccion.indexOf(h.clave) >= 0));
        boton.setAttribute("aria-label", h.documento + ", página " + h.pagina + " de " + h.de);
        var imagen = nodo("img");
        imagen.src = h.miniatura;
        imagen.alt = "";
        imagen.loading = "lazy";
        var marca = nodo("span", "hoja-marca");
        marca.setAttribute("aria-hidden", "true");
        marca.append(nodo("i", "ti ti-check"));
        boton.append(imagen, marca, nodo("span", "hoja-pie", pieDe(h)));
        var ampliar = nodo("button", "btn btn-sm btn-icon hoja-ampliar");
        ampliar.type = "button";
        ampliar.title = "Ver en grande";
        ampliar.dataset.ampliar = h.n;
        ampliar.setAttribute("aria-label", "Ver en grande: " + h.documento + ", página " + h.pagina);
        ampliar.append(nodo("i", "ti ti-arrows-maximize"));
        celda.append(boton, ampliar);
        rejilla.append(celda);
      });
      seccion.append(cabeza, rejilla);
      cuerpo.append(seccion);
    });
    actualizarConteo();
  }

  function cargarHojas(seleccion) {
    var f = selector.fuente;
    var url = f.gerente ? f.url : conParametros(f.url, "compaginar=" + (selector.compaginar ? "1" : "0"));
    if (selector.cargadoDe !== f.url) selector.notas = {};
    selector.cargadoDe = f.url;
    selector.modo = selector.compaginar;
    var cuerpo = vSelector.querySelector("[data-selector-hojas]");
    var espera = nodo("div", "text-center text-secondary py-5");
    espera.append(nodo("div", "spinner-border text-primary mb-2"), nodo("div", "",
      f.gerente ? "Preparando el paquete del gerente (el reporte de STOD tarda unos segundos)…" : "Preparando las hojas…"));
    cuerpo.replaceChildren(espera);
    selector.hojas = [];
    actualizarConteo();
    fetch(url, { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(function (datos) {
        if (datos.error) throw new Error(datos.error);
        if (!datos.hojas.length) throw new Error("La carpeta de este registro no tiene documentos PDF para imprimir.");
        selector.hojas = datos.hojas;
        selector.pdf = datos.pdf;
        pintarHojas(seleccion);
      })
      .catch(function (error) {
        selector.cargadoDe = null;
        cuerpo.replaceChildren(nodo("div", "alert alert-warning", error.message || "No se pudieron leer los documentos."));
      });
  }

  function abrirSelector(enlace) {
    var gerente = enlace.hasAttribute("data-gerente");
    var anterior = selector.fuente && selector.fuente.url;
    selector.fuente = { url: enlace.dataset.selectorHojas, gerente: gerente };
    vSelector.querySelector(".modal-title").textContent = enlace.dataset.titulo || "Elegir páginas para imprimir";
    vSelector.querySelector("[data-selector-sub]").textContent = gerente
      ? "Reporte por gerente autorizador y luego, por contraseña: facturas, orden de compra y contraseña · quite las hojas que no quiera imprimir"
      : "Haga clic en cada hoja que quiera imprimir · contraseña, órdenes de compra y facturas";
    var interruptor = vSelector.querySelector("[data-selector-compaginar]");
    interruptor.hidden = gerente;
    abrirVentana("ventana-selector");
    if (gerente) {
      selector.compaginar = true;
      cargarHojas(null);   // siempre se vuelve a armar: pudo generarse otra contraseña
      return;
    }
    selector.compaginar = true;   // cada vez que se abre la ventana empieza compaginada (se puede apagar)
    interruptor.querySelector("input").checked = true;
    if (anterior === selector.fuente.url && selector.modo === true && selector.hojas.length) return;
    cargarHojas(null);
  }

  // ------------------------------------------------------------------ vista ampliada con el lápiz
  function claveVisor() { var b = hojaN(selector.visorN); return b && b.dataset.clave; }

  function ajustarNotas() {
    var imagen = vAmpliada.querySelector("[data-ampliada-imagen]");
    // Mientras la ventana se abre la imagen aún no tiene ancho: se vuelve a calcular al terminar de abrirse
    if (!imagen.naturalWidth || !imagen.clientWidth) return;
    var anchoPt = imagen.naturalWidth * 72 / DPI_AMPLIADA;
    vAmpliada.querySelector("[data-ampliada-hoja]").style.setProperty("--nota-px", (NOTA_PT * imagen.clientWidth / anchoPt) + "px");
  }

  function pintarNotas() {
    var hoja = vAmpliada.querySelector("[data-ampliada-hoja]");
    hoja.querySelectorAll(".nota-en-hoja").forEach(function (e) { e.remove(); });
    (selector.notas[claveVisor()] || []).forEach(function (nota, i) {
      var e = nodo("span", "nota-en-hoja", nota.texto);
      e.style.left = (nota.x * 100) + "%";
      e.style.top = (nota.y * 100) + "%";
      e.title = "Clic para corregir";
      e.dataset.nota = i;
      var quitar = nodo("button", "nota-quitar", "×");
      quitar.type = "button";
      quitar.dataset.quitarNota = i;
      quitar.setAttribute("aria-label", "Borrar «" + nota.texto + "»");
      e.append(quitar);
      hoja.append(e);
    });
    actualizarConteo();
  }

  function guardarNota(i, texto, x, y) {
    var clave = claveVisor();
    var lista = selector.notas[clave] = selector.notas[clave] || [];
    texto = texto.trim();
    if (i === null) { if (texto) lista.push({ x: x, y: y, texto: texto }); }
    else if (texto) lista[i].texto = texto;
    else lista.splice(i, 1);
    pintarNotas();
  }

  function editarNota(i, x, y) {
    var hoja = vAmpliada.querySelector("[data-ampliada-hoja]");
    var abierta = hoja.querySelector("input.nota-en-hoja");
    if (abierta) abierta.blur();
    var nota = i === null ? { x: x, y: y, texto: "" } : selector.notas[claveVisor()][i];
    if (i !== null) hoja.querySelectorAll("span.nota-en-hoja")[i].hidden = true;
    var caja = nodo("input", "nota-en-hoja");
    caja.maxLength = 80;
    caja.value = nota.texto;
    caja.placeholder = "Escriba…";
    caja.setAttribute("aria-label", "Texto para escribir en la hoja");
    caja.style.left = (nota.x * 100) + "%";
    caja.style.top = (nota.y * 100) + "%";
    var listo = false;
    function terminar(guardar, devolverFoco) {
      if (listo) return;
      listo = true;
      caja.remove();
      if (devolverFoco) vAmpliada.focus();   // sin esto el foco queda en la página y Esc y las flechas no responden
      if (guardar) guardarNota(i, caja.value, nota.x, nota.y);
      else pintarNotas();
    }
    caja.addEventListener("keydown", function (ev) {
      ev.stopPropagation();   // las flechas no cambian de hoja mientras se escribe
      if (ev.key === "Enter") { ev.preventDefault(); terminar(true, true); }
      if (ev.key === "Escape") { ev.preventDefault(); terminar(false, true); }   // no cierra la ventana
    });
    caja.addEventListener("blur", function () { terminar(true); });
    caja.addEventListener("click", function (ev) { ev.stopPropagation(); });
    hoja.append(caja);
    caja.focus();
  }

  function marcaVisor() {
    var b = hojaN(selector.visorN);
    var marcada = b && b.getAttribute("aria-pressed") === "true";
    var boton = vAmpliada.querySelector("[data-ampliada-marcar]");
    boton.setAttribute("aria-pressed", String(!!marcada));
    boton.className = "btn btn-sm " + (marcada ? "btn-primary" : "");
    boton.textContent = marcada ? "✓ Seleccionada para imprimir" : "Seleccionar para imprimir";
  }

  function mostrarHoja(n) {
    selector.visorN = n;
    var b = hojaN(n), lista = botonesHoja(), pos = lista.indexOf(b);
    var imagen = vAmpliada.querySelector("[data-ampliada-imagen]");
    var cargando = vAmpliada.querySelector("[data-ampliada-cargando]");
    var hoja = vAmpliada.querySelector("[data-ampliada-hoja]");
    vAmpliada.querySelector(".modal-title").textContent = b.dataset.titulo;
    vAmpliada.querySelector('[data-ampliada-mover="-1"]').disabled = pos <= 0;
    vAmpliada.querySelector('[data-ampliada-mover="1"]').disabled = pos >= lista.length - 1;
    cargando.textContent = "Cargando…";
    cargando.hidden = false;
    hoja.style.visibility = "hidden";
    imagen.onload = function () { cargando.hidden = true; hoja.style.visibility = "visible"; ajustarNotas(); };
    imagen.onerror = function () { cargando.textContent = "No se pudo cargar la hoja."; };
    imagen.src = conParametros(b.dataset.miniatura, "grande=1");
    imagen.alt = b.dataset.titulo;
    pintarNotas();
    marcaVisor();
  }

  function moverVisor(paso) {
    var lista = botonesHoja(), destino = lista[lista.indexOf(hojaN(selector.visorN)) + paso];
    if (destino) mostrarHoja(+destino.dataset.n);
  }

  function alternarLapiz(valor) {
    selector.lapiz = valor === undefined ? !selector.lapiz : valor;
    var boton = vAmpliada.querySelector("[data-ampliada-lapiz]");
    boton.setAttribute("aria-pressed", String(selector.lapiz));
    boton.classList.toggle("btn-primary", selector.lapiz);
    vAmpliada.querySelector("[data-ampliada-hoja]").classList.toggle("escribiendo", selector.lapiz);
  }

  if (vSelector && vAmpliada) {
    vSelector.addEventListener("click", function (ev) {
      var hoja = ev.target.closest(".hoja-boton");
      if (hoja) { marcar(hoja); actualizarConteo(); return; }
      var ampliar = ev.target.closest("[data-ampliar]");
      if (ampliar) { abrirVentana("ventana-ampliada"); mostrarHoja(+ampliar.dataset.ampliar); return; }
      var grupo = ev.target.closest("[data-grupo-todas]");
      if (grupo) {
        var del = grupo.closest(".hojas-grupo").querySelectorAll(".hoja-boton");
        var poner = Array.prototype.some.call(del, function (b) { return b.getAttribute("aria-pressed") !== "true"; });
        del.forEach(function (b) { marcar(b, poner); });
        actualizarConteo();
        return;
      }
      var todas = ev.target.closest("[data-selector-todas]");
      if (todas) { botonesHoja().forEach(function (b) { marcar(b, todas.dataset.selectorTodas === "1"); }); actualizarConteo(); return; }
      var imprimir = ev.target.closest("[data-selector-imprimir]");
      if (imprimir && selector.pdf) {
        var notas = {};
        marcadas().forEach(function (b) {
          var lista = selector.notas[b.dataset.clave];
          if (lista && lista.length) notas[b.dataset.n] = lista.map(function (a) { return [+a.x.toFixed(4), +a.y.toFixed(4), a.texto]; });
        });
        var extra = "paginas=" + marcadas().map(function (b) { return b.dataset.n; }).join(",");
        if (Object.keys(notas).length) extra += "&notas=" + encodeURIComponent(JSON.stringify(notas));
        imprimirPdf(conParametros(selector.pdf, extra + "&t=" + Date.now()), imprimir);
      }
    });
    vSelector.querySelector("[data-selector-compaginar] input").addEventListener("change", function (ev) {
      var seleccion = marcadas().map(function (b) { return b.dataset.clave; });
      selector.compaginar = ev.target.checked;
      cargarHojas(seleccion);
    });

    vAmpliada.addEventListener("click", function (ev) {
      var mover = ev.target.closest("[data-ampliada-mover]");
      if (mover) { moverVisor(+mover.dataset.ampliadaMover); return; }
      if (ev.target.closest("[data-ampliada-lapiz]")) { alternarLapiz(); return; }
      if (ev.target.closest("[data-ampliada-marcar]")) { marcar(hojaN(selector.visorN)); marcaVisor(); actualizarConteo(); return; }
      var quitar = ev.target.closest("[data-quitar-nota]");
      if (quitar) { ev.stopPropagation(); guardarNota(+quitar.dataset.quitarNota, ""); return; }
      var nota = ev.target.closest("span.nota-en-hoja");
      if (nota) { editarNota(+nota.dataset.nota); return; }
      var imagen = ev.target.closest("[data-ampliada-imagen]");
      if (imagen && selector.lapiz && imagen.naturalWidth) {
        var caja = imagen.getBoundingClientRect();
        editarNota(null, (ev.clientX - caja.left) / caja.width, (ev.clientY - caja.top) / caja.height);
      }
    });
    vAmpliada.addEventListener("keydown", function (ev) {
      if (ev.target.matches("input")) return;
      if (ev.key === "ArrowLeft") { ev.preventDefault(); moverVisor(-1); }
      if (ev.key === "ArrowRight") { ev.preventDefault(); moverVisor(1); }
    });
    // Al abrirse sobre el selector, la trampa de foco del selector se lleva el foco antes de soltarlo (Bootstrap): se
    // devuelve a la vista ampliada para que Esc y las flechas actúen sobre ella.
    vAmpliada.addEventListener("shown.bs.modal", function () {
      ajustarNotas();
      if (!vAmpliada.contains(document.activeElement)) vAmpliada.focus();
    });
    vAmpliada.addEventListener("hidden.bs.modal", function () { alternarLapiz(false); });
    window.addEventListener("resize", ajustarNotas);
  }

  // ------------------------------------------------------------------ clics de la lista y del detalle
  document.addEventListener("click", function (ev) {
    if (ev.button !== 0) return;
    var archivos = ev.target.closest("[data-ver-archivos]");
    if (archivos) {
      var ventana = document.getElementById("ventana-archivos");
      ventana.querySelector(".modal-title").textContent = archivos.dataset.titulo || "Archivos guardados";
      cargarArchivos(ventana.querySelector("[data-lista-archivos]"), archivos.dataset.verArchivos);
      abrirVentana("ventana-archivos");
      return;
    }
    var correo = ev.target.closest("[data-ver-correo]");
    if (correo) { verCorreo(correo); return; }
    var todo = ev.target.closest("[data-imprimir-todo]");
    if (todo) { imprimirPdf(conParametros(todo.dataset.imprimirTodo, "t=" + Date.now()), todo); return; }
    var sinTeclas = !ev.ctrlKey && !ev.metaKey && !ev.shiftKey;
    var enlace = ev.target.closest("a[data-selector-hojas]");
    if (enlace && vSelector && Modal && sinTeclas) {
      ev.preventDefault();
      abrirSelector(enlace);
      return;
    }
    var detalle = ev.target.closest("a[data-cargando-pagina]:not([data-cargando])");
    if (detalle && sinTeclas && window.hub && window.hub.pantallaCarga) window.hub.pantallaCarga(detalle);
  });

  // La fila que abre el detalle muestra la pantalla de espera (el detalle consulta STOD y SAP), y Enter también la abre.
  var INTERACTIVOS = "a, button, input, select, textarea, label, summary, details, [data-bs-toggle]";
  function abrirFila(ev) {
    var fila = ev.target.closest("tr[data-fila-enlace]");
    if (!fila || ev.target.closest(INTERACTIVOS)) return;
    if (ev.type === "keydown") {
      if (ev.key !== "Enter" || ev.target !== fila) return;
      window.location.href = fila.dataset.filaEnlace;
    } else if (ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || String(window.getSelection())) {
      return;
    }
    if (window.hub && window.hub.pantallaCarga) window.hub.pantallaCarga(fila);
  }
  document.addEventListener("click", abrirFila);
  document.addEventListener("keydown", abrirFila);
  // Al volver con «Atrás» el navegador puede restaurar la página con la pantalla de espera puesta
  window.addEventListener("pageshow", function (ev) {
    if (ev.persisted) document.querySelectorAll(".pantalla-carga").forEach(function (n) { n.remove(); });
  });

  // ------------------------------------------------------------------ detalle: visor y contraseña en una ventana
  document.querySelectorAll("[data-visor-documentos]").forEach(function (lista) {
    var marco = document.getElementById(lista.getAttribute("aria-controls"));
    lista.addEventListener("change", function () { marco.src = lista.value; });
  });
  var ventanaPdf = document.getElementById("ventana-contrasena");
  if (ventanaPdf) {
    // El PDF se asigna con la ventana ya visible: si el visor del navegador arranca sin tamaño, queda en blanco.
    ventanaPdf.addEventListener("shown.bs.modal", function () {
      var marco = ventanaPdf.querySelector("iframe");
      if (!marco.getAttribute("src")) marco.src = marco.dataset.src;
    });
  }

  // ------------------------------------------------------------------ la lista se actualiza sola
  // Cada consulta renueva la sesión: se deja de actualizar tras 5 minutos sin tocar la pantalla para que la sesión
  // pueda vencer por inactividad como en el resto del hub.
  var zonas = document.querySelectorAll("[data-refrescar]");
  var ultimaActividad = Date.now();
  ["pointerdown", "keydown", "wheel", "touchstart", "mousemove"].forEach(function (tipo) {
    document.addEventListener(tipo, function () { ultimaActividad = Date.now(); }, { passive: true });
  });
  if (zonas.length) {
    setInterval(function () {
      if (document.hidden || Date.now() - ultimaActividad > 5 * 60 * 1000) return;
      if (document.querySelector(".modal.show, .pantalla-carga")) return;
      var activo = document.activeElement;
      if (activo && activo.closest && activo.closest("form")) return;
      fetch(window.location.href, { headers: { "X-Contrasenas-Refresco": "1" } })
        .then(function (r) { return r.ok && !r.redirected ? r.text() : null; })
        .then(function (html) {
          if (!html) return;
          var nuevo = new DOMParser().parseFromString(html, "text/html");
          zonas.forEach(function (zona) {
            var reemplazo = nuevo.querySelector('[data-refrescar="' + zona.dataset.refrescar + '"]');
            if (reemplazo && reemplazo.innerHTML !== zona.innerHTML) zona.innerHTML = reemplazo.innerHTML;
          });
        })
        .catch(function () {});
    }, 3000);
  }
})();
