import { api } from '../api/client.js';
import { catalog, classOptions, productLabel } from '../data/catalog.js';
import { $, button, field, table } from '../ui/dom.js';
import { openEditor } from '../ui/editor.js';
import { action, message } from '../ui/feedback.js';

export function renderCatalog(openProduct) {
  const rows = catalog.products.map((row) => [row.designation, row.name,
    catalog.classes.find((item) => item.id === row.class_id)?.name,
    catalog.units.find((item) => item.id === row.unit_id)?.symbol,
    row.base_product_id == null ? '—' : productLabel(row.base_product_id),
    button('Открыть', () => action(() => openProduct(row.id)))]);
  $('catalog-table').replaceChildren(table(['Обозначение', 'Наименование', 'Класс', 'Ед.', 'Базовое изделие', ''], rows));
}

export function bindCatalog(openProduct) {
  $('add-product').addEventListener('click', () => openEditor('Добавить изделие', [
    field('designation', 'Обозначение', { required: false }),
    field('name', 'Наименование'),
    field('class_id', 'Класс', { choices: classOptions(), value: 2 }),
    field('unit_id', 'Единица измерения', { choices: catalog.units.map((row) => [row.id, row.name]) }),
  ], async (data) => {
    const row = await api('/products', 'POST', {
      designation: data.get('designation').trim() || null, name: data.get('name'),
      class_id: Number(data.get('class_id')), unit_id: Number(data.get('unit_id')),
    });
    catalog.products.push(row);
    renderCatalog(openProduct);
    message('Изделие добавлено.');
  }));
}
