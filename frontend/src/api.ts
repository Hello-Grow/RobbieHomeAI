const serverHost = window.location.hostname === 'localhost' ? 'localhost' : window.location.hostname;
const base = import.meta.env.VITE_HOME_AI_URL || `http://${serverHost}:8000`;
export const key = () => localStorage.getItem('home-ai-key') || '';
export const api = async (path: string, options: RequestInit = {}) => {
  const r = await fetch(base + path, { ...options, headers: {'X-API-Key':key(), 'Content-Type':'application/json', ...(options.headers || {})} });
  if (!r.ok) throw new Error((await r.json().catch(()=>({detail:r.statusText}))).detail || r.statusText); return r.json();
};
