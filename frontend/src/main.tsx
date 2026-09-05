import { FormEvent, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api, key, streamChat } from './api';
import './styles.css';

type NotificationItem = { id:number; source:string; sender:string; title:string; body:string; timestamp:string };
type Task = { id:number; title:string; due_at:string | null; completed:boolean };
type Briefing = { prose:string };
type GmailStatus = { configured:boolean; connected:boolean; email:string | null };

function App() {
  const [apiKey, setApiKey] = useState(key()); const [draftKey, setDraftKey] = useState('');
  const [items, setItems] = useState<NotificationItem[]>([]); const [devices, setDevices] = useState<any[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]); const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [capture, setCapture] = useState(''); const [dueAt, setDueAt] = useState('');
  const [prompt, setPrompt] = useState(''); const [answer, setAnswer] = useState('');
  const [error, setError] = useState(''); const [generating, setGenerating] = useState(false);
  const [listening, setListening] = useState(false); const [speaking, setSpeaking] = useState(false); const [voiceReplies, setVoiceReplies] = useState(true);
  const [gmail, setGmail] = useState<GmailStatus | null>(null); const [gmailMessage, setGmailMessage] = useState('');
  const recognition = useRef<any>(null);

  const refresh = async () => { try {
    const [notifications, registeredDevices, openTasks, today, gmailStatus] = await Promise.all([api('/api/notifications'), api('/api/devices'), api('/api/tasks'), api('/api/briefing/today'), api('/api/integrations/email/gmail/status')]);
    setItems(notifications); setDevices(registeredDevices); setTasks(openTasks); setBriefing(today); setGmail(gmailStatus); setError('');
  } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not connect'); } };
  useEffect(() => { if (apiKey) refresh(); }, [apiKey]);

  const addTask = async (event: FormEvent) => { event.preventDefault(); if (!capture.trim()) return; try {
    await api('/api/tasks', {method:'POST', body:JSON.stringify({title:capture.trim(), due_at:dueAt || null})}); setCapture(''); setDueAt(''); await refresh();
  } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to save task'); } };
  const completeTask = async (id: number) => { try { await api(`/api/tasks/${id}/complete`, {method:'POST'}); await refresh(); } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to update task'); } };
  const speak = (text: string) => { if (!('speechSynthesis' in window) || !text) return; window.speechSynthesis.cancel(); const utterance=new SpeechSynthesisUtterance(text); utterance.rate=.98; utterance.onstart=()=>setSpeaking(true); utterance.onend=utterance.onerror=()=>setSpeaking(false); window.speechSynthesis.speak(utterance); };
  const chat = async (spokenPrompt?: string) => { const message=spokenPrompt || prompt; if (!message || generating) return; try { setGenerating(true); setAnswer(''); const reader=(await streamChat(message)).getReader(); const decoder=new TextDecoder(); let fullAnswer=''; while(true) { const {value,done}=await reader.read(); if(done) break; const chunk=decoder.decode(value,{stream:true}); fullAnswer+=chunk; setAnswer(previous=>previous+chunk); } if (voiceReplies) speak(fullAnswer); } catch(reason) { setAnswer(reason instanceof Error ? reason.message : 'Unable to reach Home AI.'); } finally { setGenerating(false); } };
  const toggleListening = () => { if (listening) { recognition.current?.stop(); return; } const SpeechRecognition=(window as any).SpeechRecognition || (window as any).webkitSpeechRecognition; if (!SpeechRecognition) { setError('Voice input is not supported by this browser. Try Chrome or Safari on a phone.'); return; } const nextRecognition=new SpeechRecognition(); recognition.current=nextRecognition; nextRecognition.lang=navigator.language || 'en-US'; nextRecognition.interimResults=true; nextRecognition.continuous=false; nextRecognition.onstart=()=>setListening(true); nextRecognition.onend=()=>setListening(false); nextRecognition.onerror=()=>{setListening(false);setError('I could not hear that. Check microphone permission and try again.');}; nextRecognition.onresult=(event: any)=>{const text=Array.from(event.results).map((result: any)=>result[0].transcript).join('');setPrompt(text);if(event.results[event.results.length-1].isFinal){nextRecognition.stop();void chat(text);}}; nextRecognition.start(); };
  const connectGmail = async () => { if (window.location.hostname !== 'localhost') { setGmailMessage('For security, open the dashboard on the Surface at localhost:5173 to authorize Gmail.'); return; } try { const {authorization_url}=await api('/api/integrations/email/gmail/connect'); window.location.assign(authorization_url); } catch(reason) { setGmailMessage(reason instanceof Error ? reason.message : 'Unable to start Gmail connection.'); } };
  const syncGmail = async () => { try { const result=await api('/api/integrations/email/gmail/sync',{method:'POST'}); setGmailMessage(`Synced ${result.messages_seen} recent emails; added ${result.notifications_added} new inbox items.`); await refresh(); } catch(reason) { setGmailMessage(reason instanceof Error ? reason.message : 'Gmail sync failed.'); } };

  if (!apiKey) return <main className="login"><h1>HOME AI</h1><p>Your private home assistant</p><input type="password" placeholder="Server API key" value={draftKey} onChange={event=>setDraftKey(event.target.value)}/><button onClick={()=>{localStorage.setItem('home-ai-key',draftKey);setApiKey(draftKey)}}>Connect</button></main>;
  const openTasks=tasks.filter(task=>!task.completed);
  return <main><header><div><small>LOCAL-FIRST PERSONAL ASSISTANT</small><h1>HOME AI</h1></div><div className="status"><i/> Server online · {devices.length} devices</div></header>{error&&<p className="error">{error}</p>}
    <section className="grid"><article className="today"><h2>Today</h2><p className="briefing">{briefing?.prose||'Loading your briefing…'}</p><h3>Upcoming tasks</h3>{openTasks.length?openTasks.slice(0,4).map(task=><p className="task-row" key={task.id}><button className="check" onClick={()=>completeTask(task.id)} aria-label={`Complete ${task.title}`}>✓</button><span>{task.title}{task.due_at&&<small>Due {new Date(task.due_at).toLocaleString()}</small>}</span></p>):<p className="empty">Nothing scheduled. Capture your first task below.</p>}</article>
      <article className="chat"><div className="chat-title"><h2>Ask Home AI</h2><button className="voice-toggle" onClick={()=>setVoiceReplies(enabled=>!enabled)} aria-pressed={voiceReplies}>{voiceReplies?'Voice replies on':'Voice replies off'}</button></div>{generating&&<div className="generating"><span className="spinner"/> Generating response…</div>}{speaking&&<div className="generating"><span className="sound-bars"/> Speaking…</div>}<p className="answer">{answer||(!generating&&'Ask about your day, devices, Slack, Discord, or email.')}</p><div className="chat-controls"><input value={prompt} disabled={generating} onChange={event=>setPrompt(event.target.value)} onKeyDown={event=>event.key==='Enter'&&chat()} placeholder={listening?'Listening…':'Ask or tap the microphone'}/><button className="mic" disabled={generating} onClick={toggleListening} aria-label={listening?'Stop listening':'Speak to Home AI'} aria-pressed={listening}>{listening?'■':'●'}</button><button disabled={generating} onClick={()=>chat()}>{generating?'Thinking…':'Send'}</button></div>{answer&&<button className="read-aloud" onClick={()=>speak(answer)}>↗ Read aloud</button>}</article>
      <article><h2>Devices</h2>{devices.map(device=><p key={device.id}><b>{device.name}</b><br/><span>{device.operating_system} · seen {new Date(device.last_seen).toLocaleString()}</span></p>)}{!devices.length&&<p>Register an agent to see devices.</p>}</article></section>
    <section className="capture-panel"><div><small>QUICK CAPTURE</small><h2>What do you need to remember?</h2></div><form onSubmit={addTask}><input value={capture} onChange={event=>setCapture(event.target.value)} placeholder="e.g. Finish biology worksheet"/><input className="due" type="datetime-local" value={dueAt} onChange={event=>setDueAt(event.target.value)} aria-label="Optional due date"/><button>Add task</button></form></section>
    <section className="integration-panel"><div><small>READ-ONLY INTEGRATION</small><h2>Gmail</h2><p>{gmail?.connected ? `Connected as ${gmail.email}.` : gmail?.configured ? 'Connect Gmail to bring recent Inbox messages here.' : 'Set up your Google OAuth client on the Surface first.'}</p>{gmailMessage&&<p className="integration-message">{gmailMessage}</p>}</div>{gmail?.connected?<button onClick={syncGmail}>Sync Gmail</button>:<button disabled={!gmail?.configured} onClick={connectGmail}>Connect Gmail</button>}</section>
    <section><div className="section-head"><h2>Unified inbox</h2><button onClick={refresh}>Refresh</button></div><nav>All · Important · Email · Slack · Discord · Unread</nav>{items.map(item=><article className="notice" key={item.id}><b className={'tag '+item.source}>{item.source}</b><div><strong>{item.title}</strong><p>{item.sender} · {item.body}</p></div><time>{new Date(item.timestamp).toLocaleString()}</time></article>)}{!items.length&&<p className="empty">No notifications yet. Connect an authorized integration or add a system notification.</p>}</section></main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
