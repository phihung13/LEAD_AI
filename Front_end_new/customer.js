import { api, setBase } from './api.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '—').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":"&#39;",'"':'&quot;'}[c]));

let currentLeadId = 1;

function renderHistory(raw) {
  const box = $('chat-messages');
  if (!raw) {
    box.innerHTML = '';
    return;
  }
  let arr;
  try { arr = typeof raw === 'string' ? JSON.parse(raw) : raw; } catch { return; }
  box.innerHTML = arr.map(m => `
      <div class="msg user">
        <div class="bubble">${esc(m.user)}</div>
      </div>
      <div class="msg agent">
        <div class="bubble">${esc(m.ai)}</div>
      </div>
  `).join('');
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
     renderHistory(lead.chat_history);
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
  if(!msg) return;
  
  input.value = '';
  input.disabled = true;
  const box = $('chat-messages');
  
  // Add placeholder if empty
  if(box.querySelector('div[style*="text-align:center"]')) box.innerHTML = '';
  
  box.insertAdjacentHTML('beforeend', `
      <div class="msg user">
        <div class="bubble">${esc(msg)}</div>
      </div>
      <div class="msg agent" id="typing" style="opacity: 0.5;">
        <div class="bubble">Đang phản hồi...</div>
      </div>
  `);
  box.scrollTop = box.scrollHeight;
  
  try {
    const res = await api.chat(currentLeadId, msg);
    $('typing')?.remove();
    box.insertAdjacentHTML('beforeend', `
       <div class="msg agent">
         <div class="bubble">${esc(res.reply)}</div>
       </div>
    `);
    box.scrollTop = box.scrollHeight;
  } catch(e) {
    $('typing')?.remove();
    alert('Lỗi gửi tin nhắn: ' + e.message);
  } finally {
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
