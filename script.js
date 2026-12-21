(() => {
  const root = document.documentElement;
  root.classList.add('js');
  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.querySelector('#primary-nav');
  const year = document.querySelector('#current-year');
  const filterButtons = [...document.querySelectorAll('[data-filter]')];
  const cards = [...document.querySelectorAll('.project-card')];
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (year) year.textContent = String(new Date().getFullYear());

  menuButton?.addEventListener('click', () => {
    const expanded = menuButton.getAttribute('aria-expanded') === 'true';
    menuButton.setAttribute('aria-expanded', String(!expanded));
    menuButton.setAttribute('aria-label', expanded ? 'Open navigation' : 'Close navigation');
    nav?.classList.toggle('is-open', !expanded);
  });

  nav?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
    nav.classList.remove('is-open');
    menuButton?.setAttribute('aria-expanded', 'false');
    menuButton?.setAttribute('aria-label', 'Open navigation');
  }));

  filterButtons.forEach((button) => button.addEventListener('click', () => {
    const filter = button.dataset.filter;
    filterButtons.forEach((item) => {
      const active = item === button;
      item.classList.toggle('is-active', active);
      item.setAttribute('aria-pressed', String(active));
    });
    cards.forEach((card) => { card.hidden = filter !== 'all' && card.dataset.category !== filter; });
  }));

  const reveal = (element) => element.classList.add('is-visible');
  const markCheck = (element) => element.querySelectorAll('.check').forEach((check) => check.classList.add('is-on'));

  const countUp = (stat) => {
    const value = stat.querySelector('.stat-value');
    if (!value || reduceMotion) return;
    const finalText = value.textContent.trim();
    const match = finalText.match(/(\d+(?:\.\d+)?)/);
    if (!match) return;
    const target = Number(match[1]);
    const prefix = finalText.slice(0, match.index);
    const suffix = finalText.slice(match.index + match[1].length);
    const start = performance.now();
    const duration = 900;
    const tick = (now) => {
      const progress = Math.min(1, (now - start) / duration);
      const current = Math.round(target * progress);
      value.textContent = `${prefix}${current}${suffix}`;
      if (progress < 1) requestAnimationFrame(tick);
      else value.textContent = finalText;
    };
    requestAnimationFrame(tick);
  };

  if (reduceMotion || !('IntersectionObserver' in window)) {
    document.querySelectorAll('.reveal').forEach(reveal);
    document.querySelectorAll('.check').forEach((check) => check.classList.add('is-on'));
    document.querySelector('.stats-run')?.classList.add('is-complete');
    return;
  }

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const target = entry.target;
      reveal(target);
      if (target.matches('[data-run]')) {
        target.querySelector('.stats-run')?.classList.add('is-running');
        target.querySelectorAll('.stat').forEach(countUp);
        markCheck(target);
      }
      if (target.matches('.case-grid')) markCheck(target);
      observer.unobserve(target);
    });
  }, { threshold: 0.2 });

  document.querySelectorAll('.reveal, [data-run], .case-grid').forEach((element) => observer.observe(element));
})();
