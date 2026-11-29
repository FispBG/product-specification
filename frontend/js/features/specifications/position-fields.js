import { element, field } from '../../ui/dom.js';
import { productOptions } from '../../data/catalog.js';

export function positionFields(row = {}) {
  const group = element('div', undefined, 'form-grid');
  const numeric = { kind: 'number' };
  group.append(
    field('product_id', 'Компонент', { value: row.product_id, choices: productOptions() }),
    field('quantity', 'Норма', { ...numeric, value: row.quantity ?? 1 }),
    field('for_quantity', 'На количество', { ...numeric, value: row.for_quantity ?? 1 }),
    field('draw_pos', 'Позиция на чертеже', { ...numeric, value: row.draw_pos, required: false }),
    field('sheet', 'Лист', { ...numeric, value: row.sheet ?? 1 }),
    field('format', 'Формат', { value: row.format, required: false }),
    field('zone', 'Зона', { value: row.zone, required: false }),
    field('note', 'Примечание', { value: row.note, required: false }),
  );
  function read() {
    const values = {};
    for (const input of group.querySelectorAll('input, select')) {
      const value = input.value.trim();
      values[input.name] = value === '' ? null : input.type === 'number' || input.name === 'product_id' ? Number(value) : value;
    }
    return values;
  }
  return { group, read };
}

export function difference(values, source) {
  return Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== (source[key] ?? null)));
}
