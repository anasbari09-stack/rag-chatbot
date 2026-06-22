/* ═══════════════════════════════════════════════════════════════
   OMNIA Assistant — chat.js
   
   ARCHITECTURE: Single state object + dedicated render functions.
   All DOM mutations go through functions. No DOM reading for state.
   
   API CONTRACT (must match chatbot/urls.py exactly):
   POST   /api/chat/                             → send message
   GET    /api/conversations/                    → list conversations
   GET    /api/conversations/{id}/messages/      → conversation history
   DELETE /api/conversations/{id}/              → delete conversation
   PATCH  /api/conversations/{id}/rename/       → rename (requires backend addition)
   GET    /api/auth/profile/                    → get user info
   POST   /api/auth/logout/                     → logout
   ═══════════════════════════════════════════════════════════════ */

/* ── Application State ────────────────────────────────────────
   WHY ONE OBJECT: If state is scattered across DOM elements,
   reading state means querying the DOM. That couples your logic
   to your HTML structure — fragile. One object = one place to look.
   ──────────────────────────────────────────────────────────── */
const state = {
  currentConversationId:    null,  // which conversation is open
  currentConversationTitle: null,  // for header display
  isSending:                false, // prevents duplicate sends
  username:                 null,  // logged-in user's name
  sidebarOpen:              true,  // sidebar visibility
  theme:                    localStorage.getItem('theme') || 'dark',
  pendingDeleteId:          null   // id waiting for modal confirmation
};

/* ── Bootstrap ────────────────────────────────────────────────
   DOMContentLoaded fires when HTML is parsed but BEFORE images load.
   Always initialize here. Using window.onload would delay startup
   until every image on the page finishes downloading.
   ──────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
  applyTheme(state.theme, false);
  await initApp();
});

async function initApp() {
  const profile = await fetchProfile();
  /*
    If profile call returns null (401 or network error),
    send user to login immediately. Don't try to render a broken UI.
  */
  if (!profile) { window.location.href = '/login/'; return; }

  state.username = profile.username;

  /* Update all places that show the username */
  document.getElementById('headerUsername').textContent     = profile.username;
  document.getElementById('userAvatarInitials').textContent = profile.username.slice(0, 2).toUpperCase();
  document.getElementById('sidebarUsername').textContent    = profile.username;

  /* Restore sidebar state from previous session */
  const isMobile = window.innerWidth <= 768;
  const saved    = localStorage.getItem('sidebarOpen');
  state.sidebarOpen = isMobile ? false : (saved !== 'false');
  applySidebarState(false); /* false = no animation on initial load */

  await loadConversations();
  setupTextarea();
  setupKeyboard();
  setupDeleteModal();
}

/* ── API Wrapper ──────────────────────────────────────────────
   WHY WRAP FETCH:
   Every API call needs the same 3 things:
   1. credentials: 'same-origin' — sends the session cookie
      WITHOUT THIS, every request returns 401. Most common fetch bug.
   2. Content-Type header — tells Django to parse body as JSON
   3. 401 handling — redirect to login if session expired

   Centralizing this means: change it once, applies everywhere.
   If you add a CSRF token later, you add it here, not in 10 places.
   ──────────────────────────────────────────────────────────── */
async function apiCall(url, options = {}) {
  const response = await fetch(url, {
    credentials: 'same-origin',
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    }
  });

  if (response.status === 401) {
    /*
      Session expired mid-session. Redirect cleanly.
      Return null so the caller knows the call didn't complete.
    */
    window.location.href = '/login/';
    return null;
  }

  return response;
}

async function fetchProfile() {
  try {
    const r = await apiCall('/api/auth/profile/');
    return (r && r.ok) ? r.json() : null;
  } catch {
    return null;
  }
}

/* ── Theme ────────────────────────────────────────────────────
   ONE ATTRIBUTE CHANGE on <html> cascades through the entire
   CSS variable system. No JavaScript touches individual element colors.
   The CSS [data-theme="light"] block redefines all variables.
   ──────────────────────────────────────────────────────────── */
function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('theme', theme);

  const icon = document.getElementById('themeIcon');
  if (!icon) return;

  /* Swap icon to reflect current theme */
  icon.innerHTML = theme === 'light'
    ? `<svg viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`
    : `<svg viewBox="0 0 24 24">
        <circle cx="12" cy="12" r="5"/>
        <line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/>
        <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/>
        <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
        <line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/>
        <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/>
        <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
      </svg>`;
}

function toggleTheme() {
  applyTheme(state.theme === 'dark' ? 'light' : 'dark');
}

