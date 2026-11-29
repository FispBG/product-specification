import { api } from '../api/client.js';

export const catalog = { products: [], classes: [], units: [] };

export async function loadCatalog() {
  [catalog.products, catalog.classes, catalog.units] = await Promise.all([
    api('/products'), api('/classes'), api('/units'),
  ]);
}

export const getProduct = (id) => catalog.products.find((row) => row.id === id);

export function productName(product) {
  return product.designation ? `${product.name} · ${product.designation}` : product.name;
}

export function productLabel(id) {
  const product = getProduct(id);
  return product ? productName(product) : `Изделие #${id}`;
}

export const classOptions = () => catalog.classes.map((row) => [row.id, row.name]);
export const productOptions = () => catalog.products.map((row) => [row.id, productName(row)]);
