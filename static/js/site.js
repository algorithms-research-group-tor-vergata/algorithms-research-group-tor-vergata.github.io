/* The content and desktop navigation work without JavaScript. */
(() => {
  const button = document.querySelector('.nav-toggle');
  const navigation = document.querySelector('#site-navigation');
  if (!button || !navigation) return;
  const setExpanded = (expanded) => {
    button.setAttribute('aria-expanded', String(expanded));
    navigation.dataset.expanded = String(expanded);
    button.querySelector('.nav-toggle-label').textContent = expanded ? 'Close' : 'Menu';
  };
  button.addEventListener('click', () => setExpanded(button.getAttribute('aria-expanded') !== 'true'));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') {
      setExpanded(false);
      button.focus();
    }
  });
  navigation.addEventListener('click', (event) => {
    if (event.target.closest('a')) setExpanded(false);
  });
  const desktop = window.matchMedia('(min-width: 761px)');
  desktop.addEventListener('change', () => setExpanded(false));
  document.documentElement.classList.add('js-enabled');
})();
