// src/api/shared/request.js

export async function request(
  baseUrl,
  path,
  { method = "GET", headers, body, timeoutMs = 15000 } = {}
) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), timeoutMs);

  try {
    const res = await fetch(`${baseUrl}${path}`, { method, headers, body, signal: ctrl.signal });

    if (res.status === 204) return null;

    const isJson = res.headers.get("content-type")?.includes("application/json");
    const data = isJson ? await res.json().catch(() => ({})) : await res.text();

    if (!res.ok) {
      const base = (isJson && (data?.message || data?.error)) || `HTTP ${res.status}`;
      const details = (isJson && Array.isArray(data?.details) ? data.details : [])
        .map((d) => {
          const field = d.loc?.join(".");
          const text = d.msg?.replace(/^Value error, /, "");
          return field ? `${field}: ${text}` : text;
        })
        .join("; ");
      const msg = details ? `${base} ${details}` : base;
      const err = new Error(msg);
      err.status = res.status;
      err.data = data;
      throw err;
    }

    return data;
  } catch (err) {
    if (err.name === "AbortError") {
      const e = new Error("Request timeout");
      e.status = 0;
      throw e;
    }
    throw err;
  } finally {
    clearTimeout(t);
  }
}
