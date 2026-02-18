/**
 * Auth helpers: token storage, API calls for register/login/refresh.
 * Tokens are stored in localStorage.
 */
const TOKEN_KEY = 'access_token';
const REFRESH_KEY = 'refresh_token';
const USER_KEY = 'user';

export function getAccessToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function getUser() {
  const raw = localStorage.getItem(USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function setTokens({ access_token, refresh_token, user_id, email }) {
  localStorage.setItem(TOKEN_KEY, access_token);
  localStorage.setItem(REFRESH_KEY, refresh_token);
  localStorage.setItem(USER_KEY, JSON.stringify({ user_id, email }));
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

export function isLoggedIn() {
  return !!getAccessToken();
}

// Auth API calls (these bypass the main request() to avoid circular deps)
const BASE = '/api';

async function authRequest(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({ detail: res.statusText }));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed: ${res.status}`);
  }
  return data;
}

export async function register(email, password) {
  const data = await authRequest('/auth/register', { email, password });
  setTokens(data);
  return data;
}

export async function login(email, password) {
  const data = await authRequest('/auth/login', { email, password });
  setTokens(data);
  return data;
}

export async function refreshAccessToken() {
  const refresh_token = getRefreshToken();
  if (!refresh_token) {
    throw new Error('No refresh token');
  }
  const data = await authRequest('/auth/refresh', { refresh_token });
  setTokens(data);
  return data;
}

export function logout() {
  clearTokens();
}
