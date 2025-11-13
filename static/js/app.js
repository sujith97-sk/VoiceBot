// EN–TA Voice Assistant frontend (auto lang TTS fixed)
// - Detects reply language when backend sends null (auto)
// - Prefers Tamil STT when selector is Auto
// - Tamil TTS via backend; English via browser TTS

(function () {
  const chatDiv = document.getElementById('chat');
  const userInput = document.getElementById('userInput');
  const sendBtn = document.getElementById('sendBtn');
  const langSel = document.getElementById('lang');
  const micBtn = document.getElementById('micBtn');
  const stopBtn = document.getElementById('stopBtn');

  // ---------- Cookie utils ----------
  function getCookie(name) {
    const m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : '';
  }
  function setCookie(name, value, days = 1) {
    const d = new Date();
    d.setTime(d.getTime() + days * 24 * 60 * 60 * 1000);
    document.cookie = `${name}=${encodeURIComponent(value)}; expires=${d.toUTCString()}; path=/;`;
  }
  let sessionId = getCookie('session_id') || '';

  // ---------- Helpers ----------
  const TA_RE = /[\u0B80-\u0BFF]/; // Tamil Unicode block
  function detectLangFromText(text) {
    return TA_RE.test(text || '') ? 'ta' : 'en';
  }

  // ---------- Safe render ----------
  function escapeHTML(str) {
    return String(str || '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }
  function append(role, text) {
    const el = document.createElement('div');
    el.className = `msg ${role}`;
    const safe = escapeHTML(text).replace(/\n/g, '<br>').replace(/\s{2}/g, '&nbsp; ');
    el.innerHTML = `<div class="role">${role === 'user' ? 'You' : 'Assistant'}</div><div>${safe}</div>`;
    chatDiv.appendChild(el);
    el.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }

  // ---------- Typing indicator ----------
  let typingEl = null;
  function showTyping() {
    if (typingEl) return;
    typingEl = document.createElement('div');
    typingEl.className = 'msg bot small';
    typingEl.textContent = 'Assistant is typing…';
    chatDiv.appendChild(typingEl);
    typingEl.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }
  function hideTyping() {
    if (typingEl) { typingEl.remove(); typingEl = null; }
  }

  // ---------- TTS ----------
  function ttsCancel() { try { window.speechSynthesis && window.speechSynthesis.cancel(); } catch (_) {} }

  async function ttsSpeak(text, lang) {
    // Tamil -> backend (gTTS) streaming MP3
    if (lang === 'ta') {
      try {
        const res = await fetch('/api/tts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text, lang: 'ta' })
        });
        if (!res.ok) throw new Error(`TTS HTTP ${res.status}`);
        const buf = await res.arrayBuffer();
        const blob = new Blob([buf], { type: 'audio/mpeg' });
        ttsCancel();
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audio.play().catch(() => {
          append('bot', '🔈 Click to play audio.');
          const manual = document.createElement('audio');
          manual.controls = true;
          manual.src = url;
          chatDiv.appendChild(manual);
          manual.scrollIntoView({ behavior: 'smooth', block: 'end' });
        }).finally(() => {
          setTimeout(() => URL.revokeObjectURL(url), 15000);
        });
        return;
      } catch (e) {
        console.warn('Tamil TTS backend failed, fallback to browser TTS:', e);
        // fall through
      }
    }

    // English (or fallback): browser TTS
    try {
      if (!('speechSynthesis' in window)) return;
      const utter = new SpeechSynthesisUtterance(text);
      if (lang === 'ta') utter.lang = 'ta-IN';
      else if (lang === 'en') utter.lang = 'en-IN';
      const voices = window.speechSynthesis.getVoices() || [];
      const pref = (utter.lang || '').split('-')[0].toLowerCase();
      const v = voices.find(x => (x.lang || '').toLowerCase().startsWith(pref));
      if (v) utter.voice = v;
      ttsCancel();
      window.speechSynthesis.speak(utter);
    } catch (_) {}
  }

  // ---------- STT (Speech-to-Text) ----------
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recog = null;
  let recogActive = false;
  let isStartingMic = false;
  let finalBuffer = '';

  function bindRecognizerEvents(r) {
    r.continuous = true;
    r.interimResults = true;
    r.maxAlternatives = 1;

    r.onstart = () => { recogActive = true; micBtn.disabled = true; stopBtn.disabled = false; };
    r.onresult = (event) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const res = event.results[i];
        const transcript = res[0].transcript;
        if (res.isFinal) finalBuffer += transcript;
        else interim += transcript;
      }
      userInput.value = (finalBuffer + (interim ? (' ' + interim) : '')).trim();
    };
    r.onerror = (e) => { append('bot', `Mic error: ${e && e.error ? e.error : 'Unknown'}`); stopMic(true); };
    r.onend = () => { recogActive = false; micBtn.disabled = false; stopBtn.disabled = true; recog = null; };
  }
  function createRecognizer() { if (!SpeechRec) return null; const r = new SpeechRec(); bindRecognizerEvents(r); return r; }

  function startMic() {
    if (!SpeechRec) { alert('Speech recognition not supported in this browser. Try Chrome/Edge.'); return; }
    if (isStartingMic) return;
    isStartingMic = true; setTimeout(() => { isStartingMic = false; }, 300);

    ttsCancel();
    finalBuffer = ''; userInput.value = '';
    if (!recog) recog = createRecognizer();

    const v = langSel.value;
    // IMPORTANT: when Auto, prefer Tamil recognizer so Tamil speech is captured correctly
    recog.lang = v === 'ta' ? 'ta-IN' : v === 'en' ? 'en-IN' : 'ta-IN';

    try { recog.start(); }
    catch (err) {
      try {
        if (err && String(err).toLowerCase().includes('invalidstate')) {
          recog.stop(); setTimeout(() => { try { recog.start(); } catch (_) {} }, 250);
        }
      } catch (_) {}
    }
  }
  function stopMic(silent = false) {
    try { if (recog && recogActive) recog.stop(); } catch (_) {}
    finalBuffer = '';
    if (!silent) userInput.value = '';
    micBtn.disabled = false; stopBtn.disabled = true;
  }

  // ---------- Send message ----------
  async function send() {
    const message = (userInput.value || '').trim();
    if (!message) return;
    stopMic(true);

    sendBtn.disabled = true; micBtn.disabled = true; stopBtn.disabled = true;
    append('user', message); showTyping();

    const payloadLang = langSel.value === 'auto' ? null : langSel.value;
    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message, lang: payloadLang })
      });

      if (!res.ok) { hideTyping(); append('bot', `Error ${res.status}`); return; }

      const data = await res.json();
      if (!sessionId && data.session_id) { sessionId = data.session_id; setCookie('session_id', sessionId, 7); }

      hideTyping();
      append('bot', data.reply);

      // >>> FIX: If backend lang is null (auto), detect from reply text so Tamil gets audio
      const replyLang = (data.lang === 'ta' || data.lang === 'en') ? data.lang : detectLangFromText(data.reply);

      await ttsSpeak(data.reply, replyLang);

    } catch (e) {
      hideTyping(); append('bot', `Network error: ${e && e.message ? e.message : e}`);
    } finally {
      userInput.value = ''; finalBuffer = '';
      sendBtn.disabled = false; micBtn.disabled = false; stopBtn.disabled = true;
    }
  }

  // ---------- Events ----------
  sendBtn.addEventListener('click', send);
  userInput.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); send(); }
  });
  micBtn.addEventListener('click', startMic);
  stopBtn.addEventListener('click', () => stopMic(false));
})();
