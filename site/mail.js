// Adresse erst beim Antippen zusammensetzen, damit sie nicht im Quelltext steht.
document.querySelectorAll(".mail").forEach(a => a.addEventListener("click", e => {
  e.preventDefault(); location.href = "mail" + "to:" + a.dataset.u + String.fromCharCode(64) + a.dataset.d;
}));
