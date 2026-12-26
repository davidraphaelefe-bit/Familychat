// In dev, Vite proxies /api to the FastAPI backend (see vite.config.js).
// You can also set VITE_API_BASE_URL=http://localhost:8000 to call backend directly.
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      credentials: "include", // send/receive auth cookie (JWT)
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (err) {
    throw new Error(
      "Cannot reach the backend API. Make sure FastAPI is running on http://localhost:8000."
    );
  }

  const isJson = (res.headers.get("content-type") || "").includes("application/json");
  const data = isJson ? await res.json().catch(() => null) : null;

  if (!res.ok) {
    const detail = data && (data.detail || data.message);
    const message = typeof detail === "string" ? detail : `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  signup(payload) {
    return request("/api/auth/signup", { method: "POST", body: JSON.stringify(payload) });
  },
  login(payload) {
    return request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) });
  },
  logout() {
    return request("/api/auth/logout", { method: "POST" });
  },
  me() {
    return request("/api/auth/me", { method: "GET" });
  },
  forgotPassword(payload) {
    return request("/api/auth/forgot-password", { method: "POST", body: JSON.stringify(payload) });
  },
  changePassword(payload) {
    return request("/api/auth/change-password", { method: "POST", body: JSON.stringify(payload) });
  },
};