/* ── Sidebar ──────────────────────────────────────────────────
   The sidebar uses CSS transform: translateX() — GPU-accelerated.
   The main area uses margin-left — triggers layout but acceptable
   because it's a one-time transition, not a continuous animation.
   ──────────────────────────────────────────────────────────── */
function toggleSidebar() {
  state.sidebarOpen = !state.sidebarOpen;
  localStorage.setItem('sidebarOpen', state.sidebarOpen);
  applySidebarState(true);
}

function applySidebarState(animate) {
  const sidebar  = document.getElementById('sidebar');
  const main     = document.getElementById('mainArea');
  const toggle   = document.getElementById('sidebarToggle');
  const backdrop = document.getElementById('sidebarBackdrop');
  const header   = document.getElementById('header');
  const isMobile = window.innerWidth <= 768;

  if (!animate) {
    /*
      Disable transitions for initial page load.
      Without this, the sidebar slides in from the left on every page load
      instead of appearing instantly in its saved position.
      requestAnimationFrame re-enables transitions after the browser
      has painted the initial position — no flash, no slide.
    */
    sidebar.style.transition = 'none';
    main.style.transition    = 'none';
    requestAnimationFrame(() => {
      sidebar.style.transition = '';
      main.style.transition    = '';
    });
  }

  if (isMobile) {
    /* On mobile: sidebar overlays, never pushes content */
    sidebar.classList.toggle('mobile-open', state.sidebarOpen);
    backdrop.classList.toggle('visible', state.sidebarOpen);
    main.style.marginLeft = '0';
  } else {
    /* On desktop: sidebar pushes content */
    sidebar.classList.toggle('collapsed', !state.sidebarOpen);
    main.classList.toggle('sidebar-collapsed', !state.sidebarOpen);
    backdrop.classList.remove('visible');
  }

  /* Floating toggle: only show when sidebar is hidden */
  toggle.classList.toggle('visible', !state.sidebarOpen);
  /* Header padding: tighter when sidebar is open (sidebar takes the space) */
  header.classList.toggle('sidebar-open', state.sidebarOpen && !isMobile);
}

function closeSidebarMobile() {
  if (window.innerWidth <= 768) {
    state.sidebarOpen = false;
    applySidebarState(true);
  }
}

window.addEventListener('resize', () => {
  /* When browser resizes from mobile to desktop, close any mobile backdrop */
  if (window.innerWidth > 768) {
    document.getElementById('sidebarBackdrop').classList.remove('visible');
  }
});

/* ── Conversations ────────────────────────────────────────────
   API RESPONSE SHAPE (from conversations_view in views.py):
   {
     "conversations": [
       { id, title, created_at, message_count,
         last_message_preview, last_message_role }
     ]
   }
   ──────────────────────────────────────────────────────────── */
async function loadConversations() {
  const list = document.getElementById('convList');

  /* Show skeleton loaders while fetching — perceived performance */
  list.innerHTML = `
    <div class="skeleton" style="margin:.5rem .4rem 5px"></div>
    <div class="skeleton sm" style="margin:0 .4rem 5px;width:72%"></div>
    <div class="skeleton sm" style="margin:0 .4rem 5px;width:88%"></div>
  `;

  try {
    const r = await apiCall('/api/conversations/');
    if (!r || !r.ok) {
      list.innerHTML = '<div class="conv-empty">Erreur de chargement</div>';
      return;
    }
    const data = await r.json();
    renderConversationList(data.conversations);
  } catch {
    list.innerHTML = '<div class="conv-empty">Erreur de chargement</div>';
  }
}

function renderConversationList(conversations) {
  const list = document.getElementById('convList');

  if (!conversations.length) {
    list.innerHTML = `
      <div class="conv-empty">
        <div class="conv-empty-icon">
          <svg viewBox="0 0 24 24" fill="none" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
          </svg>
        </div>
        Aucune conversation.<br>Commencez à poser une question !
      </div>`;
    return;
  }

  const chatSvg  = `<svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`;
  const editSvg  = `<svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>`;
  const trashSvg = `<svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`;

  list.innerHTML = `
    <div class="conv-group-label">Récent</div>
    ${conversations.map(c => `
      <div class="conv-item ${c.id === state.currentConversationId ? 'active' : ''}"
           data-conv-id="${c.id}"
           onclick="openConversation(${c.id}, this)">
        <div class="conv-icon">${chatSvg}</div>
        <div class="conv-text">
          <div class="conv-title-text" title="${escapeHtml(c.title)}">${escapeHtml(c.title)}</div>
          <div class="conv-meta">${c.message_count} message${c.message_count !== 1 ? 's' : ''}</div>
        </div>
        <div class="conv-actions" onclick="event.stopPropagation()">
          <button class="conv-action-btn" title="Renommer" onclick="startRename(${c.id}, this)">${editSvg}</button>
          <button class="conv-action-btn danger" title="Supprimer" onclick="openDeleteModal(${c.id})">${trashSvg}</button>
        </div>
      </div>
    `).join('')}
  `;
}

