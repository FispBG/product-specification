import { $ } from './dom.js';

export function message(text = '', error = false) {
  $('status').textContent = text;
  $('status').classList.toggle('error', error);
  $('status').hidden = !text;
}

export async function action(work) {
  try {
    message();
    await work();
  } catch (error) {
    message(error.message, true);
  }
}
