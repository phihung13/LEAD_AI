import { api, setBase } from './api.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '—').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":"&#39;",'"':'&quot;'}[c]));

let currentLeadId = 1;
let isSending = false;
let currentAiPaused = false;
const fmt = s => esc(s).replace(/\n/g, '<br>');

function parseHistory(raw) {
  if (!raw) return [];
  if (Array.isArray(raw)) return raw;
  try { return JSON.parse(raw); } catch { return []; }
}

function historySig(arr, aiPaused) {
  const normalized = (arr || []).map(m => ({
    u: String(m?.user ?? '').trim(),
    a: String(m?.ai ?? '').trim(),
  }));
  return `${JSON.stringify(normalized)}|paused:${aiPaused ? 1 : 0}`;
}

function renderHistory(raw, aiPaused = false) {
  const box = $('chat-messages');
  if (!raw) {
    box.innerHTML = '';
    return;
  }
  const arr = parseHistory(raw);
  box.innerHTML = arr.map(m => `
      ${String(m?.user ?? '').trim() ? `<div class="msg user"><div class="bubble">${fmt(m.user)}</div></div>` : ''}
      ${String(m?.ai ?? '').trim()
        ? `<div class="msg agent"><div class="bubble">${fmt(m.ai)}</div></div>`
        : (String(m?.user ?? '').trim() && !aiPaused ? `<div class="msg agent" style="opacity:0.75;"><div class="bubble">AI đang soạn tin...</div></div>` : '')}
  `).join('');
  box.dataset.historySig = historySig(arr, aiPaused);
  box.scrollTop = box.scrollHeight;
}

async function connect() {
  const url = $('api-url').value.trim();
  const idStr = $('lead-id').value.trim();
  if(!url || !idStr) return;
  setBase(url);
  currentLeadId = parseInt(idStr) || 1;
  const btn = $('btn-connect');
  btn.textContent = '...';
  try {
     const lead = await api.getLead(currentLeadId);
     currentAiPaused = lead.ai_paused === 1;
     renderHistory(lead.chat_history, lead.ai_paused === 1);
     btn.textContent = 'Đã nối';
     btn.style.background = '#10b981';
  } catch(e) {
     alert('Lỗi kết nối: ' + e.message);
     btn.textContent = 'Kết nối';
     btn.style.background = '#3b82f6';
  }
}

async function sendMsg() {
  const input = $('msg-input');
  const msg = input.value.trim();
  if(!msg || isSending) return;

  try {
    const fresh = await api.getLead(currentLeadId);
    if (fresh) currentAiPaused = fresh.ai_paused === 1;
  } catch {}
  
  input.value = '';
  input.disabled = true;
  isSending = true;
  const box = $('chat-messages');
  
  // Add placeholder if empty
  if(box.querySelector('div[style*="text-align:center"]')) box.innerHTML = '';
  
  box.insertAdjacentHTML('beforeend', `
      <div class="msg user">
        <div class="bubble">${fmt(msg)}</div>
      </div>
  `);
  if (!currentAiPaused) {
    box.insertAdjacentHTML('beforeend', `
      <div class="msg agent" id="typing" style="opacity: 0.75;">
        <div class="bubble">AI đang soạn tin...</div>
      </div>
    `);
  }
  box.scrollTop = box.scrollHeight;
  
  try {
    const res = await api.chat(currentLeadId, msg);
    if (typeof res?.ai_paused === 'boolean') {
      currentAiPaused = !!res.ai_paused;
    }
    $('typing')?.remove();
    if (String(res?.reply ?? '').trim()) {
      box.insertAdjacentHTML('beforeend', `
         <div class="msg agent">
           <div class="bubble">${fmt(res.reply)}</div>
         </div>
      `);
    }
    box.scrollTop = box.scrollHeight;
  } catch(e) {
    $('typing')?.remove();
    alert('Lỗi gửi tin nhắn: ' + e.message);
  } finally {
    isSending = false;
    input.disabled = false;
    input.focus();
  }
}

$('btn-connect').addEventListener('click', connect);
$('btn-send').addEventListener('click', sendMsg);
$('msg-input').addEventListener('keydown', e => {
  if(e.key === 'Enter') sendMsg();
});

// Auto connect on start
setTimeout(connect, 500);

// Auto polling
setInterval(async () => {
    if(!currentLeadId || $('btn-connect').textContent !== 'Đã nối' || isSending) return;
    try {
       const fresh = await api.getLead(currentLeadId);
       if(!fresh || !fresh.chat_history) return;
       currentAiPaused = fresh.ai_paused === 1;
       let arr;
       try { arr = JSON.parse(fresh.chat_history); } catch { return; }
       
       const aiPaused = fresh.ai_paused === 1;
       const box = $('chat-messages');
       const currentSig = box?.dataset?.historySig || '';
       const freshSig = historySig(arr, aiPaused);
       if (freshSig !== currentSig) renderHistory(arr, aiPaused);
    } catch(e) {}
}, 3000);

// Clear history button
// Clear history button (single listener)
$('btn-clear-history')?.addEventListener('click', async () => {
  if (!confirm('🗑️ Xóa toàn bộ lịch sử chat? (AI học lại từ đầu, sync lead side)')) return;
  if (!$('btn-connect').textContent.includes('Đã nối') || !currentLeadId) {
    alert('Kết nối trước!');
    return;
  }
  try {
    const btn = $('btn-clear-history');
    btn.disabled = true;
    btn.innerHTML = '⏳';
    await api.clearChatHistory(currentLeadId);
    $('chat-messages').innerHTML = '<div style="text-align:center; padding:20px; color:#10b981; font-size:14px;">✅ Đã reset! Bắt đầu mới.</div>';
    alert('Xóa OK! Refresh lead nếu test 2 bên.');
  } catch(e) {
    alert('Lỗi: ' + e.message);
    console.error(e);
  } finally {
    $('btn-clear-history').disabled = false;
    $('btn-clear-history').innerHTML = '🗑️';
  }
});


