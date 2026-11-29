export const $ = (id) => document.getElementById(id);

export function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

export function button(text, click, className) {
  const node = element('button', text, className);
  node.type = 'button';
  node.addEventListener('click', click);
  return node;
}

export function options(select, choices, value = '') {
  select.replaceChildren(...choices.map(([id, label]) => new Option(label, id ?? '')));
  if (choices.some(([id]) => String(id ?? '') === String(value ?? ''))) select.value = value ?? '';
}

export function table(headers, rows, emptyText = 'Нет записей.') {
  if (!rows?.length) return element('p', rows ? emptyText : 'Загрузка…', 'empty');
  const wrapper = element('div', undefined, 'table-scroll');
  const result = element('table');
  const heading = result.createTHead().insertRow();
  const body = result.createTBody();
  for (const label of headers) {
    const cell = element('th', label);
    cell.scope = 'col';
    heading.append(cell);
  }
  for (const fields of rows) {
    const line = body.insertRow();
    for (const field of fields) {
      const cell = line.insertCell();
      if (field instanceof Node) cell.append(field);
      else cell.textContent = field ?? '—';
      if (typeof field === 'number') cell.className = 'number';
    }
  }
  wrapper.append(result);
  return wrapper;
}

let nextFieldId = 0;

export function field(name, label, { value = '', choices, kind = 'text', required = true } = {}) {
  const wrapper = element('div', undefined, 'field');
  const caption = element('label', label);
  const input = element(choices ? 'select' : kind === 'textarea' ? 'textarea' : 'input');
  input.id = `editor-field-${++nextFieldId}`;
  caption.htmlFor = input.id;
  input.name = name;
  input.required = required;
  if (choices) options(input, choices, value);
  else {
    if (input.tagName === 'INPUT') input.type = kind;
    if (kind === 'number') {
      input.min = '1';
      input.step = '1';
    }
    input.value = value ?? '';
  }
  wrapper.append(caption, input);
  return wrapper;
}
