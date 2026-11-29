'use strict';

// All controls are local teaching examples. No API requests or credentials.
(() => {
  const $ = id => document.getElementById(id);
  const setText = (id, value) => { $(id).textContent = value; };
  const setDirection = (id, up) => {
    setText(id, up ? 'UP' : 'DOWN');
    $(id).className = up ? 'green' : 'red';
  };
  const updateQueue = () => {
    const bid = Number($('bid').value);
    const ask = Number($('ask').value);
    const imbalance = (bid - ask) / (bid + ask);
    setText('bidval', bid);
    setText('askval', ask);
    setText('qnum', imbalance.toFixed(3));
    $('qnum').className = imbalance > 0 ? 'green' : imbalance < 0 ? 'red' : '';
    $('qb').style.width = `${bid / (bid + ask) * 100}%`;
    $('qdot').style.left = `${(imbalance + 1) * 50}%`;
    $('qdot').style.background = imbalance > 0 ? '#77d99e' : imbalance < 0 ? '#ec8585' : '#aaa';
    setText('qtext', imbalance > 0 ? 'Larger displayed bid queue' : imbalance < 0 ? 'Larger displayed ask queue' : 'Balanced queues');
  };
  const updateSigmoid = () => {
    const logit = Number($('logit').value);
    const probability = 1 / (1 + Math.exp(-logit));
    setText('logitval', logit.toFixed(2));
    setText('sigprob', `${(probability * 100).toFixed(2)}%`);
    setDirection('sigdir', probability >= 0.5);
    const x = 35 + (logit + 6) / 12 * 367;
    const y = 153 - 128 * probability;
    $('sigpoint').setAttribute('cx', x);
    $('sigpoint').setAttribute('cy', y);
    $('sigline').setAttribute('x1', x);
    $('sigline').setAttribute('x2', x);
    $('sigline').setAttribute('y1', y);
  };
  const updateDecision = () => {
    const probability = Number($('p').value);
    setText('pval', `${probability}%`);
    setText('up', `${probability}%`);
    setText('down', `${100 - probability}%`);
    $('pb').style.width = `${probability}%`;
    setDirection('decision', probability >= 50);
  };
  for (const [ids, update] of [[['bid', 'ask'], updateQueue], [['logit'], updateSigmoid], [['p'], updateDecision]]) {
    if (!ids.every(id => $(id))) continue;
    for (const id of ids) $(id).addEventListener('input', update);
    update();
  }
})();

// Chapter routing keeps the tutorial in one editable HTML file.
// Hash links also work without JavaScript, when all chapters remain visible.
(() => {
  const chapters = Array.from(document.querySelectorAll('.research-chapter'));
  const contents = document.querySelector('.research-contents');
  if (!chapters.length || !contents) return;

  const links = Array.from(contents.querySelectorAll('nav a'));
  const compact = window.matchMedia('(max-width: 1000px)');
  let current = null;

  const syncContentsLayout = () => { contents.open = !compact.matches; };
  syncContentsLayout();
  compact.addEventListener('change', syncContentsLayout);

  function showChapter(focus = false) {
    let id = window.location.hash.slice(1);
    try { id = decodeURIComponent(id); } catch { id = ''; }
    const target = id ? document.getElementById(id) : null;
    // Old research section anchors still open their containing chapter.
    const chapter = target?.closest('.research-chapter') || chapters[0];
    const changed = current !== chapter;

    for (const item of chapters) item.hidden = item !== chapter;
    for (const link of links) {
      if (link.hash === `#${chapter.id}`) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    current = chapter;
    document.title = `${chapter.getAttribute('aria-label')} | Squirrel Research`;

    if (focus && changed) {
      if (compact.matches) contents.open = false;
      chapter.focus({ preventScroll: true });
    }
    if (changed) {
      // Let the newly visible chapter establish its layout before scrolling.
      requestAnimationFrame(() => {
        if (target && target !== chapter) target.scrollIntoView({ behavior: 'instant' });
        else window.scrollTo({ top: 0, behavior: 'instant' });
        const selected = contents.querySelector('[aria-current="page"]');
        if (!compact.matches && selected) {
          const nav = contents.closest('.research-sidebar');
          const bounds = nav.getBoundingClientRect();
          const active = selected.getBoundingClientRect();
          if (active.bottom > bounds.bottom) nav.scrollTop += active.bottom - bounds.bottom + 8;
          else if (active.top < bounds.top) nav.scrollTop -= bounds.top - active.top + 8;
        }
      });
    }
  }

  showChapter();
  window.addEventListener('hashchange', () => showChapter(true));
})();
