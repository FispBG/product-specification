export async function api(path, method = 'GET', body) {
  const response = await fetch(`/api${path}`, {
    method,
    ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  });
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    const validation = Array.isArray(detail) && detail.map((error) => `${error.loc.at(-1)} — ${error.msg}`).join('. ');
    throw new Error(validation || detail || `Ошибка запроса (${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

export const versionPath = (versionId) => `/versions/${versionId}`;