/* ── Open Conversation ────────────────────────────────────────
   API RESPONSE SHAPE (from conversation_detail_view in views.py):
   {
     "conversation": { id, title, created_at, message_count },
     "messages": [{ id, role, content, created_at, chunks_retrieved }]
   }
   ──────────────────────────────────────────────────────────── */
async function openConversation(id, itemEl) {
  /* Guard: clicking already-open conversation does nothing */
  if (id === state.currentConversationId &&
      !document.getElementById('messagesContainer').classList.contains('hidden')) return;

  /* Read title from DOM element — avoids a separate data lookup */
  const titleEl = itemEl.querySelector('.conv-title-text');
  const title   = titleEl ? titleEl.textContent : '';

  state.currentConversationId    = id;
  state.currentConversationTitle = title;

  /* Update sidebar active state */
  document.querySelectorAll('.conv-item').forEach(el => el.classList.remove('active'));
  itemEl.classList.add('active');

  /* Update header */
  document.getElementById('headerConvTitle').textContent = title;

  showChatArea();

  /* Show skeleton while messages load */
  const container = document.getElementById('messagesContainer');
  container.innerHTML = `
    <div class="skeleton lg" style="max-width:65%"></div>
    <div class="skeleton" style="max-width:42%;align-self:flex-end"></div>
    <div class="skeleton" style="max-width:72%"></div>
  `;

  try {
    const r = await apiCall(`/api/conversations/${id}/messages/`);
    if (!r || !r.ok) {
      container.innerHTML = '<div style="padding:1rem;color:var(--danger);font-size:.85rem">Erreur de chargement</div>';
      return;
    }
    const data = await r.json();
    container.innerHTML = '';
    data.messages.forEach(m => appendMessage(m.role, m.content, m.created_at));
    scrollToBottom(false);
  } catch {
    container.innerHTML = '<div style="padding:1rem;color:var(--danger);font-size:.85rem">Erreur de chargement</div>';
  }

  closeSidebarMobile();
}

function startNewConversation() {
  state.currentConversationId    = null;
  state.currentConversationTitle = null;

  document.querySelectorAll('.conv-item').forEach(el => el.classList.remove('active'));
  document.getElementById('headerConvTitle').textContent = '';
  document.getElementById('welcomeScreen').classList.remove('hidden');
  document.getElementById('messagesContainer').classList.add('hidden');
  document.getElementById('messagesContainer').innerHTML = '';
  document.getElementById('messageInput').focus();

  closeSidebarMobile();
}


function startRename(convId, btnEl) {
  const item    = btnEl.closest('.conv-item');
  const textEl  = item.querySelector('.conv-title-text');
  if (!textEl) return;

  const current = textEl.textContent;

  const input = document.createElement('input');
  input.type      = 'text';
  input.className = 'conv-title-input';
  input.value     = current;
  textEl.replaceWith(input);  /* swap display div → input in-place */
  input.focus();
  input.select();

  /*
    CLOSURE: commit() closes over convId, current, and input.
    Even when called later (on blur), it remembers these values
    from the outer function's scope.
  */
  async function commit() {
    const newTitle = input.value.trim() || current;

    /* Swap input → display div immediately (optimistic) */
    const span       = document.createElement('div');
    span.className   = 'conv-title-text';
    span.title       = escapeHtml(newTitle);
    span.textContent = newTitle;
    input.replaceWith(span);

    if (newTitle === current) return; /* nothing changed */

    /* Update header if this is the active conversation */
    if (state.currentConversationId === convId) {
      document.getElementById('headerConvTitle').textContent = newTitle;
      state.currentConversationTitle = newTitle;
    }

    /* Persist to server in background */
    try {
      await apiCall(`/api/conversations/${convId}/rename/`, {
        method: 'PATCH',
        body: JSON.stringify({ title: newTitle })
      });
    } catch {
      /* Silent fail — optimistic update stays in UI.
         On next page load, the old title will show.
         Acceptable tradeoff for UX smoothness. */
    }
  }

  input.addEventListener('blur',    commit);
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter')  { e.preventDefault(); input.blur(); }
    if (e.key === 'Escape') { input.value = current; input.blur(); }
  });
}

