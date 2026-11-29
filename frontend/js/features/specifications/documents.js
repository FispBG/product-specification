import { api, versionPath } from '../../api/client.js';
import { element, field, table } from '../../ui/dom.js';
import { openEditor } from '../../ui/editor.js';
import { message } from '../../ui/feedback.js';

export function documentTable(documents) {
  return table(['Обозначение', 'Документ', 'Формат', 'Лист'], documents?.map((link) => [
    link.document.designation, link.document.name, link.document.format, link.sheet,
  ]), 'К этой редакции пока не привязаны документы.');
}

export async function editDocument(versionId, refresh, isSelected) {
  const documents = await api('/documents');
  if (!isSelected()) return;
  const existing = field('document_id', 'Документ', {
    choices: [['', 'Создать новый документ'], ...documents.map((row) => [row.id, `${row.designation} · ${row.name}`])],
    required: false,
  });
  const details = element('div', undefined, 'form-grid');
  details.append(field('designation', 'Обозначение'), field('name', 'Наименование'),
    field('format', 'Формат', { required: false }), field('note', 'Примечание', { required: false }));
  existing.querySelector('select').addEventListener('change', (event) => {
    details.hidden = !!event.target.value;
    for (const input of details.querySelectorAll('input')) input.disabled = details.hidden;
  });
  openEditor('Привязать документ', [existing, details, field('sheet', 'Номер листа', { kind: 'number', value: 1 })], async (data) => {
    const sheet = Number(data.get('sheet'));
    const documentId = Number(data.get('document_id'));
    await api(`${versionPath(versionId)}/documents`, 'POST', documentId ? { document_id: documentId, sheet } : {
      sheet,
      document: { designation: data.get('designation'), name: data.get('name'),
        format: data.get('format').trim() || null, note: data.get('note').trim() || null },
    });
    await refresh();
    message('Документ привязан.');
  });
}
