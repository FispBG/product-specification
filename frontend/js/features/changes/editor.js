import { api } from '../../api/client.js';
import { productLabel } from '../../data/catalog.js';
import { button, element, field } from '../../ui/dom.js';
import { openEditor } from '../../ui/editor.js';
import { message } from '../../ui/feedback.js';
import { difference, positionFields } from '../specifications/position-fields.js';

function changeOperation(rows, remove) {
  const box = element('fieldset');
  box.append(element('legend', 'Операция со строкой'));
  const selector = field('operation', 'Действие', {
    choices: [['update', 'Изменить строку'], ['insert', 'Добавить строку'], ['delete', 'Удалить строку']],
  });
  const operation = selector.querySelector('select');
  const target = field('target', 'Строка', { choices: rows.map((row) => [row.num, `№ ${row.num} · ${productLabel(row.product_id)}`]) });
  const targetSelect = target.querySelector('select');
  const fieldsBox = element('div');
  const controls = element('div', undefined, 'actions');
  controls.append(button('Убрать операцию', remove, 'danger'));
  const form = element('div', undefined, 'form-fields');
  form.append(selector, target, fieldsBox);
  box.append(form, controls);
  let fields;
  const source = () => rows.find((row) => row.num === Number(targetSelect.value));

  function render() {
    const inserting = operation.value === 'insert';
    target.hidden = inserting;
    targetSelect.disabled = inserting;
    fields = operation.value === 'delete' ? null : positionFields(inserting ? undefined : source());
    fieldsBox.replaceChildren(...(fields ? [fields.group] : []));
  }

  operation.addEventListener('change', render);
  targetSelect.addEventListener('change', render);
  render();

  function read() {
    if (operation.value === 'insert') return { op: 'insert', position: fields.read() };
    if (operation.value === 'delete') return { op: 'delete', num: source().num };
    const patch = difference(fields.read(), source());
    if (!Object.keys(patch).length) throw new Error(`Укажите правки для строки № ${source().num}.`);
    return { op: 'update', num: source().num, fields: patch };
  }

  return { box, read };
}

export function editChange(source, rows, onCreated) {
  const edits = [];
  const editList = element('div', undefined, 'form-fields');

  function appendOperation() {
    const edit = changeOperation(rows, () => {
      edits.splice(edits.indexOf(edit), 1);
      edit.box.remove();
    });
    edits.push(edit);
    editList.append(edit.box);
  }

  appendOperation();
  const caption = element('p', `${productLabel(source.product_id)} · редакция ${source.revision}`, 'muted');
  openEditor('Сформировать изменение', [caption, field('code', 'Код изменения'),
    field('reason', 'Причина', { kind: 'textarea' }), field('author', 'Автор'), editList,
    button('Добавить операцию', appendOperation)], async (data) => {
    if (!edits.length) throw new Error('Добавьте хотя бы одну операцию.');
    const change = await api('/changes', 'POST', {
      source_version_id: source.id, code: data.get('code'), reason: data.get('reason'), author: data.get('author'),
      edits: edits.map((edit) => edit.read()),
    });
    await onCreated(change.id);
    message('Группа сформирована. Проверьте состав и выпустите её.');
  }, 'Сформировать группу');
}