/* ── Delete Conversation ──────────────────────────────────────
   API: DELETE /api/conversations/{id}/ → matches delete_conversation_view
   Response: { "message": "...", "deleted_messages": N }
   ──────────────────────────────────────────────────────────── */
function setupDeleteModal() {
  /* Close modal when clicking the dark overlay (not the card) */
  document.getElementById('deleteModal').addEventListener('click', e => {
    if (e.target === document.getElementById('deleteModal')) closeDeleteModal();
  });
}

function openDeleteModal(convId) {
  state.pendingDeleteId = convId;
  document.getElementById('deleteModal').classList.remove('hidden');
  document.getElementById('confirmDeleteBtn').onclick = confirmDelete;
}

function closeDeleteModal() {
  state.pendingDeleteId = null;
  document.getElementById('deleteModal').classList.add('hidden');
}

async function confirmDelete() {
  const id = state.pendingDeleteId;
  if (!id) return;

  closeDeleteModal();

  /*
    OPTIMISTIC DELETE: remove from UI immediately, API call in background.
    The slide-out animation plays while the API call happens.
    If the API fails — the item is gone from the UI but still on the server.
    On next page reload it would reappear. Acceptable for this use case.
  */
  const item = document.querySelector(`[data-conv-id="${id}"]`);
  if (item) {
    item.style.transition = 'opacity 0.2s, transform 0.2s';
    item.style.opacity    = '0';
    item.style.transform  = 'translateX(-10px)';
    setTimeout(() => item.remove(), 200);
  }

  /* If we deleted the currently open conversation, show welcome screen */
  if (state.currentConversationId === id) {
    startNewConversation();
  }

  try {
    await apiCall(`/api/conversations/${id}/`, { method: 'DELETE' });
  } catch {
    /* Already removed from UI — ignore */
  }
}

/* ── Send Message ─────────────────────────────────────────────
   API: POST /api/chat/
   Request:  { message, conversation_id (nullable) }
   Response: { response, conversation_id, is_new_conversation }
   
   FLOW:
   1. Show user message immediately (optimistic)
   2. Show typing indicator
   3. Call API
   4. Remove indicator, show bot response
   5. If new conversation → update sidebar + header
   ──────────────────────────────────────────────────────────── */
async function sendMessage() {
  const input = document.getElementById('messageInput');
  const msg   = input.value.trim();

  /* Guards: don't send empty messages or send while already sending */
  if (!msg || state.isSending) return;

  state.isSending = true;
  setSendingState(true);

  showChatArea();
  appendMessage('user', msg);
  input.value = '';
  resetTextareaHeight();
  scrollToBottom();

  const typingEl = showTypingIndicator();

  try {
    const r = await apiCall('/api/chat/', {
      method: 'POST',
      body: JSON.stringify({
        message:         msg,
        conversation_id: state.currentConversationId   /* null = new conversation */
      })
    });

    if (!r) return; /* apiCall redirected to login */

    const data = await r.json();
    typingEl.remove();

    if (r.ok) {
      /*
        Backend returns is_new_conversation:true when it created a new Conversation object.
        We use conversation_id (not is_new_conversation) to detect new conversation
        because we need the ID regardless.
      */
      if (data.conversation_id && !state.currentConversationId) {
        state.currentConversationId = data.conversation_id;

        /* Refresh sidebar to show the new conversation */
        await loadConversations();

        /* Highlight the new conversation */
        const newItem = document.querySelector(`[data-conv-id="${data.conversation_id}"]`);
        if (newItem) {
          document.querySelectorAll('.conv-item').forEach(el => el.classList.remove('active'));
          newItem.classList.add('active');
        }

        /* Update header with truncated first message as title */
        document.getElementById('headerConvTitle').textContent = msg.slice(0, 60);
        state.currentConversationTitle = msg.slice(0, 60);
      }

      appendMessage('assistant', data.response);

    } else {
      /* Server returned an error (4xx/5xx) — show it in the chat */
      appendMessage('assistant', `Une erreur s'est produite : ${data.error || 'Erreur serveur'}`);
    }

  } catch {
    typingEl.remove();
    appendMessage('assistant', 'Impossible de joindre le serveur. Vérifiez votre connexion.');
  } finally {
    /*
      ALWAYS re-enable input. Without finally, any thrown error
      would leave the input permanently disabled — user can't recover
      without refreshing the page.
    */
    state.isSending = false;
    setSendingState(false);
    scrollToBottom();
  }
}

/* Chip suggestions on the welcome screen */
function sendChip(text) {
  document.getElementById('messageInput').value = text;
  sendMessage();
}

/* ── UI Helpers ───────────────────────────────────────────────  */

