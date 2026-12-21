(() => {
  const panel = document.querySelector('#project-finder');
  const search = document.querySelector('#project-search');
  const category = document.querySelector('#project-category');
  const clear = document.querySelector('#project-clear');
  const status = document.querySelector('#project-status');
  const share = document.querySelector('#project-share');
  const cards = [...document.querySelectorAll('#project-results [data-category]')];
  if (!panel || !search || !category || !clear || !status || !share || cards.length === 0) return;

  const normalize = (value) => value.normalize('NFKD').replace(/\p{M}/gu, '')
    .toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const rows = cards.map((card) => ({
    card, category: card.dataset.category,
    text: normalize([...card.querySelectorAll('.project-id span:last-child, h2, :scope > p')]
      .map((part) => part.textContent).join(' ')),
  }));
  const readQuery = () => {
    const params = new URLSearchParams(location.search);
    search.value = (params.get('q') || '').trim().slice(0, 80);
    const key = params.get('category') || '';
    category.value = [...category.options].some((option) => option.value === key) ? key : '';
    // A link naming a specific card takes priority over conflicting directory filters.
    if (rows.some(({ card }) => location.hash === '#' + card.id)) {
      search.value = '';
      category.value = '';
    }
  };
  const apply = () => {
    const words = normalize(search.value).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const row of rows) {
      const visible = (!category.value || row.category === category.value)
        && words.every((word) => row.text.includes(word));
      row.card.hidden = !visible;
      if (visible) count++;
    }
    const link = new URL('/projects/', location.origin);
    if (search.value.trim()) link.searchParams.set('q', search.value.trim());
    if (category.value) link.searchParams.set('category', category.value);
    share.value = link.href;
    share.closest('details').hidden = !link.search;
    if (!link.search) share.closest('details').open = false;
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
  share.addEventListener('focus', () => share.select());
  readQuery();
  apply();
  // History traversal may restore input values after the initial script has run.
  window.addEventListener('pageshow', () => requestAnimationFrame(apply));
  panel.hidden = false;
})();
