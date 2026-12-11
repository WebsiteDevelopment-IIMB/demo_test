(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];

  const menu = $('.menu'), nav = $('#nav');
  const setMenu = open => { menu.setAttribute('aria-expanded', open); nav.classList.toggle('open', open); };
  menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') !== 'true'));
  nav.addEventListener('click', e => { if (e.target.closest('a')) setMenu(false); });

  // Candlelight that follows the mouse
  addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    document.documentElement.style.setProperty('--x', e.clientX + 'px');
    document.documentElement.style.setProperty('--y', e.clientY + 'px');
  }, { passive: true });

  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(list => list.forEach(item => {
      if (item.isIntersecting) { item.target.classList.remove('wait'); io.unobserve(item.target); }
    }), { threshold: 0.1 });
    $$('.card, .pillars > div, .journey li').forEach(el => { el.classList.add('wait'); io.observe(el); });
  }

  const grid = $('#grid');
  if (grid) {
    const cards = $$('.card', grid);
    let type = 'all';
    const apply = () => {
      const q = $('#q').value.trim().toLowerCase(), furnish = $('#furnish').value, sort = $('#sort').value;
      let shown = 0;
      cards.forEach(c => {
        const match = (type === 'all' || c.dataset.type === type) &&
          (!furnish || c.dataset.furnish === furnish) && c.dataset.search.includes(q);
        c.hidden = !match;
        if (match) shown++;
      });
      const order = [...cards];
      if (sort !== 'new') order.sort((a, b) => {
        const x = +a.dataset.price, y = +b.dataset.price;
        if (!x || !y) return !x - !y;
        return sort === 'low' ? x - y : y - x;
      });
      order.forEach(c => grid.append(c));
      $('#empty').hidden = shown > 0;
    };
    $$('[data-filter]').forEach(button => button.addEventListener('click', () => {
      type = button.dataset.filter;
      $$('[data-filter]').forEach(b => b.setAttribute('aria-pressed', b === button));
      apply();
    }));
    ['#q', '#furnish', '#sort'].forEach(s => $(s).addEventListener('input', apply));
  }

  $$('[data-copy]').forEach(button => button.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(button.dataset.copy); button.textContent = 'Copied'; }
    catch (e) { button.textContent = 'Please select and copy'; }
    setTimeout(() => { button.textContent = 'Copy'; }, 2000);
  }));

  const box = $('.lightbox'), thumbs = $$('[data-src]');
  if (box && thumbs.length) {
    const main = $('#main-photo'), big = $('img', box);
    let i = 0, startX = 0;
    const show = n => {
      i = (n + thumbs.length) % thumbs.length;
      main.src = big.src = thumbs[i].dataset.src;
      big.alt = main.alt;
      thumbs.forEach((t, k) => t.setAttribute('aria-current', k === i));
    };
    thumbs.forEach((t, k) => t.addEventListener('click', () => show(k)));
    $('.zoom').addEventListener('click', () => { show(i); box.showModal(); });
    $$('[data-step]', box).forEach(b => b.addEventListener('click', () => show(i + Number(b.dataset.step))));
    $('.close', box).addEventListener('click', () => box.close());
    box.addEventListener('keydown', e => {
      if (e.key === 'ArrowLeft') show(i - 1);
      if (e.key === 'ArrowRight') show(i + 1);
    });
    box.addEventListener('touchstart', e => { startX = e.touches[0].clientX; }, { passive: true });
    box.addEventListener('touchend', e => {
      const moved = e.changedTouches[0].clientX - startX;
      if (Math.abs(moved) > 50) show(i + (moved < 0 ? 1 : -1));
    });
  }
})();
