// Comportamiento propio de la interfaz. Sin código en línea en las plantillas (CSP con nonce, plan §6).
document.addEventListener("htmx:responseError", function () {
  window.alert("No pudimos completar la acción. Recarga la página e inténtalo de nuevo.");
});
