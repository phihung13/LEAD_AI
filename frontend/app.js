import { api, setBase } from './api.js';

/* ----- SVG Icons Dict ----- */
const icons = {
  leads: `<svg viewBox="0 0 24 24"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  chat: `<svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`,
  analytics: `<svg viewBox="0 0 24 24"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  refresh: `<svg viewBox="0 0 24 24"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>`,
  theme: `<svg viewBox="0 0 24 24" id="icon-theme"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`,
  search: `<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>`,
  close: `<svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`,
  send: `<svg viewBox="0 0 24 24"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>`,
  info: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`,
  success: `<svg viewBox="0 0 24 24"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`,
  error: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>`
};

/* --- Global State --- */
const state = { leads: [], filtered: [], activeLead: null, activeChatLead: null };
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '—').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":"&#39;",'"':'&quot;'}[c]));
const initials = name => (name || '?').split(' ').map(w=>w[0]).join('').slice(0,2).toUpperCase();
const fmt = s => esc(s).replace(/\n/g, '<br>');

/* --- Setup Icons --- */
document.querySelectorAll('i.icon').forEach(el => {
  const name = el.getAttribute('data-icon');
  if (icons[name]) el.innerHTML = icons[name];
});

/* --- UI Utilities --- */
function toast(msg, type='info') {
  const container = $('toast-container');
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = `<i>${icons[type] || icons.info}</i><span>${esc(msg)}</span>`;
  container.appendChild(el);
  setTimeout(() => {
    el.classList.add('out');
    el.addEventListener('animationend', () => el.remove());
  }, 3000);
}

function updateThemeIcon(isDark) {
  const el = $('btn-theme');
  if (!el) return;
  el.innerHTML = isDark 
    ? `<i class="icon"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg></i>`
    : `<i class="icon">${icons.theme}</i>`;
}

function toggleTheme() {
  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
  document.documentElement.setAttribute('data-theme', isDark ? 'light' : 'dark');
  updateThemeIcon(!isDark);
}

function badgeHTML(val, type) {
  const v = (val || '').toLowerCase().replace(/ /g, '-');
  if (type === 'label') {
    if (v === 'hot') return `<span class="badge badge-hot">Hot</span>`;
    if (v === 'warm') return `<span class="badge badge-warm">Warm</span>`;
    if (v === 'cold') return `<span class="badge badge-cold">Cold</span>`;
  }
  if (type === 'route') {
    if (v === 'sales') return `<span class="badge badge-sales">Sales</span>`;
    if (v === 'follow-up') return `<span class="badge badge-followup">Follow-up</span>`;
    if (v === 'nurture') return `<span class="badge badge-nurture">Nurture</span>`;
  }
  return `<span class="badge badge-neutral">${esc(val)}</span>`;
}

function getHeatClass(label) {
  if(!label) return 'row-cold';
  const l = label.toLowerCase();
  if(l.includes('hot') || l.includes('đỏ') || l.includes('nóng')) return 'row-hot';
  if(l.includes('warm') || l.includes('cam') || l.includes('ấm')) return 'row-warm';
  return 'row-cold';
}

/* --- API & Render Logic --- */
async function connectApi() {
  const url = $('api-url').value.trim();
  setBase(url);
  const dot = $('api-status');
  dot.className = 'api-status';
  try {
    await api.ping();
    dot.className = 'api-status ok';
    toast('Đã kết nối máy chủ API', 'success');
    loadLeads();
  } catch (err) {
    dot.className = 'api-status';
    toast(`Không thể kết nối API: ${err.message}`, 'error');
  }
}

