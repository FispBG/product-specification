import { $ } from './dom.js';

let saveEditor;

export function openEditor(title, fields, save, submitText = 'Сохранить') {
  $('editor-title').textContent = title;
  $('editor-fields').replaceChildren(...fields);
  $('editor-error').hidden = true;
  $('editor-save').textContent = submitText;
  saveEditor = save;
  $('editor').showModal();
}

$('editor-cancel').addEventListener('click', () => $('editor').close());
$('editor').addEventListener('cancel', (event) => {
  if ($('editor-save').disabled) event.preventDefault();
});
$('editor-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if ($('editor-save').disabled) return;
  $('editor-error').hidden = true;
  $('editor-save').disabled = $('editor-cancel').disabled = true;
  try {
    await saveEditor(new FormData(event.currentTarget));
    $('editor').close();
  } catch (error) {
    $('editor-error').textContent = error.message;
    $('editor-error').hidden = false;
  } finally {
    $('editor-save').disabled = $('editor-cancel').disabled = false;
  }
});
