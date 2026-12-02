/* Sello de aseguradora en el visor (spec 003).
 *
 * Cada página sellada guarda su sello en un campo oculto del formulario (sello_<n>, sello_factura)
 * como JSON {x, y, valores}: x e y son la esquina superior izquierda, en fracción de la hoja tal
 * como se ve. El servidor lo valida y lo estampa en la copia que va al paquete (sellos.py).
 *
 * El sello en pantalla es el mismo HTML que la vista previa de la aseguradora (_sello.html), con
 * las proporciones del PDF: lo que se ve es lo que sale.
 *
 * visor.js avisa con «visor:pagina» qué página muestra; aquí se avisa con «sello:cambio» para que
 * recalcule los pendientes y guarde el borrador.
 */
(function () {
  "use strict";

  var form = document.getElementById("form-paquete");
  var definicion = document.querySelector("[data-sello-aseguradora]");
  var plantilla = document.getElementById("plantilla-sello");
  if (!form || !definicion || !plantilla) return;

  var sello = JSON.parse(definicion.value);
  var INICIO = { x: 0.08, y: 0.34 };   // zona de «Descripción» de la factura, como en las muestras
  var PASO = 0.01;
  var Modal = window.tabler && window.tabler.Modal;

  var conSello = {};
  document.querySelectorAll("#checklist [data-documento][data-lleva-sello]").forEach(function (d) {
    conSello[d.getAttribute("data-documento")] = {
      nombre: d.getAttribute("data-nombre"), factura: d.getAttribute("data-factura") === "1",
    };
  });

  // ------------------------------------------------------------------ datos en el formulario

  function campo(clave) { return form.querySelector('[data-sello-campo="' + clave + '"]'); }

  function leer(clave) {
    var entrada = campo(clave);
    if (!entrada || !entrada.value) return null;
    try { return JSON.parse(entrada.value); } catch (e) { return null; }
  }

  function guardar(clave, dato) {
    var entrada = campo(clave);
    if (!entrada) return;
    entrada.value = dato ? JSON.stringify(dato) : "";
    marcarMiniaturas();
    pintarBotonFactura();
    form.dispatchEvent(new Event("change"));
    document.dispatchEvent(new CustomEvent("sello:cambio"));
  }

  function nuevo() {
    return { x: INICIO.x, y: INICIO.y, valores: sello.campos.map(function () { return ""; }) };
  }

  function docsDePagina(n) {
    var entrada = form.querySelector('input.pagina-doc[name="doc_' + n + '"]');
    return entrada && entrada.value ? entrada.value.split(",") : [];
  }

  function incluida(n) {
    var casilla = form.querySelector('input.pagina-check[value="' + n + '"]');
    return !!(casilla && casilla.checked);
  }

  function llevaSello(n) {
    return docsDePagina(n).some(function (id) { return id in conSello; });
  }

  // ------------------------------------------------------------------ editor sobre una hoja

  // Un editor por hoja: la vista grande de las páginas y la de la factura adjunta.
  function crearEditor(hoja, panel) {
    var capa = document.createElement("div");
    capa.className = "sello-aseg-capa";
    capa.hidden = true;
    hoja.appendChild(capa);
    var elemento = null, clave = null, dato = null;
    var entradas = Array.prototype.slice.call(panel.querySelectorAll("[data-sello-entrada]"));
    var otros = Array.prototype.slice.call(panel.parentNode.querySelectorAll(".modal-checklist"))
      .filter(function (a) { return a !== panel; });

    function ajustarLetra(valor) {
      // Como en el PDF: un valor que no cabe se achica (de 11 a 6 pt); si aun así no cabe, «…».
      valor.style.fontSize = "";
      var tamano = 1.8;
      while (valor.scrollWidth > valor.clientWidth + 1 && tamano > 0.98) {
        tamano -= 0.08;
        valor.style.fontSize = tamano + "cqw";
      }
    }

    function limitar() {
      if (!elemento || !capa.clientWidth || !capa.clientHeight) return;
      dato.x = Math.min(Math.max(dato.x, 0), Math.max(0, 1 - elemento.offsetWidth / capa.clientWidth));
      dato.y = Math.min(Math.max(dato.y, 0), Math.max(0, 1 - elemento.offsetHeight / capa.clientHeight));
    }

    function pintar() {
      capa.hidden = !dato;
      if (!dato) return;
      if (!elemento) crearElemento();
      elemento.querySelectorAll("[data-sello-valor]").forEach(function (v) {
        v.textContent = dato.valores[parseInt(v.getAttribute("data-sello-valor"), 10)] || "";
        ajustarLetra(v);
      });
      limitar();
      elemento.style.left = (dato.x * 100) + "%";
      elemento.style.top = (dato.y * 100) + "%";
    }

    function crearElemento() {
      elemento = plantilla.content.firstElementChild.cloneNode(true);
      elemento.tabIndex = 0;
      elemento.setAttribute("role", "group");
      elemento.setAttribute("aria-label", "Sello: arrástralo o usa las flechas para moverlo; Enter para editar los datos");
      capa.appendChild(elemento);

      elemento.addEventListener("pointerdown", function (evento) {
        if (evento.button !== 0) return;
        evento.preventDefault();
        elemento.focus({ preventScroll: true });
        elemento.setPointerCapture(evento.pointerId);
        var hojaRect = capa.getBoundingClientRect();
        var selloRect = elemento.getBoundingClientRect();
        var dx = evento.clientX - selloRect.left, dy = evento.clientY - selloRect.top;
        elemento.classList.add("arrastrando");
        function mover(e) {
          dato.x = (e.clientX - hojaRect.left - dx) / hojaRect.width;
          dato.y = (e.clientY - hojaRect.top - dy) / hojaRect.height;
          pintar();
        }
        function soltar() {
          elemento.removeEventListener("pointermove", mover);
          elemento.removeEventListener("pointerup", soltar);
          elemento.removeEventListener("pointercancel", soltar);
          elemento.classList.remove("arrastrando");
          guardar(clave, dato);
          abrirPanel(false);
        }
        elemento.addEventListener("pointermove", mover);
        elemento.addEventListener("pointerup", soltar);
        elemento.addEventListener("pointercancel", soltar);
      });

      elemento.addEventListener("keydown", function (evento) {
        var paso = evento.shiftKey ? PASO * 5 : PASO;
        var movimientos = { ArrowLeft: [-paso, 0], ArrowRight: [paso, 0], ArrowUp: [0, -paso], ArrowDown: [0, paso] };
        if (evento.key in movimientos) {
          // Las flechas también cambian de página en la vista grande: aquí mueven el sello.
          evento.preventDefault();
          evento.stopPropagation();
          dato.x += movimientos[evento.key][0];
          dato.y += movimientos[evento.key][1];
          pintar();
          guardar(clave, dato);
        } else if (evento.key === "Enter") {
          evento.preventDefault();
          abrirPanel(true);
        }
      });
    }

    function abrirPanel(enfocar) {
      if (!dato) return;
      entradas.forEach(function (e, i) { e.value = dato.valores[i] || ""; });
      otros.forEach(function (a) { a.hidden = true; });
      panel.hidden = false;
      if (elemento) elemento.classList.add("editando");
      if (enfocar && entradas[0]) entradas[0].focus();
    }

    function cerrarPanel() {
      panel.hidden = true;
      otros.forEach(function (a) { a.hidden = false; });
      if (elemento) elemento.classList.remove("editando");
    }

    entradas.forEach(function (entrada, i) {
      entrada.addEventListener("input", function () {
        if (!dato) return;
        dato.valores[i] = entrada.value;
        pintar();
        guardar(clave, dato);
      });
    });
    // Escribir en el panel no debe disparar los atajos de la vista grande («A», flechas); Escape
    // sí sigue cerrando la ventana.
    panel.addEventListener("keydown", function (evento) {
      if (evento.key !== "Escape") evento.stopPropagation();
    });
    panel.querySelector("[data-sello-listo]").addEventListener("click", cerrarPanel);
    panel.querySelector("[data-sello-quitar]").addEventListener("click", function () {
      dato = null;
      guardar(clave, null);
      pintar();
      cerrarPanel();
    });
    // La imagen llega después del sello: hasta entonces la hoja no tiene tamaño para limitarlo.
    var imagen = hoja.querySelector("img");
    if (imagen) imagen.addEventListener("load", pintar);

    return {
      cargar: function (nuevaClave) {
        if (nuevaClave !== clave) cerrarPanel();
        clave = nuevaClave;
        dato = leer(clave);
        pintar();
      },
      poner: function () {
        if (!dato) { dato = nuevo(); guardar(clave, dato); }
        pintar();
        abrirPanel(true);
      },
      tiene: function () { return !!dato; },
      cerrar: cerrarPanel,
    };
  }

  // ------------------------------------------------------------------ páginas del expediente

  var hojaPagina = document.querySelector('[data-sello-hoja="pagina"]');
  var panelPagina = document.querySelector('[data-panel-sello="pagina"]');
  var poner = document.getElementById("modal-pagina-poner-sello");
  var editorPagina = hojaPagina && panelPagina ? crearEditor(hojaPagina, panelPagina) : null;
  var paginaActual = null;

  function pintarBotonPagina() {
    if (!poner || paginaActual === null) return;
    var puede = llevaSello(paginaActual);
    var tiene = editorPagina && editorPagina.tiene();
    poner.hidden = !puede && !tiene;
    poner.querySelector("[data-poner-sello-texto]").textContent = tiene ? "Editar sello" : "Poner sello";
  }

  if (editorPagina) {
    document.addEventListener("visor:pagina", function (evento) {
      paginaActual = evento.detail.pagina;
      editorPagina.cargar(String(paginaActual));
      pintarBotonPagina();
    });
    if (poner) poner.addEventListener("click", function () { editorPagina.poner(); pintarBotonPagina(); });
    document.addEventListener("sello:cambio", pintarBotonPagina);
    var modalPagina = document.getElementById("modal-pagina");
    if (modalPagina) modalPagina.addEventListener("hidden.bs.modal", function () { editorPagina.cerrar(); });
  }

  function marcarMiniaturas() {
    form.querySelectorAll('[data-sello-campo]:not([data-sello-campo="factura"])').forEach(function (entrada) {
      var tarjeta = entrada.closest(".pagina-expediente");
      if (!tarjeta) return;
      var pie = tarjeta.querySelector(".pagina-pie");
      var marca = pie.querySelector(".sello-aseg-marca");
      if (entrada.value && !marca) {
        marca = document.createElement("span");
        marca.className = "sello-aseg-marca";
        marca.title = "Esta página lleva el sello de la aseguradora";
        marca.innerHTML = '<i class="ti ti-rubber-stamp" aria-hidden="true"></i>';
        marca.appendChild(document.createTextNode("Sello"));
        pie.appendChild(marca);
      } else if (!entrada.value && marca) {
        marca.remove();
      }
    });
  }

  // Cancelar el armado quita también los sellos de las páginas.
  document.addEventListener("visor:cancelar", function () {
    form.querySelectorAll('[data-sello-campo]:not([data-sello-campo="factura"])').forEach(function (e) { e.value = ""; });
    if (editorPagina && paginaActual !== null) editorPagina.cargar(String(paginaActual));
    marcarMiniaturas();
    document.dispatchEvent(new CustomEvent("sello:cambio"));
  });

  // ------------------------------------------------------------------ factura adjunta

  var archivo = document.getElementById("factura");
  var bloqueFactura = document.querySelector("[data-sello-factura]");
  var abrirFactura = document.querySelector("[data-sello-factura-abrir]");
  var modalFactura = document.getElementById("modal-sello-factura");
  var editorFactura = null, vistaDe = null;

  function hayFactura() { return !!(archivo && archivo.files && archivo.files.length); }

  function pintarBotonFactura() {
    if (!bloqueFactura) return;
    bloqueFactura.hidden = !hayFactura();
    bloqueFactura.querySelector("[data-sello-factura-texto]").textContent =
      leer("factura") ? "Editar el sello de la factura" : "Poner sello a la factura";
  }

  if (abrirFactura && modalFactura && Modal) {
    var hojaFactura = modalFactura.querySelector('[data-sello-hoja="factura"]');
    var imagenFactura = hojaFactura.querySelector("img");
    var cargando = modalFactura.querySelector("[data-sello-factura-cargando]");
    var error = modalFactura.querySelector("[data-sello-factura-error]");
    editorFactura = crearEditor(hojaFactura, modalFactura.querySelector('[data-panel-sello="factura"]'));

    // La imagen de la factura se pide al servidor con el archivo elegido; no se guarda allá.
    function cargarVista() {
      var elegido = archivo.files[0];
      if (vistaDe === elegido) return Promise.resolve(true);
      cargando.classList.remove("d-none");
      error.hidden = true;
      hojaFactura.hidden = true;
      var datos = new FormData();
      datos.append("factura", elegido);
      datos.append("csrf_token", form.elements["csrf_token"].value);
      return fetch(abrirFactura.getAttribute("data-url"), { method: "POST", body: datos, credentials: "same-origin" })
        .then(function (r) {
          if (!r.ok) throw new Error(r.status === 422 ? "El archivo no es un PDF válido." : "No se pudo mostrar la factura.");
          return r.blob();
        })
        .then(function (blob) {
          // Como data:, no blob: la CSP del hub solo admite imágenes propias o data:.
          return new Promise(function (resolver, rechazar) {
            var lector = new FileReader();
            lector.onload = function () { resolver(lector.result); };
            lector.onerror = function () { rechazar(new Error("No se pudo mostrar la factura.")); };
            lector.readAsDataURL(blob);
          });
        })
        .then(function (url) {
          imagenFactura.src = url;
          vistaDe = elegido;
          hojaFactura.hidden = false;
          return true;
        })
        .catch(function (e) {
          error.textContent = e.message;
          error.hidden = false;
          return false;
        })
        .then(function (ok) { cargando.classList.add("d-none"); return ok; });
    }

    abrirFactura.addEventListener("click", function () {
      Modal.getOrCreateInstance(modalFactura).show();
      cargarVista().then(function (ok) {
        if (!ok) return;
        editorFactura.cargar("factura");
        editorFactura.poner();
      });
    });
    modalFactura.addEventListener("hidden.bs.modal", function () { editorFactura.cerrar(); });
    archivo.addEventListener("change", pintarBotonFactura);
  }

  // ------------------------------------------------------------------ pendientes al generar

  // visor.js los agrega al «¿Generar con pendientes?».
  window.selloAseg = {
    avisos: function () {
      var avisos = [];
      var selladas = {};
      form.querySelectorAll('[data-sello-campo]:not([data-sello-campo="factura"])').forEach(function (e) {
        if (e.value) selladas[e.getAttribute("data-sello-campo")] = true;
      });
      var facturaSellada = hayFactura() && !!leer("factura");
      Object.keys(conSello).forEach(function (id) {
        var paginas = [];
        form.querySelectorAll("input.pagina-check").forEach(function (c) {
          if (c.checked && docsDePagina(c.value).indexOf(id) !== -1) paginas.push(c.value);
        });
        var sellada = paginas.some(function (p) { return selladas[p]; }) || (conSello[id].factura && facturaSellada);
        if (paginas.length && !sellada) avisos.push("«" + conSello[id].nombre + "» no tiene sello.");
      });
      Object.keys(selladas).forEach(function (p) {
        if (!incluida(p) || !llevaSello(p)) {
          avisos.push("La página " + p + " tiene sello, pero no va en el paquete o su documento no lo lleva: no se pondrá.");
        }
      });
      return avisos;
    },
  };

  marcarMiniaturas();
  pintarBotonFactura();
  document.dispatchEvent(new CustomEvent("sello:cambio"));
})();
