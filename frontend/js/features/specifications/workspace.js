import { api, versionPath } from '../../api/client.js';
import { catalog, getProduct, productOptions } from '../../data/catalog.js';
import { $, field, options } from '../../ui/dom.js';
import { openEditor } from '../../ui/editor.js';
import { action, message } from '../../ui/feedback.js';
import { calculate, isCalculation, loadClassFilter, resetCalculation } from './calculations.js';
import { documentTable, editDocument } from './documents.js';
import { editPosition, positionActions, positionTable } from './positions.js';

const selection = { productId: null, versions: [], version: null, positions: null, documents: null, request: 0 };
let view = 'positions';

const statusText = (row) => row.status === 'draft' ? 'Черновик' : 'Выпущена';
const versionLabel = (row) => `Ред. ${row.revision} · ${row.current ? 'текущая' : statusText(row).toLowerCase()}`;

export const selectedProductId = () => selection.productId;

function refreshVersion(id) {
  if (selection.version?.id === id) return openVersion(id);
}

function renderWorkspace() {
  const { productId, versions, version, positions, documents } = selection;
  const product = getProduct(productId);
  const editable = version?.status === 'draft' && version.change_id == null;
  options($('product'), productOptions(), productId);
  options($('version'), versions.map((row) => [row.id, versionLabel(row)]), version?.id);
  $('version').disabled = !versions.length;
  $('no-version').hidden = !!version || !productId;
  $('new-version').disabled = !product || (product.base_product_id != null && !versions.some((row) => row.status === 'released'));
  $('new-modification').hidden = version?.status !== 'released' || product?.base_product_id != null;
  $('start-change').hidden = !version?.current;
  $('start-change').disabled = !positions;
  $('release-version').hidden = !editable;
  $('version-content').hidden = !version;
  if (!version) return;
  $('version-title').textContent = `${product.name} · редакция ${version.revision}`;
  $('version-status').textContent = version.current ? 'Текущая редакция' : statusText(version);
  $('version-status').classList.toggle('draft', version.status === 'draft');
  $('version-note').textContent = version.note || '';
  $('version-note').hidden = !version.note;
  $('add-position').hidden = !editable;
  $('add-document').hidden = !editable;
  const controls = editable ? (row) => positionActions(version.id, row, () => refreshVersion(version.id)) : undefined;
  $('positions-table').replaceChildren(positionTable(positions, controls));
  $('documents-table').replaceChildren(documentTable(documents));
}

export async function openProduct(id, preferredVersion) {
  const token = ++selection.request;
  Object.assign(selection, { productId: id, versions: [], version: null, positions: null, documents: null });
  resetCalculation();
  renderWorkspace();
  const revisions = await api(`/products/${id}/versions`);
  if (token !== selection.request) return;
  selection.versions = revisions;
  const selected = revisions.find((row) => row.id === preferredVersion) ?? revisions.find((row) => row.current) ?? revisions[0];
  await openVersion(selected?.id);
}

async function openVersion(id) {
  const token = ++selection.request;
  selection.version = selection.versions.find((row) => row.id === id) ?? null;
  selection.positions = selection.documents = null;
  resetCalculation();
  renderWorkspace();
  if (!selection.version) return;
  const path = versionPath(id);
  const [positions, documents] = await Promise.all([api(`${path}/positions`), api(`${path}/documents`), calculate(id, view)]);
  if (token === selection.request) {
    Object.assign(selection, { positions, documents });
    renderWorkspace();
  }
}

function setView(name) {
  view = name;
  resetCalculation();
  for (const tab of document.querySelectorAll('[data-view]')) {
    if (tab.dataset.view === name) tab.setAttribute('aria-current', 'true');
    else tab.removeAttribute('aria-current');
  }
  $('positions-view').hidden = name !== 'positions';
  $('documents-view').hidden = name !== 'documents';
  $('calculation-view').hidden = !isCalculation(name);
  $('class-filter-label').hidden = name !== 'summary';
}

function editVersion() {
  const { productId, versions, version } = selection;
  const released = versions.filter((row) => row.status === 'released');
  const sources = released.map((row) => [row.id, versionLabel(row)]);
  if (getProduct(productId).base_product_id == null) sources.unshift(['', 'Пустая редакция']);
  const selected = version?.status === 'released' ? version.id : (released[0]?.id ?? '');
  openEditor('Новая редакция', [
    field('source_version_id', 'Скопировать из', { choices: sources, value: selected, required: false }),
    field('note', 'Примечание', { kind: 'textarea', required: false }),
  ], async (data) => {
    const result = await api(`/products/${productId}/versions`, 'POST', {
      source_version_id: Number(data.get('source_version_id')) || null, note: data.get('note'),
    });
    setView('positions');
    await openProduct(productId, result.id);
    message('Черновик редакции создан.');
  }, 'Создать черновик');
}

function editModification() {
  const { productId, version } = selection;
  openEditor('Создать модификацию', [field('designation', 'Обозначение'), field('name', 'Наименование')], async (data) => {
    const result = await api(`/products/${productId}/modifications`, 'POST', {
      designation: data.get('designation'), name: data.get('name'), base_version_id: version.id,
    });
    catalog.products.push(result.product);
    setView('positions');
    await openProduct(result.product.id, result.version.id);
    message('Черновик модификации создан.');
  }, 'Создать черновик');
}

export function bindWorkspace(onStartChange) {
  for (const control of document.querySelectorAll('[data-view]')) {
    control.addEventListener('click', () => action(async () => {
      setView(control.dataset.view);
      await calculate(selection.version?.id, view);
    }));
  }
  $('product').addEventListener('change', (event) => action(() => openProduct(Number(event.target.value))));
  $('version').addEventListener('change', (event) => action(() => openVersion(Number(event.target.value))));
  $('calculation-form').addEventListener('submit', (event) => {
    event.preventDefault();
    action(() => calculate(selection.version?.id, view));
  });
  $('new-version').addEventListener('click', editVersion);
  $('new-modification').addEventListener('click', editModification);
  $('add-position').addEventListener('click', () => {
    const id = selection.version.id;
    editPosition(id, () => refreshVersion(id));
  });
  $('add-document').addEventListener('click', () => action(() => {
    const id = selection.version.id;
    return editDocument(id, () => refreshVersion(id), () => selection.version?.id === id);
  }));
  $('start-change').addEventListener('click', () => onStartChange(selection.version, selection.positions));
  $('release-version').addEventListener('click', () => action(async () => {
    if (!confirm('Выпустить редакцию? Её строки будут доступны для просмотра.')) return;
    const { productId, version } = selection;
    await api(`${versionPath(version.id)}/release`, 'POST');
    if (productId === selection.productId) await openProduct(productId, version.id);
    message('Редакция выпущена.');
  }));
}

export async function initializeWorkspace() {
  loadClassFilter();
  if (catalog.products.length) await openProduct(catalog.products[0].id);
  else renderWorkspace();
}
