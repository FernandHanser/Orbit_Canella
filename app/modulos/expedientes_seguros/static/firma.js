// Vista previa de «Mi firma»: el HTML viene de reglas.firma_html (el mismo que se envía) con cada
// dato marcado con data-firma; aquí solo se cambian los textos, para no repetir el diseño.
(function () {
  "use strict";
  var form = document.getElementById("form-firma");
  var vista = document.querySelector("[data-vista-firma]");
  if (!form || !vista) return;

  function valor(nombre) {
    var e = form.elements[nombre];
    return e ? e.value.trim() : "";
  }

  function marca(nombre) { return vista.querySelector('[data-firma="' + nombre + '"]'); }

  function enlaceTelefono(numero, extension) {
    var digitos = numero.replace(/\D/g, "");
    if (digitos.length === 8 && numero.charAt(0) !== "+") digitos = "502" + digitos;
    var destino = digitos ? "+" + digitos : "";
    return "tel:" + destino + (extension && destino ? "," + extension : "");
  }

  function poner(nombre, texto) {
    var e = marca(nombre);
    if (e) e.textContent = texto;
    return e;
  }

  function actualizar() {
    poner("nombre", valor("nombre"));
    poner("puesto", valor("puesto"));
    poner("direccion", valor("direccion"));

    var movil = valor("movil");
    var filaMovil = marca("fila-movil");
    var enlaceMovil = poner("movil", movil);
    if (enlaceMovil) enlaceMovil.setAttribute("href", enlaceTelefono(movil, ""));
    if (filaMovil) filaMovil.hidden = !movil;

    var pbx = valor("pbx"), extension = valor("extension");
    var telefono = poner("telefono", "PBX: " + pbx + (extension ? " ext. " + extension : ""));
    if (telefono) telefono.setAttribute("href", enlaceTelefono(pbx, extension));
    var filaTelefono = marca("fila-telefono");
    if (filaTelefono) filaTelefono.hidden = !pbx;

    var correo = poner("correo", valor("correo"));
    if (correo) correo.setAttribute("href", "mailto:" + valor("correo"));
  }

  form.addEventListener("input", actualizar);
})();
