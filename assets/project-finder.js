(() => {
  const panel = document.querySelector('#project-finder');
  const search = document.querySelector('#project-search');
  const category = document.querySelector('#project-category');
  const clear = document.querySelector('#project-clear');
  const status = document.querySelector('#project-status');
  const cards = [...document.querySelectorAll('#project-results [data-category]')];
  if (!panel || !search || !category || !clear || !status || cards.length === 0) return;

  const normalize = (value) => value.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().trim();
  const rows = cards.map((card) => ({
    card, category: card.dataset.category, text: normalize(card.textContent),
  }));
  const apply = () => {
    const words = normalize(search.value).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const row of rows) {
      const visible = (!category.value || row.category === category.value)
        && words.every((word) => row.text.includes(word));
      row.card.hidden = !visible;
      if (visible) count++;
    }
    status.textContent = count
      ? `${count} ${count === 1 ? 'project' : 'projects'} shown`
      : 'No projects match. Try fewer words or clear the filters.';
  };
  search.addEventListener('input', apply);
  category.addEventListener('change', apply);
  clear.addEventListener('click', () => {
    search.value = '';
    category.value = '';
    apply();
    search.focus();
  });
  apply();
  panel.hidden = false;
})();
