"use strict";

document.querySelectorAll("[data-password-toggle]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = document.getElementById(button.dataset.passwordToggle);
    const showing = input.type === "password";
    input.type = showing ? "text" : "password";
    button.setAttribute("aria-pressed", String(showing));
    const label = document.querySelector(`label[for="${input.id}"]`).textContent.toLowerCase();
    button.setAttribute("aria-label", `${showing ? "Ocultar" : "Mostrar"} ${label}`);
  });
});

document.querySelectorAll("[data-submit-form]").forEach((form) => {
  form.addEventListener("submit", () => {
    const button = form.querySelector("button[type=submit]");
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    button.dataset.originalText = button.textContent;
    button.textContent = button.dataset.loadingText;
  });
});

// Restaura botões quando o navegador recupera uma página pelo histórico.
window.addEventListener("pageshow", () => {
  document.querySelectorAll("[data-original-text]").forEach((button) => {
    button.textContent = button.dataset.originalText;
    button.disabled = false;
    button.removeAttribute("aria-busy");
  });
});
