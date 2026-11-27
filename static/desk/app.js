"use strict";

// Progressive enhancement only: every action works without JavaScript.
document.querySelectorAll("[data-character-counter]").forEach((field) => {
  const counter = document.getElementById(field.dataset.characterCounter);
  if (!counter) return;
  const update = () => {
    counter.textContent = field.value.length + " / " + field.maxLength;
  };
  field.addEventListener("input", update);
  update();
});

document.querySelectorAll("button[data-submit-label]").forEach((button) => {
  button.dataset.originalLabel = button.textContent;
  button.form?.addEventListener("submit", () => {
    button.disabled = true;
    button.textContent = button.dataset.submitLabel;
  });
});

window.addEventListener("pageshow", () => {
  document.querySelectorAll("button[data-submit-label]").forEach((button) => {
    button.disabled = false;
    button.textContent = button.dataset.originalLabel;
  });
});