function showChatArea() {
  document.getElementById('welcomeScreen').classList.add('hidden');
  document.getElementById('messagesContainer').classList.remove('hidden');
}

function appendMessage(role, content, timestamp) {
  const container = document.getElementById('messagesContainer');
  const el        = document.createElement('div');
  el.className    = `message ${role}`;

  /*
    Avatar content differs by role:
    - user: their initials (from state, not DOM — state is the source of truth)
    - assistant: the school logo image
    
    window.OSBT_ASSISTANT_AVATAR is set in chat.html via a Django template tag
    because Django's {% static %} tag can't be used inside external .js files.
  */
  const avatarContent = role === 'user'
    ? escapeHtml((state.username || 'U').slice(0, 2).toUpperCase())
    : `<img src="${window.OSBT_ASSISTANT_AVATAR}" alt="OMNIA" style="width:100%;height:100%;object-fit:cover">`;

  const time = timestamp
    ? formatTime(new Date(timestamp))
    : formatTime(new Date());

  el.innerHTML = `
    <div class="msg-avatar">${avatarContent}</div>
    <div class="msg-content">
      <div class="msg-bubble">${formatMessage(content)}</div>
      <div class="msg-time">${time}</div>
    </div>
  `;

  container.appendChild(el);
}

function showTypingIndicator() {
  const container = document.getElementById('messagesContainer');
  const el        = document.createElement('div');
  el.className    = 'typing-indicator';
  el.innerHTML    = `
    <div class="msg-avatar" style="background:var(--bg-raised);border:1px solid var(--border-soft);overflow:hidden">
      <img src="${window.OSBT_ASSISTANT_AVATAR}" alt="OMNIA" style="width:100%;height:100%;object-fit:cover">
    </div>
    <div class="typing-bubble">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>
  `;
  container.appendChild(el);
  scrollToBottom();
  return el;
}

function scrollToBottom(smooth = true) {
  const c = document.getElementById('messagesContainer');
  c.scrollTo({ top: c.scrollHeight, behavior: smooth ? 'smooth' : 'instant' });
}

function setSendingState(sending) {
  document.getElementById('sendBtn').disabled      = sending;
  document.getElementById('messageInput').disabled = sending;
}

/*
  SECURITY: escapeHtml must be called on ALL external content before
  injecting into the DOM via innerHTML.
  
  XSS example: if AI response contained <script>alert('hacked')</script>
  and you used innerHTML directly, that script would execute.
  escapeHtml converts < to &lt; and > to &gt; — displays as text, not code.
*/
function escapeHtml(str) {
  const d = document.createElement('div');
  d.textContent = String(str);
  return d.innerHTML;
}

function formatMessage(raw) {
  /*
    Basic markdown parsing. Order matters:
    escape first (so < > in content become safe),
    then apply markdown (which adds <strong> etc — trusted markup we write).
  */
  return escapeHtml(raw)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g,     '<em>$1</em>')
    .replace(/`([^`]+)`/g,     '<code>$1</code>')
    .replace(/\n/g,            '<br>');
}

function formatTime(date) {
  return date.toLocaleTimeString('fr-MA', { hour: '2-digit', minute: '2-digit' });
}

/* ── Textarea auto-resize ─────────────────────────────────────
   Sets height to 'auto' first to reset, then to scrollHeight.
   Without the reset, the textarea only grows — never shrinks.
   ──────────────────────────────────────────────────────────── */
function setupTextarea() {
  const t = document.getElementById('messageInput');
  t.addEventListener('input', () => {
    t.style.height = 'auto';
    t.style.height = Math.min(t.scrollHeight, 160) + 'px';
  });
}

function resetTextareaHeight() {
  document.getElementById('messageInput').style.height = 'auto';
}

/* ── Keyboard shortcuts ───────────────────────────────────────
   Enter → send. Shift+Enter → new line (standard chat convention).
   Escape → close modal (accessibility: keyboard navigation of modals).
   ──────────────────────────────────────────────────────────── */
function setupKeyboard() {
  document.getElementById('messageInput').addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault(); /* prevent textarea from adding a newline */
      sendMessage();
    }
  });

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeDeleteModal();
  });
}

/* ── Auth ─────────────────────────────────────────────────────
   API: POST /api/auth/logout/ → matches logout_view
   
   The try/finally pattern ensures we ALWAYS redirect to /login/
   even if the logout API call fails (network down, etc).
   It would be bad UX to show an error here — just redirect.
   ──────────────────────────────────────────────────────────── */
async function handleLogout() {
  try {
    await apiCall('/api/auth/logout/', { method: 'POST' });
  } finally {
    window.location.href = '/login/';
  }
}