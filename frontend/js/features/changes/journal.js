import { api, versionPath } from '../../api/client.js';
import { productOptions } from '../../data/catalog.js';
import { $, element, options } from '../../ui/dom.js';
import { action, message } from '../../ui/feedback.js';
import { positionTable } from '../specifications/positions.js';
import { editChange } from './editor.js';

let selectedChange = null;
let latestRequest = 0;

const statusText = (change) => change.status === 'draft' ? 'Черновик' : 'Выпущена';

function renderChange(change) {
  selectedChange = change;
  $('release-change').hidden = change?.status !== 'draft';
  if (!change) {
    $('change-detail').replaceChildren(element('p',
      'Изменений пока нет. Выберите изделие с выпущенной редакцией и сформируйте первое изменение.', 'empty'));
    return;
  }
  const info = element('p', `${statusText(change)} · ${change.author} · ${change.reason}`, 'muted');
  const items = change.items.map((row) => {
    const panel = element('details', undefined, 'journal-item');
    const role = row.role === 'main' ? 'Основная редакция' : 'Зависимая редакция';
    panel.append(element('summary', `${role} · #${row.old_version_id} / #${row.new_version_id}`),
      element('h3', 'До изменения'), positionTable(row.before), element('h3', 'После изменения'), positionTable(row.after));
    return panel;
  });
  $('change-detail').replaceChildren(info, ...items);
}

async function openChange(id) {
  const request = ++latestRequest;
  $('release-change').hidden = true;
  $('change-detail').replaceChildren(element('p', 'Загрузка…', 'empty'));
  const details = await api(`/changes/${id}`);
  if (request === latestRequest) renderChange(details);
}

export async function loadJournal(defaultProductId, preferredChangeId) {
  const choices = productOptions();
  const picker = $('change-product');
  options(picker, choices, picker.value || defaultProductId);
  picker.disabled = !choices.length;
  $('create-change').disabled = !choices.length;

  const request = ++latestRequest;
  const changes = await api('/changes');
  if (request !== latestRequest) return;
  const selected = changes.find((row) => row.id === (preferredChangeId ?? selectedChange?.id)) ?? changes[0];
  options($('change'), changes.map((row) => [row.id, `${row.code} · ${statusText(row)}`]), selected?.id);
  $('change-toolbar').hidden = !selected;
  if (selected) await openChange(selected.id);
  else renderChange(null);
}

export function bindJournal(onCreated, onReleased) {
  $('create-change').addEventListener('click', () => action(async () => {
    const create = $('create-change');
    const picker = $('change-product');
    const productId = Number(picker.value);
    create.disabled = picker.disabled = true;
    try {
      const revisions = await api(`/products/${productId}/versions`);
      const source = revisions.find((row) => row.current);
      if (!source) throw new Error('У изделия нет выпущенной редакции. Выпустите её во вкладке «Спецификация».');
      const rows = await api(`${versionPath(source.id)}/positions`);
      if (!$('changes').hidden) editChange(source, rows, onCreated);
    } finally {
      create.disabled = picker.disabled = false;
    }
  }));
  $('change').addEventListener('change', (event) => action(() => openChange(Number(event.target.value))));
  $('release-change').addEventListener('click', () => action(async () => {
    if (!confirm('Выпустить все редакции этой группы?')) return;
    const id = selectedChange.id;
    await api(`/changes/${id}/release`, 'POST');
    await onReleased(id);
    message('Группа изменений выпущена.');
  }));
}
