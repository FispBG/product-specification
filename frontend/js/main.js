import { loadCatalog } from './data/catalog.js';
import { bindCatalog, renderCatalog } from './features/catalog.js';
import { editChange } from './features/changes/editor.js';
import { bindJournal, loadJournal } from './features/changes/journal.js';
import { bindWorkspace, initializeWorkspace, openProduct, selectedProductId } from './features/specifications/workspace.js';
import { $ } from './ui/dom.js';
import { action, message } from './ui/feedback.js';

function showPage(name) {
  for (const control of document.querySelectorAll('[data-page]')) {
    const selected = control.dataset.page === name;
    $(control.dataset.page).hidden = !selected;
    if (selected) control.setAttribute('aria-current', 'page');
    else control.removeAttribute('aria-current');
  }
}

function showJournal(preferredChangeId) {
  showPage('changes');
  return loadJournal(selectedProductId(), preferredChangeId);
}

function openSpecification(productId) {
  showPage('specification');
  return openProduct(productId);
}

for (const control of document.querySelectorAll('[data-page]')) {
  control.addEventListener('click', () => action(async () => {
    const page = control.dataset.page;
    showPage(page);
    if (page === 'catalog') renderCatalog(openSpecification);
    if (page === 'changes') await loadJournal(selectedProductId());
  }));
}

bindCatalog(openSpecification);
bindWorkspace((source, rows) => editChange(source, rows, showJournal));
bindJournal(showJournal, async (id) => {
  if (!$('changes').hidden) await loadJournal(selectedProductId(), id);
  const productId = selectedProductId();
  if (productId) await openProduct(productId);
});

async function init() {
  try {
    await loadCatalog();
    await initializeWorkspace();
    if (!$('catalog').hidden) renderCatalog(openSpecification);
    if (!$('changes').hidden) await loadJournal(selectedProductId());
    message();
  } catch (error) {
    message(error.message, true);
  } finally {
    $('main').setAttribute('aria-busy', 'false');
  }
}

init();
