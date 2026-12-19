// 스크립트가 켜졌다는 표시 (움직임 효과는 이 표시가 있을 때만 작동합니다)
document.documentElement.classList.add('js');

// 밝은 화면 / 어두운 화면 전환 (선택한 값은 브라우저에 저장됩니다)
(() => {
  const root = document.documentElement;
  const key = 'portfolio-mode';
  const fallback = getComputedStyle(root).getPropertyValue('--default-mode').trim() || 'dark';
  try {
    const saved = localStorage.getItem(key);
    if (saved) root.dataset.mode = saved;
  } catch (e) {}
  const button = document.querySelector('[data-mode-toggle]');
  if (!button) return;
  button.addEventListener('click', () => {
    const now = root.dataset.mode || fallback;
    const next = now === 'dark' ? 'light' : 'dark';
    root.dataset.mode = next;
    try { localStorage.setItem(key, next); } catch (e) {}
  });
})();

// 첫 화면 글자가 차례로 올라옵니다
(() => {
  document.querySelectorAll('[data-hero]').forEach((el, i) => el.style.setProperty('--i', i));
  requestAnimationFrame(() => requestAnimationFrame(() => document.documentElement.classList.add('is-ready')));
})();

// 스크롤하면 내용이 부드럽게 나타납니다
(() => {
  const items = document.querySelectorAll('[data-reveal]');
  if (!('IntersectionObserver' in window)) {
    items.forEach((el) => el.classList.add('is-in'));
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-in');
      observer.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  items.forEach((el) => {
    // 같은 목록 안의 항목은 조금씩 늦게 나타납니다
    const siblings = el.parentElement ? [...el.parentElement.children].filter((c) => c.hasAttribute('data-reveal')) : [];
    const order = Math.max(0, siblings.indexOf(el));
    el.style.transitionDelay = `${Math.min(order, 5) * 80}ms`;
    observer.observe(el);
  });
})();

// 수상·활동 분류 필터
(() => {
  const buttons = document.querySelectorAll('[data-filter]');
  const entries = document.querySelectorAll('.awards .entry');
  if (!buttons.length) return;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  buttons.forEach((button) => {
    button.addEventListener('click', () => {
      const cat = button.dataset.filter;
      buttons.forEach((b) => {
        const on = b === button;
        b.classList.toggle('is-on', on);
        b.setAttribute('aria-pressed', String(on));
      });
      entries.forEach((entry) => {
        const show = cat === 'all' || entry.dataset.cat === cat;
        if (show) {
          entry.hidden = false;
          requestAnimationFrame(() => entry.classList.remove('is-leaving'));
        } else if (reduce) {
          entry.hidden = true;
        } else if (!entry.hidden) {
          entry.classList.add('is-leaving');
          setTimeout(() => { if (entry.classList.contains('is-leaving')) entry.hidden = true; }, 350);
        }
      });
    });
  });
})();

// 지금 보고 있는 섹션의 메뉴를 강조합니다
(() => {
  const links = document.querySelectorAll('[data-spy]');
  if (!links.length || !('IntersectionObserver' in window)) return;
  const byId = new Map([...links].map((a) => [a.getAttribute('href').slice(1), a]));
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      links.forEach((a) => a.classList.remove('is-active'));
      const link = byId.get(entry.target.id);
      if (link) link.classList.add('is-active');
    });
  }, { rootMargin: '-40% 0px -55% 0px' });
  byId.forEach((_, id) => {
    const section = document.getElementById(id);
    if (section) observer.observe(section);
  });
})();