function renderStats() {
  const leads = state.leads;
  const hot = leads.filter(l => l.label === 'hot').length;
  const sales = leads.filter(l => l.route === 'sales').length;
  const fu = leads.filter(l => ['follow-up','nurture'].includes(l.route)).length;
  
  $('stats-container').innerHTML = `
    <div class="stat-card glass-panel">
      <div class="stat-title">Tổng Leads</div>
      <div class="stat-value">${leads.length}</div>
      <div class="stat-desc">Toàn bộ khách hàng</div>
    </div>
    <div class="stat-card glass-panel">
      <div class="stat-title" style="color: var(--danger)">Hot Leads</div>
      <div class="stat-value" style="color: var(--danger)">${hot}</div>
      <div class="stat-desc">Ưu tiên xử lý cao nhất</div>
    </div>
    <div class="stat-card glass-panel">
      <div class="stat-title" style="color: var(--success)">Chuyển Sales</div>
      <div class="stat-value" style="color: var(--success)">${sales}</div>
      <div class="stat-desc">Luồng chuẩn bị bán hàng</div>
    </div>
    <div class="stat-card glass-panel">
      <div class="stat-title">Nurture / Follow-up</div>
      <div class="stat-value">${fu}</div>
      <div class="stat-desc">Đang duy trì tương tác</div>
    </div>
  `;
  $('nav-count').textContent = leads.length;
}



function renderTable() {
  const tbody = $('table-body');
  const empty = $('table-empty');
  if (state.filtered.length === 0) {
    tbody.innerHTML = '';
    empty.classList.remove('hidden');
    return;
  }
  empty.classList.add('hidden');
  tbody.innerHTML = state.filtered.map(l => {
    const heatClass = getHeatClass(l.label);
    return `
    <div class="lead-row ${heatClass}" data-id="${l.id}">
      <div class="lead-ident">
        <div class="initials">${initials(l.name)}</div>
        <div class="lead-ident-info">
          <strong>${esc(l.name)}</strong>
          <span style="font-family:'Inter'">${esc(l.email)}</span>
        </div>
      </div>
      <div class="lead-attr"><i class="icon" data-icon="leads" style="width:14px;height:14px;vertical-align:-2px;margin-right:6px;opacity:0.5;"></i>${esc(l.company)}</div>
      <div class="lead-attr" title="${esc(l.need)}">${esc(l.need)}</div>
      <div>${badgeHTML(l.label, 'label')}</div>
      <div>${badgeHTML(l.route, 'route')}</div>
      <button class="btn btn-primary btn-chi-tiet" data-id="${l.id}" style="padding: 10px 16px; font-size:13px; width:auto; border-radius:10px;"><i class="icon" data-icon="search" style="width:14px;height:14px;"></i> Xem</button>
    </div>
  `}).join('');
}

function applyFilters() {
  const q = ($('input-search').value || '').toLowerCase();
  const route = $('filter-route').value;
  const status = $('filter-status').value;
  const label = $('filter-label').value;

  state.filtered = state.leads.filter(l => {
    const hay = [l.name, l.email, l.company, l.need, l.next_action, l.assigned_to].filter(Boolean).join(' ').toLowerCase();
    if (q && !hay.includes(q)) return false;
    if (route && l.route !== route) return false;
    if (status && l.status !== status) return false;
    if (label && l.label !== label) return false;
    return true;
  });
  renderTable();
}

async function loadLeads() {
  $('table-body').innerHTML = `<div class="skeleton" style="height:60px; margin: 10px 48px; border-radius:16px;"></div><div class="skeleton" style="height:60px; margin: 10px 48px; border-radius:16px;"></div>`;
  try {
    state.leads = await api.listLeads();
    renderStats();
    applyFilters();
    if($('view-chat').style.display !== 'none') renderChatPageList();
    if($('view-analytics').style.display !== 'none') renderAnalyticsPage();
  } catch (err) {
    $('table-body').innerHTML = '';
    toast(err.message, 'error');
  }
}

