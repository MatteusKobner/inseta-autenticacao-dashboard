"use strict";
const search = document.getElementById("species-search");
if (search) {
  const normalize = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  search.addEventListener("input", () => {
    const query = normalize(search.value.trim());
    let visible = 0;
    document.querySelectorAll("[data-species-card]").forEach((card) => {
      card.hidden = !normalize(card.dataset.search).includes(query);
      if (!card.hidden) visible += 1;
    });
    document.getElementById("collection-empty").hidden = visible > 0;
  });
}
