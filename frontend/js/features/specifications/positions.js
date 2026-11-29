import { api, versionPath } from '../../api/client.js';
import { productLabel } from '../../data/catalog.js';
import { button, element, table } from '../../ui/dom.js';
import { openEditor } from '../../ui/editor.js';
import { action, message } from '../../ui/feedback.js';
import { difference, positionFields } from './position-fields.js';

export function positionTable(positions, controls) {
  const headings = ['№', 'Компонент', 'Норма', 'На кол-во', 'Редакция узла', 'Поз. чертежа', 'Лист', 'Строка базы'];
  if (controls) headings.push('Действия');
  const rows = positions?.map((position) => {
    const values = [position.num, productLabel(position.product_id), position.quantity, position.for_quantity,
      position.use_version_id == null ? '—' : `#${position.use_version_id}`, position.draw_pos, position.sheet,
      position.is_base ? 'Да' : '—'];
    if (controls) values.push(controls(position));
    return values;
  });
  return table(headings, rows, 'В редакции пока нет строк.');
}

export function positionActions(versionId, row, refresh) {
  const controls = element('div', undefined, 'actions');
  controls.append(button('Править', () => editPosition(versionId, refresh, row)),
    button('Удалить', () => action(async () => {
      if (!confirm(`Удалить строку № ${row.num}?`)) return;
      await api(`${versionPath(versionId)}/positions/${row.num}`, 'DELETE');
      await refresh();
      message('Строка удалена.');
    }), 'danger'));
  return controls;
}

export function editPosition(versionId, refresh, row) {
  const fields = positionFields(row);
  openEditor(row ? `Строка № ${row.num}` : 'Добавить строку', [fields.group], async () => {
    const path = `${versionPath(versionId)}/positions`;
    const values = fields.read();
    if (row) {
      const patch = difference(values, row);
      if (!Object.keys(patch).length) return;
      await api(`${path}/${row.num}`, 'PATCH', patch);
    } else {
      await api(path, 'POST', values);
    }
    await refresh();
    message('Строка сохранена.');
  });
}