/* --- SPA Navigation --- */
function renderChatPageList() {
  const listEl = $('chat-page-list');
  listEl.innerHTML = '';
  if(!state.leads.length) {
     listEl.innerHTML = '<div style="padding:20px;text-align:center;color:var(--text-muted);font-size:13px;">Chưa có khách hàng</div>';
     return;
  }
  
  state.leads.forEach(lead => {
    const heatClass = getHeatClass(lead.label);
    const badgeMap = {
      'Sẵn sàng chốt': '<span style="color:var(--success); font-size:16px;">●</span>',
      'Đang tư vấn': '<span style="color:var(--primary); font-size:16px;">●</span>',
      'Cần gọi lại': '<span style="color:var(--warning); font-size:16px;">●</span>',
      'Không tiềm năng': '<span style="color:var(--danger); font-size:16px;">●</span>'
    };
    const b = badgeMap[lead.status] || '<span style="color:var(--text-muted); font-size:16px;">○</span>';
    
    listEl.insertAdjacentHTML('beforeend', `
      <div class="chat-list-item ${heatClass}" data-id="${lead.id}" style="padding: 12px; border-bottom: 1px solid var(--border-glass); cursor: pointer; display: flex; align-items: center; gap: 10px; transition: background 0.2s;">
         ${b}
         <div style="flex:1; overflow:hidden;">
            <div style="font-size: 13px; font-weight: 600; color: var(--text-main); margin-bottom: 2px;">${esc(lead.name)}</div>
            <div style="font-size: 11px; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${esc(lead.need)}</div>
         </div>
      </div>
    `);
  });
}

function renderAnalyticsPage() {
   const hot = state.leads.filter(l => l.label === 'hot').length;
   const sales = state.leads.filter(l => l.route === 'sales').length;
   $('analytics-total').textContent = state.leads.length;
   $('analytics-hot').textContent = hot;
   $('analytics-sales').textContent = sales;
}

/* --- Modal Logic --- */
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

function updateChatPageUI(lead) {
  state.activeChatLead = lead;
  const autoToggle = $('ai-auto-toggle');
  if (autoToggle) {
    autoToggle.checked = lead.ai_paused !== 1;
  }
  
  $('chat-page-empty').style.display = 'none';
  $('chat-page-active').style.display = 'flex';

  $('chat-page-name').textContent = lead.name || `Tài khoản #${lead.id}`;
  $('chat-page-email').textContent = `${lead.email || '—'} · ${lead.company || 'Cá nhân'}`;
  
  // Update Live Grid Info
  $('chat-info-need').textContent = lead.need || '—';
  $('chat-info-label').innerHTML = badgeHTML(lead.label, 'label');
  $('chat-info-route').innerHTML = badgeHTML(lead.route, 'route');
  $('chat-info-status').textContent = lead.status || '—';
  $('chat-info-next').textContent = lead.next_action || '—';
  $('chat-info-reason').textContent = lead.reason || '—';

  // Chat Summary
  $('chat-page-summary').innerHTML = `<strong>Tóm tắt lý lịch:</strong> ${fmt(lead.chat_summary || 'Chưa có tóm tắt tự động nào.')}`;
  
  // Build Message History
  const history = parseHistory(lead.chat_history);
  const chatBox = $('chat-page-messages');
  const rendered = [];
  history.forEach(m => {
    const userText = (m?.user ?? '').toString().trim();
    const aiText = (m?.ai ?? '').toString().trim();
    if (userText) {
      rendered.push(`
      <div class="msg other">
        <div class="msg-speaker">Khách hàng (${esc(lead.name)})</div>
        <div class="msg-bubble">${fmt(userText)}</div>
      </div>`);
    }
    if (aiText) {
      rendered.push(`
      <div class="msg self">
        <div class="msg-speaker">Sales / AI Auto-Bot</div>
        <div class="msg-bubble">${fmt(aiText)}</div>
      </div>`);
    } else if (userText && lead.ai_paused !== 1) {
      rendered.push(`
      <div class="msg self">
        <div class="msg-speaker">Sales / AI Auto-Bot</div>
        <div class="msg-bubble" style="opacity:0.75;">AI đang trả lời...</div>
      </div>`);
    }
  });
  
  if (rendered.length === 0) {
    chatBox.innerHTML = `<div style="text-align:center; padding: 20px; margin: auto; color: var(--text-muted); font-size:13px;">Chưa có lịch sử giao tiếp với khách hàng. Lịch sử sẽ đồng bộ khi khách hàng nhắn tin.</div>`;
  } else {
    chatBox.innerHTML = rendered.join('');
  }
  chatBox.dataset.historySig = historySig(history, lead.ai_paused === 1);
  chatBox.scrollTop = chatBox.scrollHeight;
}

