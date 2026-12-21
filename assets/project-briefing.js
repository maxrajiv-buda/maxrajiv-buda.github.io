(() => {
  const page = document.querySelector('.project-brief');
  if (!page) return;
  const cards = [...page.querySelectorAll('.brief-card')];
  const links = [...page.querySelectorAll('.brief-topics a')];
  const actions = page.querySelector('#brief-actions');
  const message = page.querySelector('#brief-feedback');
  const manual = page.querySelector('#brief-manual');
  if (!cards.length || !links.length || !actions || !message || !manual) return;

  const selection = () => {
    const active = cards.find((card) => '#' + card.id === location.hash);
    return active ? [active] : cards;
  };
  const render = () => {
    const selected = selection();
    for (const card of cards) card.hidden = !selected.includes(card);
    const hash = selected.length === 1 ? '#' + selected[0].id : '#all';
    for (const link of links) {
      if (link.hash === hash) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    message.textContent = '';
    manual.hidden = true;
  };
  const canonical = new URL(document.querySelector('link[rel="canonical"]').href);
  const viewLink = () => {
    const selected = selection();
    const url = new URL(canonical);
    if (selected.length === 1) url.hash = selected[0].id;
    return url.href;
  };
  actions.querySelector('#brief-link').addEventListener('click', async () => {
    const link = viewLink();
    try {
      await navigator.clipboard.writeText(link);
      if (link === viewLink()) message.textContent = 'View link copied.';
    } catch {
      if (link !== viewLink()) return;
      manual.value = link;
      manual.hidden = false;
      manual.focus();
      manual.select();
      message.textContent = 'Copy the selected link.';
    }
  });
  actions.querySelector('#brief-print').addEventListener('click', () => window.print());
  actions.querySelector('#brief-download').addEventListener('click', () => {
    const selected = selection();
    const rows = selected.map((card) => {
      const source = card.querySelector('[data-brief-source]');
      return [card.querySelector('h2').textContent, card.querySelector('[data-brief-body]').textContent,
        ...[...card.querySelectorAll('dt')].map((term) => term.textContent + ': ' + term.nextElementSibling.textContent),
        'Source: ' + new URL(source.getAttribute('href'), canonical).href].join('\n');
    });
    const blob = new Blob(['Rajiv Buda | Project briefing\n\n' + rows.join('\n\n') + '\n\nView: ' + viewLink() + '\n'], {type:'text/plain;charset=utf-8'});
    const href = URL.createObjectURL(blob);
    const download = document.createElement('a');
    download.href = href;
    download.download = 'rajiv-buda-' + (selected.length === 1 ? selected[0].id : 'project-brief') + '.txt';
    document.body.append(download);
    download.click();
    download.remove();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
    message.textContent = 'Text brief prepared.';
  });
  window.addEventListener('hashchange', () => {
    render();
    const [active] = selection();
    if (selection().length === 1) active.querySelector('h2').focus();
  });
  render();
  actions.hidden = false;
})();
