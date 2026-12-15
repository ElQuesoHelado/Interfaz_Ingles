(() => {
  'use strict';
  const root = document.documentElement;
  const key = 'lingua-color-theme';
  const system = matchMedia('(prefers-color-scheme: dark)');
  let preference;
  try { preference = localStorage.getItem(key); } catch (_) {}
  const apply = theme => {
    root.dataset.theme = theme;
    const button = document.querySelector('#theme-toggle');
    if (button) {
      button.textContent = theme === 'dark' ? 'Modo claro' : 'Modo oscuro';
      button.setAttribute('aria-pressed', String(theme === 'dark'));
      button.title = `Cambiar a ${theme === 'dark' ? 'modo claro' : 'modo oscuro'}`;
    }
  };
  apply(preference === 'dark' || preference === 'light' ? preference : system.matches ? 'dark' : 'light');
  document.addEventListener('DOMContentLoaded', () => {
    apply(root.dataset.theme);
    document.querySelector('#theme-toggle').addEventListener('click', () => {
      preference = root.dataset.theme === 'dark' ? 'light' : 'dark';
      apply(preference);
      try { localStorage.setItem(key, preference); } catch (_) {}
    });
  });
  system.addEventListener('change', event => { if (!preference) apply(event.matches ? 'dark' : 'light'); });
})();
