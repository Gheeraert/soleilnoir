// Filtrage du catalogue : tout le contenu est déjà dans la page, ce script ne fait que masquer.
(function () {
  var form = document.querySelector("form.filters");
  if (!form) return;
  form.hidden = false;
  var cards = Array.prototype.slice.call(document.querySelectorAll(".grid .card"));
  var count = form.querySelector(".filters-count");
  function norm(s) { return (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function apply() {
    var q = norm(form.q.value).trim();
    var dom = form.domaine.value;
    var disc = form.discipline ? form.discipline.value : "";
    var an = form.annee ? form.annee.value : "";
    var shown = 0;
    cards.forEach(function (c) {
      var ok = (!q || norm(c.dataset.texte).indexOf(q) !== -1)
        && (!dom || c.dataset.domaine === dom)
        && (!disc || c.dataset.disciplines.split("|").indexOf(disc) !== -1)
        && (!an || c.dataset.annee === an);
      c.hidden = !ok;
      if (ok) shown++;
    });
    count.textContent = shown + (shown > 1 ? " titres" : " titre");
  }
  form.addEventListener("input", apply);
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  apply();
})();
