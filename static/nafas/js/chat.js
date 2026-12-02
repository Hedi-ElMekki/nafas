/* Chat Galet : confort de saisie et défilement (la logique reste côté serveur). */
(() => {
  const fil = document.getElementById("fil");
  const zone = document.getElementById("id_texte");
  const form = document.getElementById("zone-saisie");
  const enBas = () => window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });

  enBas();

  // Entrée envoie, Maj+Entrée va à la ligne
  zone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
  });
  // La zone de saisie grandit avec le texte (jusqu'à ~6 lignes)
  zone.addEventListener("input", () => {
    zone.style.height = "auto";
    zone.style.height = Math.min(zone.scrollHeight, 160) + "px";
  });

  // Après chaque échange : vider la saisie, retirer l'accueil, descendre en bas
  document.body.addEventListener("htmx:afterSwap", (e) => {
    if (e.detail.target !== fil) return;
    document.querySelector(".accueil-chat")?.remove();
    if (e.detail.requestConfig.elt === form) { zone.value = ""; zone.style.height = "auto"; }
    zone.focus();
    enBas();
  });
  // Erreur réseau ou serveur : le dire clairement, sans perdre le texte saisi
  document.body.addEventListener("htmx:responseError", () => {
    fil.insertAdjacentHTML("beforeend",
      '<div class="msg"><div class="erreur-champ" role="alert">Le message n\'a pas pu être envoyé. Vérifie ta connexion et réessaie.</div></div>');
    enBas();
  });
  document.body.addEventListener("htmx:sendError", () => document.body.dispatchEvent(new Event("htmx:responseError")));
})();
