/*
 * Nafas — petits comportements côté navigateur (aucune logique métier ici :
 * tout est validé par le serveur).
 */
document.addEventListener("DOMContentLoaded", () => {
  // Retour immédiat après envoi d'un formulaire : le bouton passe en
  // « en cours » et ne peut plus être cliqué deux fois (NN/g : Visibility of
  // System Status, Progress Indicators).
  document.querySelectorAll("form[data-attente]").forEach((form) => {
    form.addEventListener("submit", () => {
      const bouton = form.querySelector("button[type=submit]");
      if (!bouton) return;
      bouton.classList.add("en-cours");
      bouton.setAttribute("aria-disabled", "true");
      bouton.addEventListener("click", (e) => e.preventDefault());
    });
  });

  // Case « Afficher le mot de passe » (NN/g : Password Creation)
  document.querySelectorAll("[data-afficher-mdp]").forEach((caseACocher) => {
    const champ = document.getElementById(caseACocher.dataset.afficherMdp);
    caseACocher.addEventListener("change", () => {
      champ.type = caseACocher.checked ? "text" : "password";
    });
  });

  // Après une erreur, on place le curseur sur le premier champ à corriger
  const premiereErreur = document.querySelector(".is-invalid");
  if (premiereErreur) premiereErreur.focus();
});