window.openLead = async function(id) {
  // 1. Switch Active tab in sidebar to 'Chat'
  const navBtns = document.querySelectorAll('.nav-item');
  navBtns.forEach(b => b.classList.remove('active'));
  const chatBtn = Array.from(navBtns).find(b => b.textContent.trim().toLowerCase().includes('chat'));
  if (chatBtn) chatBtn.classList.add('active');

  // 2. Hide all views and show View Chat
  document.querySelectorAll('.view-section').forEach(v => v.style.display = 'none');
  $('view-chat').style.display = 'block';
  document.querySelector('.page-title h1').textContent = 'Trợ lý Tư Vấn & Phân Tích (Chi Tiết)';
  document.querySelector('.page-title p').textContent = 'Xem thông số khoa học chuyên sâu và chat tự động hóa.';
  
  // 3. Render list and highlight item
  renderChatPageList();
  document.querySelectorAll('.chat-list-item').forEach(el => el.style.background = 'transparent');
  const targetItem = Array.from(document.querySelectorAll('.chat-list-item')).find(el => el.dataset.id == id);
  if (targetItem) targetItem.style.background = 'rgba(99,102,241,0.1)';

  // 4. Loading state & fetch data
  $('chat-page-empty').style.display = 'none';
  $('chat-page-active').style.display = 'flex';
  $('chat-page-messages').innerHTML = `<div class="skeleton" style="height:100px; margin-bottom: 20px;"></div><div class="skeleton" style="height:80px; width:70%;"></div>`;
  
  try {
    const lead = await api.getLead(id);
    updateChatPageUI(lead);
  } catch (err) {
    toast(err.message, 'error');
  }
};

async function doProcess() {
  if (!state.activeChatLead) return;
  const btn = $('btn-page-process');
  btn.innerHTML = `<span class="skeleton" style="width:20px;height:20px;border-radius:50%;display:inline-block"></span>`;
  try {
    await api.processLead(state.activeChatLead.id);
    toast('Đã chạy quy trình xử lý luồng thành công!', 'success');
    const updated = await api.getLead(state.activeChatLead.id);
    updateChatPageUI(updated);
    loadLeads();
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    btn.innerHTML = `⚙️ Xử lý (Process)`;
  }
}

async function doAnalyze() {
  if (!state.activeChatLead) return;
  const btn = $('btn-page-analyze');
  btn.innerHTML = `Đang phân tích...`;
  try {
    await api.analyzeLead(state.activeChatLead.id);
    toast('Phân tích AI hoàn thành!', 'success');
    const updated = await api.getLead(state.activeChatLead.id);
    updateChatPageUI(updated);
    loadLeads();
  } catch(err) {
    toast(err.message, 'error');
  } finally {
    btn.innerHTML = `🤖 Phân tích AI`;
  }
}

