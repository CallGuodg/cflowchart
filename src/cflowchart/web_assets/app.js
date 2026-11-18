/* cflowchart web UI
 *
 * Left: a plain <textarea> with a syntax-highlight layer behind it.  Right:
 * Mermaid, fed by whatever the server last returned for the text in the box.
 *
 * There is exactly one source of truth for the graph: POST /api/render.  No
 * C parsing happens here, so the browser can never disagree with the CLI.
 */
'use strict';

(function () {
  // ---------------------------------------------------------------- helpers
  const $ = (id) => document.getElementById(id);
  const STORE = { source: 'cf.source', func: 'cf.func', theme: 'cf.theme', split: 'cf.split' };

  const code = $('code');
  const highlight = $('highlight');
  const gutterInner = $('gutterInner');
  const canvas = $('canvas');
  const viewport = $('viewport');
  const placeholder = $('placeholder');
  const panHint = $('panHint');
  const funcSelect = $('funcSelect');
  const wrapInput = $('wrapInput');
  const statusDot = $('statusDot');
  const statusText = $('statusText');
  const timing = $('timing');
  const flowMeta = $('flowMeta');
  const codeMeta = $('codeMeta');
  const zoomLabel = $('zoomLabel');
  const drawer = $('drawer');
  const mermaidText = $('mermaidText');
  const workspace = $('workspace');
  const toastEl = $('toast');

  const state = {
    func: null,
    functions: [],
    nodes: [],
    mermaid: '',
    theme: localStorage.getItem(STORE.theme) ||
      (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    view: { scale: 1, x: 0, y: 0 },
    natural: { w: 800, h: 600 },
    seq: 0,
    renderSeq: 0,
    timer: null,
    hasDiagram: false,
    panned: false,
    gutterFlash: null,
  };

  const escapeHtml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  function toast(message) {
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => toastEl.classList.remove('show'), 1500);
  }

  function lineHeight() {
    const value = parseFloat(getComputedStyle(code).lineHeight);
    return Number.isFinite(value) ? value : 20;
  }

  // ------------------------------------------------------------ highlighting
  const C_RE = new RegExp(
    String.raw`(\/\*[\s\S]*?\*\/|\/\/[^\n]*)` +
    String.raw`|(^[ \t]*#[ \t]*\w+)` +
    String.raw`|("(?:\\.|[^"\\\n])*")` +
    String.raw`|('(?:\\.|[^'\\\n])*')` +
    String.raw`|(\b(?:0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][-+]?\d+)?[fFuUlL]*)\b)` +
    String.raw`|(\b(?:if|else|for|while|do|switch|case|default|break|continue|return|goto|sizeof)\b)` +
    String.raw`|(\b(?:void|char|short|int|long|float|double|signed|unsigned|const|volatile|static|extern|register|inline|struct|union|enum|typedef|restrict|auto|bool|_Bool)\b)` +
    String.raw`|(\b[A-Za-z_]\w*(?=\s*\())`,
    'gm'
  );

  function highlightC(source) {
    let out = '';
    let last = 0;
    let match;
    C_RE.lastIndex = 0;
    while ((match = C_RE.exec(source)) !== null) {
      if (match.index > last) out += escapeHtml(source.slice(last, match.index));
      const text = match[0];
      const cls = match[1] ? 'tok-com'
        : match[2] ? 'tok-pre'
        : (match[3] || match[4]) ? 'tok-str'
        : match[5] ? 'tok-num'
        : match[6] ? 'tok-ctl'
        : match[7] ? 'tok-key'
        : 'tok-fn';
      out += '<span class="' + cls + '">' + escapeHtml(text) + '</span>';
      last = match.index + text.length;
      if (text.length === 0) C_RE.lastIndex++;  // paranoia: never loop forever
    }
    out += escapeHtml(source.slice(last));
    return out + '\n';
  }

  function redrawEditor() {
    highlight.innerHTML = highlightC(code.value);
    const total = code.value.split('\n').length;
    let html = '';
    for (let i = 1; i <= total; i++) html += '<div class="gutter-line" data-line="' + i + '">' + i + '</div>';
    gutterInner.innerHTML = html;
    codeMeta.textContent = total + ' 行';
    syncScroll();
  }

  function syncScroll() {
    highlight.scrollTop = code.scrollTop;
    highlight.scrollLeft = code.scrollLeft;
    gutterInner.style.transform = 'translateY(' + -code.scrollTop + 'px)';
  }

  // ---------------------------------------------------------------- editor UX
  function insertText(text) {
    // execCommand keeps the native undo stack alive; a manual splice does not.
    if (document.execCommand) {
      document.execCommand('insertText', false, text);
    } else {
      const { selectionStart: a, selectionEnd: b, value } = code;
      code.value = value.slice(0, a) + text + value.slice(b);
      code.selectionStart = code.selectionEnd = a + text.length;
    }
    redrawEditor();
    schedule();
  }

  code.addEventListener('input', () => {
    redrawEditor();
    remember();
    schedule();
  });

  code.addEventListener('scroll', syncScroll);

  code.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
      event.preventDefault();
      schedule(0);
      return;
    }
    if (event.key === 'Tab') {
      event.preventDefault();
      const { selectionStart: a, selectionEnd: b, value } = code;
      if (event.shiftKey) {
        const lineStart = value.lastIndexOf('\n', a - 1) + 1;
        const head = value.slice(lineStart, lineStart + 2);
        const strip = head.match(/^ +/) ? head.match(/^ +/)[0].length : 0;
        if (strip) {
          code.value = value.slice(0, lineStart) + value.slice(lineStart + strip);
          code.setSelectionRange(Math.max(lineStart, a - strip), Math.max(lineStart, b - strip));
          redrawEditor();
          remember();
          schedule();
        }
        return;
      }
      insertText('  ');
      return;
    }
    if (event.key === 'Enter') {
      const upto = code.value.slice(0, code.selectionStart);
      const line = upto.slice(upto.lastIndexOf('\n') + 1);
      const indent = (line.match(/^[ \t]*/) || [''])[0];
      const opens = /[{(]\s*$/.test(line);
      const closes = /^[ \t]*[})]/.test(code.value.slice(code.selectionStart));
      event.preventDefault();
      if (opens && !closes) {
        const extra = '  ';
        insertText('\n' + indent + extra);
        const caret = code.selectionStart;
        insertText('\n' + indent + '}');
        code.setSelectionRange(caret, caret);
        highlight.innerHTML = highlightC(code.value);
      } else {
        insertText('\n' + indent);
      }
    }
  });

  function focusLines(start, end) {
    const lines = code.value.split('\n');
    const from = Math.max(1, Math.min(start, lines.length));
    const to = Math.max(from, Math.min(end, lines.length));
    let offset = 0;
    for (let i = 0; i < from - 1; i++) offset += lines[i].length + 1;
    let stop = offset;
    for (let i = from - 1; i < to; i++) stop += lines[i].length + (i === to - 1 ? 0 : 1);

    code.focus({ preventScroll: true });
    code.setSelectionRange(offset, stop);
    code.scrollTop = Math.max(0, (from - 1) * lineHeight() - code.clientHeight / 3);
    syncScroll();

    if (state.gutterFlash) state.gutterFlash.classList.remove('active');
    const target = gutterInner.children[from - 1];
    if (target) {
      target.classList.add('active');
      state.gutterFlash = target;
      setTimeout(() => target.classList.remove('active'), 1600);
    }
  }

  // ----------------------------------------------------------------- fetching
  function remember() {
    try {
      localStorage.setItem(STORE.source, code.value);
      if (state.func) localStorage.setItem(STORE.func, state.func);
    } catch (err) { /* private mode: ignore */ }
  }

  function schedule(delay) {
    clearTimeout(state.timer);
    state.timer = setTimeout(() => requestRender(), delay === undefined ? 260 : delay);
  }

  function setStatus(kind, text, extra) {
    statusDot.className = 'dot ' + kind;
    statusText.textContent = text;
    statusText.className = kind === 'err' ? 'err' : (kind === 'warn' ? 'warn' : '');
    timing.textContent = extra || '';
  }

  async function requestRender() {
    const source = code.value;
    if (!source.trim()) {
      state.seq++;
      canvas.innerHTML = '';
      panHint.classList.remove('show');
      state.hasDiagram = false;
      placeholder.hidden = false;
      placeholder.classList.remove('error');
      setStatus('idle', '就绪');
      flowMeta.textContent = '—';
      return;
    }

    const seq = ++state.seq;
    setStatus('busy', '解析中…');
    let payload;
    try {
      const response = await fetch('/api/render', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source,
          function: state.func,
          wrap: Number(wrapInput.value) || 46,
        }),
      });
      payload = await response.json();
    } catch (err) {
      if (seq === state.seq) setStatus('err', '无法连接后端服务（' + err.message + '）');
      return;
    }
    if (seq !== state.seq) return;   // a newer keystroke already won
    applyPayload(payload);
  }

  function applyPayload(payload) {
    syncFunctionList(payload.functions || []);

    if (!payload.ok) {
      setStatus('err', payload.error || '解析失败');
      if (!state.hasDiagram) {
        placeholder.hidden = false;
        placeholder.classList.add('error');
        placeholder.innerHTML = '<p>' + escapeHtml(payload.error || '解析失败') + '</p>' +
          '<p class="hint">继续输入，流程图会自动恢复。</p>';
      }
      return;
    }

    state.nodes = payload.nodes || [];
    state.mermaid = payload.mermaid || '';
    if (payload.function && payload.function !== state.func) {
      state.func = payload.function;
      remember();
    }
    if (payload.note) toast(payload.note);
    mermaidText.textContent = state.mermaid;

    const stats = payload.stats || {};
    const summary = (stats.nodes || 0) + ' 节点 · ' + (stats.edges || 0) + ' 边 · ' +
      (stats.decisions || 0) + ' 分支';

    drawDiagram(state.mermaid).then((ok) => {
      if (ok) {
        state.hasDiagram = true;
        placeholder.hidden = true;
        placeholder.classList.remove('error');
        flowMeta.textContent = summary;
        const warn = (payload.warnings || []).length;
        setStatus(warn ? 'warn' : 'ok',
          warn ? '已更新 · ' + warn + ' 处结构提示' : '已更新',
          (payload.elapsed_ms || 0) + ' ms');
        statusText.title = (payload.warnings || []).join('\n');
      }
    });
  }

  function syncFunctionList(functions) {
    const names = functions.map((f) => f.name).join('|');
    if (funcSelect.dataset.names === names) {
      state.functions = functions;
      return;
    }
    state.functions = functions;
    funcSelect.dataset.names = names;
    funcSelect.innerHTML = '';
    if (!functions.length) {
      const option = document.createElement('option');
      option.textContent = '（未找到函数）';
      option.value = '';
      funcSelect.appendChild(option);
      funcSelect.disabled = true;
      return;
    }
    funcSelect.disabled = functions.length < 2;
    functions.forEach((func) => {
      const option = document.createElement('option');
      option.value = func.name;
      const label = func.name === '__snippet' ? '（当前语句块）' : func.name;
      option.textContent = label + '  ·  L' + func.start_line + '-' + func.end_line;
      funcSelect.appendChild(option);
    });
    if (state.func && functions.some((f) => f.name === state.func)) {
      funcSelect.value = state.func;
    }
  }

  // ----------------------------------------------------------------- mermaid
  let mermaidPromise = null;

  function ensureMermaid() {
    if (window.mermaid) return Promise.resolve(window.mermaid);
    if (!mermaidPromise) {
      mermaidPromise = import('https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs')
        .then((mod) => (window.mermaid = mod.default))
        .catch((err) => { mermaidPromise = null; throw err; });
    }
    return mermaidPromise;
  }

  async function drawDiagram(text) {
    if (!text) return false;
    let mermaid;
    try {
      mermaid = await ensureMermaid();
    } catch (err) {
      setStatus('err', '未能加载 Mermaid 渲染库（无网络且本地副本缺失）');
      return false;
    }

    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'loose',
      theme: state.theme === 'dark' ? 'dark' : 'neutral',
      fontFamily: 'ui-sans-serif, -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif',
      flowchart: { curve: 'linear', nodeSpacing: 32, rankSpacing: 44, useMaxWidth: false },
    });

    const id = 'cf-diagram-' + (++state.renderSeq);
    try {
      const { svg } = await mermaid.render(id, text);
      canvas.innerHTML = svg;
    } catch (err) {
      setStatus('err', 'Mermaid 渲染失败：' + String(err.message || err).split('\n')[0]);
      return false;
    }

    const svgEl = canvas.querySelector('svg');
    if (svgEl) {
      const box = svgEl.viewBox && svgEl.viewBox.baseVal;
      const width = box && box.width ? box.width : svgEl.getBoundingClientRect().width;
      const height = box && box.height ? box.height : svgEl.getBoundingClientRect().height;
      state.natural = { w: width || 800, h: height || 600 };
      svgEl.removeAttribute('style');
      svgEl.setAttribute('width', state.natural.w);
      svgEl.setAttribute('height', state.natural.h);
    } else {
      const rect = canvas.getBoundingClientRect();
      state.natural = { w: rect.width || 800, h: rect.height || 600 };
    }

    bindNodes();
    fitView();
    return true;
  }

  function bindNodes() {
    const byId = new Map(state.nodes.map((node) => [node.id, node]));
    canvas.querySelectorAll('g.node').forEach((group) => {
      const match = /flowchart-n(\d+)/.exec(group.id || '');
      if (!match) return;
      const node = byId.get(Number(match[1]));
      if (!node || !node.start_line) return;
      group.style.cursor = 'pointer';
      const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      title.textContent = '第 ' + node.start_line + ' 行 · 点击跳转到源码';
      group.appendChild(title);
      group.addEventListener('click', (event) => {
        if (state.panned) return;
        event.stopPropagation();
        focusLines(node.start_line, node.end_line || node.start_line);
      });
    });
  }

  // --------------------------------------------------------------- view/zoom
  function applyView() {
    canvas.style.transform =
      'translate(' + state.view.x + 'px,' + state.view.y + 'px) scale(' + state.view.scale + ')';
    zoomLabel.textContent = Math.round(state.view.scale * 100) + '%';
  }

  function fitView(exact) {
    const box = viewport.getBoundingClientRect();
    const pad = 44;
    const available = { w: Math.max(60, box.width - pad), h: Math.max(60, box.height - pad) };
    let scale = Math.min(available.w / state.natural.w, available.h / state.natural.h);
    // A tall control flow (a switch with 30 nodes) would fit at ~35%, which is
    // unreadable.  Keep automatic fits legible and let the user pan instead;
    // the 适应 button still fits the whole graph on request.
    scale = Math.max(scale, exact ? 0.08 : 0.45);
    state.view.scale = Math.min(scale, 1.6);
    const scaledW = state.natural.w * state.view.scale;
    const scaledH = state.natural.h * state.view.scale;
    state.view.x = scaledW > available.w ? 22 : (box.width - scaledW) / 2;
    state.view.y = scaledH > available.h ? 22 : (box.height - scaledH) / 2;
    applyView();
    updatePanHint();
  }

  let hintTimer = null;
  function updatePanHint() {
    const box = viewport.getBoundingClientRect();
    const over = state.natural.w * state.view.scale > box.width - 10 ||
      state.natural.h * state.view.scale > box.height - 10;
    if (!over) {
      panHint.classList.remove('show');
      return;
    }
    panHint.classList.add('show');
    clearTimeout(hintTimer);
    hintTimer = setTimeout(() => panHint.classList.remove('show'), 4500);
  }

  function zoomAt(cx, cy, factor) {
    const next = Math.min(3.5, Math.max(0.08, state.view.scale * factor));
    const ratio = next / state.view.scale;
    state.view.x = cx - (cx - state.view.x) * ratio;
    state.view.y = cy - (cy - state.view.y) * ratio;
    state.view.scale = next;
    applyView();
  }

  viewport.addEventListener('wheel', (event) => {
    if (!state.hasDiagram) return;
    event.preventDefault();
    const box = viewport.getBoundingClientRect();
    const factor = Math.exp(-event.deltaY * 0.0015);
    zoomAt(event.clientX - box.left, event.clientY - box.top, factor);
  }, { passive: false });

  let drag = null;
  viewport.addEventListener('pointerdown', (event) => {
    panHint.classList.remove('show');
    if (!state.hasDiagram || event.button !== 0) return;
    state.panned = false;
    drag = { x: event.clientX, y: event.clientY, vx: state.view.x, vy: state.view.y };
  });

  window.addEventListener('pointermove', (event) => {
    if (!drag) return;
    const dx = event.clientX - drag.x;
    const dy = event.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) {
      state.panned = true;
      viewport.classList.add('dragging');
    }
    state.view.x = drag.vx + dx;
    state.view.y = drag.vy + dy;
    applyView();
  });

  window.addEventListener('pointerup', () => {
    drag = null;
    viewport.classList.remove('dragging');
    setTimeout(() => { state.panned = false; }, 0);
  });

  $('btnZoomIn').addEventListener('click', () => {
    const box = viewport.getBoundingClientRect();
    zoomAt(box.width / 2, box.height / 2, 1.2);
  });
  $('btnZoomOut').addEventListener('click', () => {
    const box = viewport.getBoundingClientRect();
    zoomAt(box.width / 2, box.height / 2, 1 / 1.2);
  });
  $('btnFit').addEventListener('click', () => fitView(true));

  window.addEventListener('resize', () => { if (state.hasDiagram) fitView(); });

  // ------------------------------------------------------------------ theme
  function applyTheme() {
    document.documentElement.dataset.theme = state.theme;
    try { localStorage.setItem(STORE.theme, state.theme); } catch (err) { /* ignore */ }
  }

  $('btnTheme').addEventListener('click', () => {
    state.theme = state.theme === 'dark' ? 'light' : 'dark';
    applyTheme();
    if (state.mermaid) drawDiagram(state.mermaid);
  });

  // ---------------------------------------------------------------- toolbar
  funcSelect.addEventListener('change', () => {
    state.func = funcSelect.value || null;
    remember();
    schedule(0);
  });

  wrapInput.addEventListener('change', () => schedule(0));

  $('btnDemo').addEventListener('click', async () => {
    try {
      const response = await fetch('/api/demo');
      const data = await response.json();
      code.value = data.source;
      state.func = null;
      localStorage.removeItem(STORE.func);
      redrawEditor();
      remember();
      schedule(0);
    } catch (err) {
      toast('示例加载失败');
    }
  });

  $('btnClear').addEventListener('click', () => {
    code.value = '';
    state.func = null;
    redrawEditor();
    remember();
    schedule(0);
    code.focus();
  });

  $('btnMermaid').addEventListener('click', () => {
    drawer.hidden = !drawer.hidden;
    if (!drawer.hidden) {
      mermaidText.textContent = state.mermaid || '（还没有生成图）';
      drawer.querySelector('pre').scrollTop = 0;
    }
  });
  $('btnCloseDrawer').addEventListener('click', () => { drawer.hidden = true; });

  $('btnCopyMermaid').addEventListener('click', async () => {
    if (!state.mermaid) return;
    try {
      await navigator.clipboard.writeText(state.mermaid);
      toast('已复制 Mermaid 源码');
    } catch (err) {
      toast('复制失败，请手动选中');
    }
  });

  $('btnSvg').addEventListener('click', () => {
    const svg = canvas.querySelector('svg');
    if (!svg) {
      toast('还没有可以导出的图');
      return;
    }
    const clone = svg.cloneNode(true);
    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
    const source = '<?xml version="1.0" encoding="UTF-8"?>\n' + clone.outerHTML;
    const blob = new Blob([source], { type: 'image/svg+xml;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = (state.func || 'flowchart') + '.svg';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  });

  // --------------------------------------------------------------- splitter
  (function initSplitter() {
    const splitter = $('splitter');
    const saved = localStorage.getItem(STORE.split);
    if (saved) workspace.style.setProperty('--code-width', saved);

    splitter.addEventListener('pointerdown', (event) => {
      if (window.innerWidth <= 900) return;
      event.preventDefault();
      const startX = event.clientX;
      const startWidth = document.querySelector('.code-pane').getBoundingClientRect().width;
      const total = workspace.getBoundingClientRect().width;

      const move = (moveEvent) => {
        const next = Math.max(240, Math.min(total - 320, startWidth + moveEvent.clientX - startX));
        workspace.style.setProperty('--code-width', next + 'px');
      };
      const up = () => {
        const width = document.querySelector('.code-pane').getBoundingClientRect().width;
        try {
          localStorage.setItem(STORE.split, width + 'px');
        } catch (err) { /* ignore */ }
        window.removeEventListener('pointermove', move);
        window.removeEventListener('pointerup', up);
        document.body.style.userSelect = '';
        if (state.hasDiagram) fitView();
      };
      document.body.style.userSelect = 'none';
      window.addEventListener('pointermove', move);
      window.addEventListener('pointerup', up);
    });
  })();

  // ------------------------------------------------------------------- boot
  async function boot() {
    applyTheme();

    let restored = null;
    try { restored = localStorage.getItem(STORE.source); } catch (err) { restored = null; }
    try { state.func = localStorage.getItem(STORE.func); } catch (err) { state.func = null; }

    let initial = restored;
    if (!initial) {
      try {
        const response = await fetch('/api/demo');
        initial = (await response.json()).source;
      } catch (err) {
        initial = '';
      }
    }
    code.value = initial || '';
    redrawEditor();
    requestRender();
  }

  boot();
})();
