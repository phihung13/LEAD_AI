import { api, setBase } from './api.js';
const state = { leads: [], filtered: [], activeLead: null };
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '—').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function initials(name) { return (name || '?').split(' ').map(w => w[0]).join('').slice(0,2).toUpperCase(); }
function badgeLabel(val, type) {
  const v = (val || '').toLowerCase().replace(/ /g, '-');
  if (type === 'label') {
    if (v === 'hot') return `<span class="badge badge-hot"><span class="badge-dot"></span>Hot</span>`;
    if (v === 'warm') return `<span class="badge badge-warm"><span class="badge-dot"></span>Warm</span>`;
    if (v === 'cold') return `<span class="badge badge-cold"><span class="badge-dot"></span>Cold</span>`;
  }
  if (type === 'route') {
    if (v === 'sales') return `<span class="badge badge-sales">Sales</span>`;
    if (v === 'follow-up') return `<span class="badge badge-followup">Follow-up</span>`;
    if (v === 'nurture') return `<span class="badge badge-nurture">Nurture</span>`;
  }
  return `<span class="badge badge-neutral">${esc(val)}</span>`;
}
function toast(msg, type='info') {
  const wrap = $('toast-stack'); const el = document.createElement('div');
  el.className = `toast toast-${type}`; const icons = { success:'✓', error:'✕', info:'ℹ' };
  el.innerHTML = `<span>${icons[type]||'ℹ'}</span><span>${esc(msg)}</span>`; wrap.appendChild(el);
  setTimeout(() => { el.classList.add('out'); el.addEventListener('animationend', () => el.remove()); }, 3000);
}
function showSkeleton() {
  const rows = Array.from({length:6},()=>`<tr>${Array.from({length:8},()=>`<td><div class="skeleton" style="height:18px;width:${60+Math.random()*40}%;border-radius:6px;"></div></td>`).join('')}</tr>`).join('');
  $('leadRows').innerHTML = rows;
}
function renderStats(leads) {
  const hot = leads.filter(l => l.label === 'hot').length;
  const sales = leads.filter(l => l.route === 'sales').length;
  const fu = leads.filter(l => l.route === 'follow-up').length;
  const nurture = leads.filter(l => l.route === 'nurture').length;
  $('stats-grid').innerHTML = `
    <div class="card stat-card"><div class="stat-label">Tổng leads</div><div class="stat-value">${leads.length}</div><div class="stat-delta">Tổng cộng trong hệ thống</div></div>
    <div class="card stat-card"><div class="stat-label">Hot leads</div><div class="stat-value" style="color:var(--color-hot)">${hot}</div><div class="stat-delta up">Cần xử lý ngay</div></div>
    <div class="card stat-card"><div class="stat-label">Sales route</div><div class="stat-value" style="color:var(--color-sales)">${sales}</div><div class="stat-delta">Đang chuyển cho Sales</div></div>
    <div class="card stat-card"><div class="stat-label">Follow-up / Nurture</div><div class="stat-value">${fu+nurture}</div><div class="stat-delta">Cần theo dõi tiếp</div></div>`;
  $('nav-badge').textContent = leads.length;
}
function applyFilters() {
  const q = ($('searchInput').value || '').toLowerCase();
  const route = $('routeFilter').value, status = $('statusFilter').value, label = $('labelFilter').value;
  state.filtered = state.leads.filter(l => {
    const hay = [l.name,l.email,l.company,l.need,l.next_action,l.assigned_to].filter(Boolean).join(' ').toLowerCase();
    if (q && !hay.includes(q)) return false;
    if (route && l.route !== route) return false;
    if (status && l.status !== status) return false;
    if (label && l.label !== label) return false;
    return true;
  });
  renderTable(); $('tableInfo').textContent = `${state.filtered.length} / ${state.leads.length} leads`;
}
function renderTable() {
  const rows = $('leadRows');
  if (!state.filtered.length) {
    rows.innerHTML = `<tr><td colspan="8"><div class="empty-state"><div class="empty-icon"><svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></div><h3>Không tìm thấy lead nào</h3><p>Thử thay đổi bộ lọc hoặc từ khóa tìm kiếm.</p></div></td></tr>`;
    return;
  }
  rows.innerHTML = state.filtered.map(l => `
    <tr class="clickable-row" data-id="${l.id}">
      <td><div class="lead-name-cell"><div class="lead-avatar">${initials(l.name)}</div><div><div class="lead-name">${esc(l.name)}</div><div class="lead-email">${esc(l.email)}</div></div></div></td>
      <td>${esc(l.company)}</td>
      <td><div class="need-text" title="${esc(l.need)}">${esc(l.need)}</div></td>
      <td>${badgeLabel(l.label,'label')}</td>
      <td>${badgeLabel(l.route,'route')}</td>
      <td><span class="badge badge-neutral" style="font-size:11px">${esc(l.status)}</span></td>
      <td style="font-size:var(--text-xs);color:var(--color-text-muted);max-width:200px">${esc(l.next_action)}</td>
      <td><div class="row-actions">
        <button class="btn-icon" title="Xem chi tiết" onclick="openLead(${l.id},event)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg></button>
        <button class="btn-icon" title="Process" onclick="doProcess(${l.id},event)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg></button>
      </div></td>
    </tr>`).join('');
}
async function loadLeads() {
  showSkeleton(); $('tableInfo').textContent = 'Đang tải...';
  try { state.leads = await api.listLeads(); renderStats(state.leads); applyFilters(); }
  catch(err) { $('leadRows').innerHTML = `<tr><td colspan="8"><div class="empty-state"><h3>Không tải được dữ liệu</h3><p>${esc(err.message)}</p></div></td></tr>`; toast(err.message,'error'); }
}
function parseHistory(raw) { if (!raw) return []; if (Array.isArray(raw)) return raw; try { return JSON.parse(raw); } catch { return []; } }
function renderModal(lead) {
  state.activeLead = lead; $('modal-overlay').style.display = 'flex';
  $('modal-lead-name').textContent = lead.name || `Lead #${lead.id}`;
  $('modal-lead-sub').textContent = `${lead.email||'—'} · ${lead.company||'—'}`;
  $('modal-need').textContent = lead.need || '—';
  $('modal-label').innerHTML = badgeLabel(lead.label,'label');
  $('modal-route').innerHTML = badgeLabel(lead.route,'route');
  $('modal-status').textContent = lead.status || '—';
  $('modal-next-action').textContent = lead.next_action || '—';
  $('modal-reason').textContent = lead.reason || '—';
  $('modal-assigned').textContent = lead.assigned_to || '—';
  $('modal-summary').textContent = lead.chat_summary || 'Chưa có summary.';
  const history = parseHistory(lead.chat_history); const chatBox = $('modal-chat-history');
  chatBox.innerHTML = !history.length ? '<div style="color:var(--color-text-faint);font-size:var(--text-sm);text-align:center;padding:var(--space-6)">Chưa có lịch sử chat.</div>' : history.map(m => `<div><div class="chat-speaker">User</div><div class="chat-bubble user">${esc(m.user)}</div></div><div><div class="chat-speaker">AI</div><div class="chat-bubble ai">${esc(m.ai)}</div></div>`).join('');
  chatBox.scrollTop = chatBox.scrollHeight;
}
async function openLead(id, e) { if (e) e.stopPropagation(); try { renderModal(await api.getLead(id)); } catch(err) { toast(err.message,'error'); } }
async function doProcess(id, e) {
  if (e) e.stopPropagation();
  try { await api.processLead(id); toast('Lead đã được process!','success'); await loadLeads(); if (state.activeLead?.id === id) renderModal(await api.getLead(id)); }
  catch(err) { toast(err.message,'error'); }
}
async function doAnalyze() {
  if (!state.activeLead) return;
  try { await api.analyzeLead(state.activeLead.id); toast('Đã analyze lead!','success'); renderModal(await api.getLead(state.activeLead.id)); await loadLeads(); }
  catch(err) { toast(err.message,'error'); }
}
async function sendChat() {
  const input = $('chat-msg-input'); const msg = input.value.trim(); if (!msg || !state.activeLead) return;
  input.value = ''; input.disabled = true; const chatBox = $('modal-chat-history');
  chatBox.insertAdjacentHTML('beforeend', `<div><div class="chat-speaker">User</div><div class="chat-bubble user">${esc(msg)}</div></div><div id="ai-pending"><div class="chat-speaker">AI</div><div class="chat-bubble ai"><span class="skeleton" style="display:inline-block;width:120px;height:14px;border-radius:4px;"></span></div></div>`);
  chatBox.scrollTop = chatBox.scrollHeight;
  try {
    const res = await api.chat(state.activeLead.id, msg); document.getElementById('ai-pending')?.remove();
    chatBox.insertAdjacentHTML('beforeend', `<div><div class="chat-speaker">AI</div><div class="chat-bubble ai">${esc(res.reply)}</div></div>`);
    chatBox.scrollTop = chatBox.scrollHeight; state.activeLead = await api.getLead(state.activeLead.id); await loadLeads();
  } catch(err) { document.getElementById('ai-pending')?.remove(); toast(err.message,'error'); }
  finally { input.disabled = false; input.focus(); }
}
function initTheme() { const d = matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'; document.documentElement.setAttribute('data-theme', d); updateThemeIcon(d); }
function toggleTheme() { const curr = document.documentElement.getAttribute('data-theme') || 'light'; const next = curr === 'dark' ? 'light' : 'dark'; document.documentElement.setAttribute('data-theme', next); updateThemeIcon(next); }
function updateThemeIcon(theme) {
  const btn = $('theme-btn'); if (!btn) return;
  btn.innerHTML = theme === 'dark'
    ? `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>`
    : `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;
}
async function connectApi() {
  const url = $('api-url-input').value.trim(); setBase(url); const dot = $('api-dot'); const sub = $('api-sub'); dot.className = 'api-dot'; sub.textContent = 'Đang kiểm tra...';
  try { const r = await api.ping(); dot.className = 'api-dot connected'; sub.textContent = `Kết nối OK · ${r.message || 'FastAPI online'}`; toast('API kết nối thành công!','success'); loadLeads(); }
  catch(err) { dot.className = 'api-dot error'; sub.textContent = `Lỗi: ${err.message}`; toast('Không kết nối được API','error'); }
}
window.openLead = openLead; window.doProcess = doProcess;
document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  $('theme-btn')?.addEventListener('click', toggleTheme);
  $('connect-btn')?.addEventListener('click', connectApi);
  $('refresh-btn')?.addEventListener('click', loadLeads);
  $('clear-filters')?.addEventListener('click', () => { ['searchInput','routeFilter','statusFilter','labelFilter'].forEach(id => { $(id).value = ''; }); applyFilters(); });
  ['searchInput','routeFilter','statusFilter','labelFilter'].forEach(id => { $(id)?.addEventListener('input', applyFilters); $(id)?.addEventListener('change', applyFilters); });
  $('api-url-input')?.addEventListener('keydown', e => { if (e.key === 'Enter') connectApi(); });
  $('hamburger')?.addEventListener('click', () => { $('sidebar').classList.toggle('open'); $('sidebar-overlay').classList.toggle('open'); });
  $('sidebar-overlay')?.addEventListener('click', () => { $('sidebar').classList.remove('open'); $('sidebar-overlay').classList.remove('open'); });
  $('modal-overlay')?.addEventListener('click', e => { if (e.target === $('modal-overlay')) $('modal-overlay').style.display = 'none'; });
  $('modal-close')?.addEventListener('click', () => { $('modal-overlay').style.display = 'none'; });
  $('btn-process')?.addEventListener('click', () => { if (state.activeLead) doProcess(state.activeLead.id); });
  $('btn-analyze')?.addEventListener('click', doAnalyze);
  $('chat-send-btn')?.addEventListener('click', sendChat);
  $('chat-msg-input')?.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat(); } });
  $('leadRows')?.addEventListener('click', e => { const row = e.target.closest('tr[data-id]'); if (row && !e.target.closest('button')) openLead(Number(row.dataset.id)); });
  connectApi();
});
