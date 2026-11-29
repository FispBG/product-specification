import { api, versionPath } from '../../api/client.js';
import { classOptions, productLabel } from '../../data/catalog.js';
import { $, element, options, table } from '../../ui/dom.js';

let latestRequest = 0;

export function loadClassFilter() {
  options($('class-filter'), [['', 'Все классы'], ...classOptions()]);
}

export function isCalculation(view) {
  return view === 'expanded' || view === 'summary';
}

export function resetCalculation() {
  latestRequest += 1;
  $('calculation-table').replaceChildren();
  $('report').hidden = true;
}

export async function calculate(versionId, view) {
  if (!versionId || !isCalculation(view) || !$('amount').validity.valid) return;
  const request = ++latestRequest;
  const params = new URLSearchParams({ amount: $('amount').value });
  if (view === 'summary' && $('class-filter').value) params.set('class_id', $('class-filter').value);
  $('report').hidden = true;
  $('calculation-table').replaceChildren(element('p', 'Расчёт…', 'empty'));
  const path = versionPath(versionId);
  const rows = await api(`${path}/${view}?${params}`);
  if (request !== latestRequest) return;
  const result = view === 'expanded'
    ? table(['Путь', 'Компонент', 'Количество', 'Ед.'], rows.map((row) => [row.path.join(' / '), productLabel(row.product_id), row.quantity, row.unit]), 'Состав пуст.')
    : table(['Компонент', 'Итого', 'Ед.'], rows.map((row) => [productLabel(row.product_id), row.quantity, row.unit]), 'Для этого класса нет компонентов.');
  $('calculation-table').replaceChildren(result);
  $('report').href = `/api${path}/report?${params}`;
  $('report').hidden = false;
}
