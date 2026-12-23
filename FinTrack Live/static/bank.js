(() => {
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.querySelectorAll('.site-nav a').forEach((link) => {
    if (new URL(link.href, window.location.href).pathname === window.location.pathname) {
      link.setAttribute('aria-current', 'page');
    }
  });

  if (!reducedMotion && 'IntersectionObserver' in window) {
    const targets = document.querySelectorAll(
      '.account-overview, .rate-watch li, .page-shell > h1, .page-shell > form, .favorite-item, .summary .card, tbody tr, .profile-details, .about-panel, .table-wrapper'
    );
    const reveal = new IntersectionObserver((entries, observer) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' });

    targets.forEach((element, index) => {
      element.classList.add('motion-enter');
      if (element.matches('.favorite-item, .summary .card, tbody tr')) {
        element.style.setProperty('--motion-delay', `${Math.min(index % 6, 5) * 45}ms`);
      }
      reveal.observe(element);
    });
  }

  if (reducedMotion) return;
  document.querySelectorAll('[data-count-up]').forEach((element) => {
    const target = Number(element.dataset.countUp);
    if (!Number.isFinite(target)) return;
    const decimals = String(element.dataset.countUp).split('.')[1]?.length || 0;
    const duration = 850;
    const start = performance.now();
    const format = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: Math.min(decimals, 2) });

    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 4);
      element.textContent = format.format(target * eased);
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
})();
