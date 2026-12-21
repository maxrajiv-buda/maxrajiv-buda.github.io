(() => {
  const studio = document.querySelector('#studio');
  if (!studio) return;
  const nav = studio.querySelector('.studio-toolbar');
  const spoken = studio.querySelector('[data-studio-status]');
  const tabs = [...studio.querySelectorAll('[data-scene]')];
  const panels = [...studio.querySelectorAll('[data-panel]')];
  if (!nav || tabs.length !== 3 || panels.length !== tabs.length) return;
  const results = {
    release: {
      assume: 'I wouldn’t call it fixed yet. A green check doesn’t tell me that the right build is live or that the original action works.',
      verify: 'That’s my next step too: match the live build to the approved change, then try the checkout action that originally failed.'
    },
    career: {
      show: 'I’d use that line. It’s stronger to be specific about the work you can substantiate than to borrow someone else’s outcome.',
      invent: 'I wouldn’t make that claim. Keep the real contribution, then name the rollout experience as something you haven’t demonstrated.'
    },
    monsoon: {
      read: 'Start with the book page if you’d rather meet the story on the page.',
      watch: 'Start with the trailer if you want the mood first. It won’t play until you choose to watch.'
    }
  };
  function chooseScene(name) {
    const active = panels.find((p) => p.dataset.panel === name);
    if (!active) return;
    for (const panel of panels) panel.hidden = panel !== active;
    for (const tab of tabs) tab.setAttribute('aria-pressed', String(tab.dataset.scene === name));
    if (typeof active.animate === 'function' && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      active.getAnimations?.().forEach((a) => a.cancel());
      active.animate([{opacity:.75,transform:'translateY(5px)'},{opacity:1,transform:'translateY(0)'}],{duration:220,easing:'ease-out'});
    }
  }
  for (const panel of panels) {
    panel.querySelector('.studio-controls').hidden = false;
    panel.querySelector('.studio-fallback').hidden = true;
    const choices = [...panel.querySelectorAll('[data-choice]')];
    const feedback = panel.querySelector('[data-feedback]');
    for (const button of choices) {
      button.addEventListener('click', () => {
        for (const option of choices) option.setAttribute('aria-pressed', String(option === button));
        const choice = button.dataset.choice;
        feedback.hidden = false;
        feedback.textContent = results[panel.dataset.panel][choice];
        if (spoken) spoken.textContent = feedback.textContent;
        if (panel.dataset.panel === 'release') {
          panel.querySelector('[data-release-deploy]').textContent = choice === 'verify' ? 'Next: match commit' : 'Not checked';
          panel.querySelector('[data-release-issue]').textContent = choice === 'verify' ? 'Next: repeat checkout' : 'Unverified';
        }
        if (panel.dataset.panel === 'career') {
          panel.querySelector('[data-career-line]').textContent = choice === 'show'
            ? '“Coordinated governance and readiness reviews.”'
            : '“Led the AI rollout.” → Unsupported by this example';
        }
        if (panel.dataset.panel === 'monsoon') {
          const link = panel.querySelector('[data-monsoon-link]');
          link.href = choice === 'watch' ? '/barsa-re-bhubaneswar/#book-trailer' : '/barsa-re-bhubaneswar/';
          link.textContent = choice === 'watch' ? 'Open the trailer on the book page ↗' : 'Open the book page ↗';
        }
      });
    }
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => chooseScene(tab.dataset.scene));
    tab.addEventListener('keydown', (event) => {
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      event.preventDefault();
      const n = (i + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
      tabs[n].focus();
      chooseScene(tabs[n].dataset.scene);
    });
  });
  nav.hidden = false;
  chooseScene(tabs[0].dataset.scene);
  const watch = window.matchMedia('(prefers-reduced-motion: no-preference)');
  if (watch.matches && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      io.unobserve(entry.target);
      if (watch.matches && typeof entry.target.animate === 'function')
        entry.target.animate([{transform:'translateY(8px)'},{transform:'translateY(0)'}],{duration:380,easing:'ease-out'});
    }), {threshold:.17});
    for (const section of document.querySelectorAll('#studio,#work,#experience,#mission')) io.observe(section);
  }
})();
