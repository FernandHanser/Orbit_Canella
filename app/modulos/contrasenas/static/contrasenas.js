// Contraseñas de pago: un filtro marcado con data-enviar-al-cambiar se aplica al elegirlo, como en el
// panel del prototipo. Sin JavaScript el botón «Filtrar» sigue funcionando.
document.addEventListener("change", (evento) => {
  const campo = evento.target.closest("[data-enviar-al-cambiar]");
  if (campo && campo.form) campo.form.requestSubmit();
});
