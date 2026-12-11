(() => {
  'use strict';

  const tablist = document.querySelector('[data-case-tabs]');
  const tabs = [...document.querySelectorAll('[data-case-tab]')];
  const panels = [...document.querySelectorAll('[data-case-panel]')];
  const languageLinks = [...document.querySelectorAll('[data-language-link]')]
    .map(link => ({ link, base: link.getAttribute('href').split('#')[0] }));

  function fragmentId(hash = window.location.hash) {
    try {
      return decodeURIComponent(hash.slice(1));
    } catch {
      return '';
    }
  }

  function updateLanguageLinks() {
    const hash = document.getElementById(fragmentId()) ? window.location.hash : '';
    languageLinks.forEach(({ link, base }) => link.setAttribute('href', base + hash));
  }

  function selectCase(id) {
    const selected = panels.find(panel => panel.id === id);
    if (!selected) return;
    panels.forEach(panel => { panel.hidden = panel !== selected; });
    tabs.forEach(tab => {
      const active = tab.getAttribute('aria-controls') === id;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    });
  }

  function revealTarget(target) {
    if (!target) return false;
    const panel = target.closest('[data-case-panel]');
    let changed = false;
    if (panels.includes(panel)) {
      changed = panel.hidden;
      selectCase(panel.id);
    }
    // A fragment can point inside an archived case or a nested disclosure.
    for (let element = target; element; element = element.parentElement) {
      if (element.tagName === 'DETAILS' && !element.open) {
        element.open = true;
        changed = true;
      }
    }
    return changed;
  }

  function navigateTab(tab) {
    const id = tab.getAttribute('aria-controls');
    selectCase(id);
    if (fragmentId() !== id) {
      // Keep the tab strip in place while adding a navigable history entry.
      window.history.pushState(null, '', '#' + id);
    }
    updateLanguageLinks();
  }

  if (tablist && tabs.length && panels.length) {
    tablist.setAttribute('role', 'tablist');
    tabs.forEach(tab => {
      const id = tab.getAttribute('href').slice(1);
      const panel = panels.find(item => item.id === id);
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-controls', id);
      if (panel) {
        panel.setAttribute('role', 'tabpanel');
        panel.setAttribute('aria-labelledby', tab.id);
        panel.tabIndex = 0;
      }
      tab.addEventListener('click', event => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        navigateTab(tab);
      });
      tab.addEventListener('keydown', event => {
        if (event.altKey || event.ctrlKey || event.metaKey) return;
        if (event.key === ' ') {
          event.preventDefault();
          navigateTab(tab);
          return;
        }
        const index = tabs.indexOf(tab);
        let next;
        if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % tabs.length;
        if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index - 1 + tabs.length) % tabs.length;
        if (event.key === 'Home') next = 0;
        if (event.key === 'End') next = tabs.length - 1;
        if (next === undefined) return;
        event.preventDefault();
        tabs[next].focus({ preventScroll: true });
        navigateTab(tabs[next]);
      });
    });
    selectCase(panels.some(panel => panel.id === fragmentId()) ? fragmentId() : panels[0].id);
  }

  // Reveal hidden ancestors before the browser follows a normal page anchor.
  document.addEventListener('click', event => {
    const anchor = event.target.closest('a[href^="#"]');
    if (!anchor || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    revealTarget(document.getElementById(fragmentId(anchor.getAttribute('href'))));
  });

  window.addEventListener('hashchange', () => {
    const target = window.location.hash
      ? document.getElementById(fragmentId())
      : panels[0];
    const wasHidden = revealTarget(target);
    updateLanguageLinks();
    if (wasHidden && window.location.hash) target.scrollIntoView({ block: 'start' });
  });
  const initialTarget = document.getElementById(fragmentId());
  if (revealTarget(initialTarget) && window.location.hash) {
    initialTarget.scrollIntoView({ block: 'start' });
  }
  updateLanguageLinks();

  const copyStatus = document.getElementById('copy-status');
  let latestCopy = 0;
  document.querySelectorAll('button[data-copy]').forEach(button => {
    const idle = button.dataset.idle || button.textContent;
    const success = button.dataset.success || idle;
    let resetTimer;

    button.addEventListener('click', async () => {
      const target = document.getElementById(button.dataset.copy);
      if (!target) return;
      const operation = ++latestCopy;
      window.clearTimeout(resetTimer);
      button.textContent = idle;
      if (copyStatus) copyStatus.textContent = '';

      try {
        if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
        await navigator.clipboard.writeText(target.textContent);
        if (operation !== latestCopy) return;
        button.textContent = success;
        if (copyStatus) copyStatus.textContent = success;
        resetTimer = window.setTimeout(() => { button.textContent = idle; }, 2200);
      } catch {
        if (operation !== latestCopy) return;
        // A denied clipboard request must not be presented as a successful copy.
        revealTarget(target);
        target.tabIndex = -1;
        target.focus({ preventScroll: true });
        const range = document.createRange();
        range.selectNodeContents(target);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        target.scrollIntoView({ block: 'nearest' });
        if (copyStatus) {
          copyStatus.textContent = button.dataset.copyFailure || copyStatus.dataset.copyFailure ||
            (document.documentElement.lang.startsWith('zh')
              ? '已选中原文，请手动复制。'
              : 'Text selected. Copy it manually.');
        }
      }
    });
  });

  document.documentElement.classList.add('enhanced');
})();
