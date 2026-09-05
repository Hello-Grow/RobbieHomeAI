const serverHost = window.location.hostname === 'localhost' ? 'localhost' : window.location.hostname;
const base = import.meta.env.VITE_HOME_AI_URL || `http://${serverHost}:8000`;
export const key = () => localStorage.getItem('home-ai-key') || '';
export const api = async (path: string, options: RequestInit = {}) => {
  const r = await fetch(base + path, { ...options, headers: {'X-API-Key':key(), 'Content-Type':'application/json', ...(options.headers || {})} });
  if (!r.ok) throw new Error((await r.json().catch(()=>({detail:r.statusText}))).detail || r.statusText); return r.json();
};

export const streamChat = async (message: string) => {
  const response = await fetch(base + '/api/chat/stream', {method:'POST', headers:{'X-API-Key':key(), 'Content-Type':'application/json'}, body:JSON.stringify({message})});
  if (!response.ok || !response.body) throw new Error((await response.text()) || response.statusText);
  return response.body;
};

export const synthesizeVoice = async (text: string, voice: string, signal?: AbortSignal) => {
  const response = await fetch(base + '/api/voice/speak', {method:'POST', headers:{'X-API-Key':key(), 'Content-Type':'application/json'}, body:JSON.stringify({text, voice, speed:1.12}), signal});
  if (!response.ok) throw new Error(await response.text());
  return response.blob();
};