/* --- Listeners --- */
document.addEventListener('DOMContentLoaded', () => {
  // Theme initialization (Tự động Dark Mode ban đầu)
  document.documentElement.setAttribute('data-theme', 'dark');
  updateThemeIcon(true);

  const themeBtn = $('btn-theme');
  if (themeBtn) {
    themeBtn.addEventListener('click', toggleTheme);
  }

  $('btn-connect').addEventListener('click', connectApi);
  $('api-url').addEventListener('keydown', e => { if(e.key === 'Enter') connectApi(); });
  $('btn-refresh').addEventListener('click', loadLeads);
  
  ['input-search', 'filter-route', 'filter-status', 'filter-label'].forEach(id => {
    $(id).addEventListener('input', applyFilters);
    $(id).addEventListener('change', applyFilters);
  });
  
  $('btn-clear-filters').addEventListener('click', () => {
    $('input-search').value = '';
    $('filter-route').value = '';
    $('filter-status').value = '';
    $('filter-label').value = '';
    applyFilters();
  });

  // Table Delegation
  $('table-body').addEventListener('click', e => {
    const btn = e.target.closest('.btn-chi-tiet');
    if (btn) {
      e.stopPropagation();
      openLead(btn.dataset.id);
      return;
    }
    const row = e.target.closest('.lead-row[data-id]');
    if (row) {
      openLead(row.dataset.id);
    }
  });

  // SPA Navigation
  const navBtns = document.querySelectorAll('.nav-item');
  navBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      navBtns.forEach(b => b.classList.remove('active'));
      const t = e.currentTarget;
      t.classList.add('active');
      const text = t.textContent.trim().toLowerCase();
      
      document.querySelectorAll('.view-section').forEach(v => v.style.display = 'none');
      
      if (text.includes('leads')) {
        $('view-leads').style.display = 'block';
        document.querySelector('.page-title h1').textContent = 'Quản lý Leads';
        document.querySelector('.page-title p').textContent = 'Theo dõi và tương tác với khách hàng tiềm năng';
      } else if (text.includes('chat')) {
        $('view-chat').style.display = 'block';
        document.querySelector('.page-title h1').textContent = 'Trợ lý Tư Vấn & Phân Tích (Chi Tiết)';
        document.querySelector('.page-title p').textContent = 'Xem thông số khoa học chuyên sâu và chat tự động hóa.';
        renderChatPageList();
      } else if (text.includes('phân tích')) {
        $('view-analytics').style.display = 'block';
        document.querySelector('.page-title h1').textContent = 'Báo Cáo Phân Tích';
        document.querySelector('.page-title p').textContent = 'Trang tổng quan dữ liệu khoa học chuyên sâu';
        renderAnalyticsPage();
      }
    });
  });

  // SPA Chat View Logic
  $('chat-page-list').addEventListener('click', async e => {
    const item = e.target.closest('.chat-list-item');
    if(item) {
      document.querySelectorAll('.chat-list-item').forEach(el => el.style.background = 'transparent');
      item.style.background = 'rgba(99,102,241,0.1)';
      
      const id = item.dataset.id;
      $('chat-page-empty').style.display = 'none';
      $('chat-page-active').style.display = 'flex';
      $('chat-page-messages').innerHTML = '<div class="skeleton" style="height:40px; margin-bottom:10px;"></div><div class="skeleton" style="height:40px;width:70%;"></div>';
      
      try {
         const lead = await api.getLead(id);
         updateChatPageUI(lead);
      } catch(err) {
         toast(err.message, 'error');
      }
    }
  });
  
  // Chat buttons events (Now on Page context)
  $('btn-page-analyze').addEventListener('click', doAnalyze);
  $('btn-page-process').addEventListener('click', doProcess);
  
  // Floating Copilot widget toggle
  const copilotBtn = $('btn-floating-copilot');
  const copilotWidget = $('copilot-widget');
  copilotBtn.addEventListener('click', () => {
      if (copilotWidget.style.display === 'none' || copilotWidget.style.display === '') {
         copilotWidget.style.display = 'flex';
         // force reflow
         void copilotWidget.offsetWidth;
         copilotWidget.style.transform = 'translateY(0)';
         copilotWidget.style.opacity = '1';
      } else {
         copilotWidget.style.transform = 'translateY(20px)';
         copilotWidget.style.opacity = '0';
         setTimeout(() => { copilotWidget.style.display = 'none'; }, 300);
      }
  });

  // Insights Drawer Toggle
  $('btn-open-insights')?.addEventListener('click', () => {
     $('drawer-overlay')?.classList.add('open');
     $('chat-details-panel')?.classList.add('open');
  });
  
  const closeInsights = () => {
     $('drawer-overlay')?.classList.remove('open');
     $('chat-details-panel')?.classList.remove('open');
  };
  $('btn-close-insights')?.addEventListener('click', closeInsights);
  $('drawer-overlay')?.addEventListener('click', closeInsights);

  // Omnichannel message intercept & send
  async function sendOmniChat() {
     const input = $('chat-page-input');
     const msg = input.value.trim();
     if(!msg || !state.activeChatLead) return;
     input.value = '';
     input.disabled = true;
     
     try {
       await api.salesMsg(state.activeChatLead.id, msg);
       const updated = await api.getLead(state.activeChatLead.id);
       updateChatPageUI(updated);
     } catch(err) {
       toast(err.message, 'error');
     } finally {
       input.disabled = false;
       input.focus();
     }
  }
  
  // Real-time Polling & AI Toggle
  $('ai-auto-toggle')?.addEventListener('change', async (e) => {
    if(!state.activeChatLead) return;
    try {
      const res = await api.toggleAI(state.activeChatLead.id, !e.target.checked);
      state.activeChatLead.ai_paused = res.ai_paused ? 1 : 0;
      e.target.checked = !res.ai_paused;
      toast(`Chế độ Tự động trả lời AI đã được ${!res.ai_paused ? 'BẬT' : 'TẮT'}.`, 'info');
    } catch(err) {
      toast('Lỗi API: không thể lưu trạng thái AI', 'error');
      e.target.checked = !e.target.checked;
    }
  });

  setInterval(async () => {
    if(!state.activeChatLead) return;
    try {
       const fresh = await api.getLead(state.activeChatLead.id);
       if(!fresh || !fresh.chat_history) return;
       let history;
       try { history = JSON.parse(fresh.chat_history); } catch { return; }
       
       const box = $('chat-page-messages');
       const currentSig = box?.dataset?.historySig || '';
       const freshSig = historySig(history, fresh.ai_paused === 1);
       if (freshSig !== currentSig) updateChatPageUI(fresh);
    } catch(e) {}
  }, 3000);

  $('btn-page-send-chat').addEventListener('click', sendOmniChat);
  $('chat-page-input').addEventListener('keydown', e => { if (e.key === 'Enter') sendOmniChat(); });

  // Internal Copilot logic (mocked logic for standalone usage)
  function sendCopilotChat() {
     const input = $('chat-copilot-input');
     const msg = input.value.trim();
     if(!msg) return;
     input.value = '';
     input.disabled = true;
     const box = $('chat-copilot-messages');
     if(box.querySelector('div[style*="text-align:center"]')) box.innerHTML = '';
     
     box.insertAdjacentHTML('beforeend', `<div class="msg self"><div class="msg-speaker">Bạn (Sales)</div><div class="msg-bubble">${esc(msg)}</div></div><div class="msg other" id="copilot-typing"><div class="msg-bubble">Đang lục tìm hồ sơ...</div></div>`);
     box.scrollTop = box.scrollHeight;
     
     setTimeout(() => {
        $('copilot-typing')?.remove();
        box.insertAdjacentHTML('beforeend', `<div class="msg other"><div class="msg-speaker">Knowledge Bot</div><div class="msg-bubble">🤖 Phản hồi giả lập nội bộ: Nhận được yêu cầu "${esc(msg)}". Thông tin này nằm trong kho dữ liệu KBase-2026.</div></div>`);
        box.scrollTop = box.scrollHeight;
        input.disabled = false;
        input.focus();
     }, 1500);
  }
  
  $('btn-page-send-copilot').addEventListener('click', sendCopilotChat);
  $('chat-copilot-input').addEventListener('keydown', e => { if (e.key === 'Enter') sendCopilotChat(); });

  const toggleBtn = $('btn-toggle-stats');
  if(toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      const stats = $('chat-live-stats');
      const chevron = $('chevron-icon');
      if (stats.style.display === 'none') {
        stats.style.display = 'grid';
        if(chevron) chevron.style.transform = 'rotate(0deg)';
      } else {
        stats.style.display = 'none';
        if(chevron) chevron.style.transform = 'rotate(180deg)';
      }
    });
  }

  connectApi(); // Initial connect
});
