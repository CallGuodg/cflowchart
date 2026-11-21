/* cflowchart web UI
 *
 * Left: a plain <textarea> with a syntax-highlight layer behind it.  Right:
 * Mermaid, fed by whatever the server last returned for the text in the box.
 *
 * There is exactly one source of truth for the graph: POST /api/render.  No
 * C parsing happens here, so the browser can never disagree with the CLI.
 *
 * Two refresh modes share that endpoint.  "自动" re-renders 260 ms after the
 * last keystroke.  "手动" renders only when asked, and then posts the source of
 * the last render back as `baseline`: the server paints the diff of the two
 * versions onto the current graph, which is the view an engineer wants right
 * after finishing an edit -- not the graph alone, and not two graphs to
 * eyeball against each other.
 */
'use strict';

(function () {
  // ---------------------------------------------------------------- helpers
  const $ = (id) => document.getElementById(id);
  const STORE = {
    source: 'cf.source',
    func: 'cf.func',
    theme: 'cf.theme',
    split: 'cf.split',
    mode: 'cf.mode',
    iface: 'cf.iface',
    ovr: 'cf.ovr:',
  };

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
  const modeSeg = $('modeSeg');
  const btnRefresh = $('btnRefresh');
  const btnBaseline = $('btnBaseline');
  const staleBadge = $('staleBadge');
  const staleHint = $('staleHint');
  const diffbar = $('diffbar');
  const diffVerdict = $('diffVerdict');
  const diffDrawer = $('diffDrawer');
  const diffList = $('diffList');
  const diffMeta = $('diffMeta');
  const iface = $('iface');
  const ifaceMeta = $('ifaceMeta');
  const ifaceRows = $('ifaceRows');
  const ifaceEmpty = $('ifaceEmpty');
  const focusPill = $('focusPill');
  const btnFocus = $('btnFocus');
  const rulesDrawer = $('rulesDrawer');
  const rulesList = $('rulesList');
  const rulesMeta = $('rulesMeta');

  const state = {
    func: null,
    functions: [],
    nodes: [],
    mermaid: '',
    // interface of the function currently drawn: parameters, directions and
    // the span the highlight may touch.  Comes from the server, never guessed
    // here, so the table and the diagram can never disagree.
    iface: null,
    // The variable under Shift+F8: highlighted in the code *and* in the chart.
    focusVar: null,
    focusedShapes: [],
    // Hand edits from the table, per function: {name: {dir, type}}.  They go
    // back to the server on every render so the chart is coloured from the
    // same directions the table shows.
    overrides: {},
    overridesFor: null,
    rules: null,
    theme: localStorage.getItem(STORE.theme) ||
      (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    mode: localStorage.getItem(STORE.mode) === 'manual' ? 'manual' : 'live',
    view: { scale: 1, x: 0, y: 0 },
    natural: { w: 800, h: 600 },
    seq: 0,
    renderSeq: 0,
    timer: null,
    hasDiagram: false,
    panned: false,
    gutterFlash: null,
    // what the diagram on screen was built from -- the reference for the next
    // manual refresh
    shown: { source: '', func: null },
    baseline: null,      // { source, func } -- frozen until the user re-pins it
    pinBaseline: false,  // set by ⚑: pin the next render that succeeds
    diff: null,
    dirty: false,
  };

  const escapeHtml = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const escapeAttr = (s) => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/"/g, '&quot;')
    .replace(/</g, '&lt;').replace(/>/g, '&gt;');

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
  // One alternation per token class.  The interface-variable group is spliced
  // in only when there is something to colour, and it sits *after* comments
  // and strings so a parameter name inside `"..."` stays a string.
  const C_COMMENT = String.raw`\/\*[\s\S]*?\*\/|\/\/[^\n]*`;
  const C_PRE = String.raw`^[ \t]*#[ \t]*\w+`;
  const C_STR = String.raw`"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'`;
  const C_NUM = String.raw`\b(?:0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][-+]?\d+)?[fFuUlL]*)\b`;
  const C_CTL = String.raw`\b(?:if|else|for|while|do|switch|case|default|break|continue|return|goto|sizeof)\b`;
  const C_KEY = String.raw`\b(?:void|char|short|int|long|float|double|signed|unsigned|const|volatile|static|extern|register|inline|struct|union|enum|typedef|restrict|auto|bool|_Bool)\b`;
  const C_FN = String.raw`\b[A-Za-z_]\w*(?=\s*\()`;

  function buildCodeRegex(names) {
    const parts = [
      ['tok-com', C_COMMENT],
      ['tok-pre', C_PRE],
      ['tok-str', C_STR],
    ];
    if (names && names.length) {
      // `\b` is enough: every name here is a C identifier, so the boundary is
      // between a word char and a non-word char by construction.
      parts.push(['var', String.raw`\b(?:` + names.join('|') + String.raw`)\b`]);
    }
    parts.push(['tok-num', C_NUM], ['tok-ctl', C_CTL], ['tok-key', C_KEY], ['tok-fn', C_FN]);
    return {
      re: new RegExp(parts.map((part) => '(' + part[1] + ')').join('|'), 'gm'),
      classes: parts.map((part) => part[0]),
    };
  }

  const PLAIN_CODE = buildCodeRegex([]);

  function paintSegment(text, regex, classes, dirs) {
    if (!text) return '';
    if (!regex) return escapeHtml(text);
    let out = '';
    let last = 0;
    let match;
    regex.lastIndex = 0;
    while ((match = regex.exec(text)) !== null) {
      if (match.index > last) out += escapeHtml(text.slice(last, match.index));
      const token = match[0];
      let cls = '';
      for (let i = 0; i < classes.length; i++) {
        if (match[i + 1] !== undefined) { cls = classes[i]; break; }
      }
      if (cls === 'var') {
        // Direction colour, plus the amber ring when this is the focused name.
        // A focused local has no direction: the ring alone still marks it.
        cls = 'tok-' + (dirs.get(token) || 'in');
        if (token === state.focusVar) cls += ' tok-focus';
      }
      out += '<span class="' + cls + '">' + escapeHtml(token) + '</span>';
      last = match.index + token.length;
      if (token.length === 0) regex.lastIndex++;  // paranoia: never loop forever
    }
    return out + escapeHtml(text.slice(last));
  }

  /**
   * name -> direction, for every row of the function on screen.
   *
   * Parameters and file-scope variables both belong here: an ISR that takes no
   * arguments still moves data through globals, and leaving those uncoloured
   * would make the feature look broken on exactly that kind of function.
   * Directions already include the user's hand edits (the server applies them
   * before answering), so a row flipped to 输出 turns green immediately.
   */
  function interfaceDirs() {
    const dirs = new Map();
    const info = state.iface;
    if (!info) return dirs;
    (info.params || []).concat(info.externs || []).forEach((item) => {
      if (item.dir !== 'unused') dirs.set(item.name, item.dir);
    });
    return dirs;
  }

  /** Character offsets of the drawn function, so other functions stay plain. */
  function functionSpan(source) {
    const info = state.iface;
    if (!info || !info.start_line || !info.end_line) return null;
    const starts = [0];
    for (let i = 0; i < source.length; i++) {
      if (source.charCodeAt(i) === 10) starts.push(i + 1);
    }
    const from = starts[Math.min(Math.max(info.start_line - 1, 0), starts.length - 1)];
    const to = info.end_line < starts.length ? starts[info.end_line] : source.length;
    return to > from ? { from, to } : null;
  }

  function highlightC(source) {
    const dirs = interfaceDirs();
    const names = new Set(dirs.keys());
    if (state.focusVar) names.add(state.focusVar);
    if (!names.size) return paintSegment(source, PLAIN_CODE.re, PLAIN_CODE.classes, dirs) + '\n';

    const scope = buildCodeRegex(Array.from(names));
    const span = functionSpan(source);
    if (!span) return paintSegment(source, scope.re, scope.classes, dirs) + '\n';
    return paintSegment(source.slice(0, span.from), PLAIN_CODE.re, PLAIN_CODE.classes, dirs) +
      paintSegment(source.slice(span.from, span.to), scope.re, scope.classes, dirs) +
      paintSegment(source.slice(span.to), PLAIN_CODE.re, PLAIN_CODE.classes, dirs) +
      '\n';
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
      if (state.mode === 'manual') refreshNow();
      else schedule(0);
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

  // ------------------------------------------------------- variable focus
  // Shift+F8 answers "where does this variable actually go?".  Reviewing a
  // control function means following one name across twenty statements, and
  // the chart is where the branches are.  So one keystroke lights up both
  // panes: an amber ring in the code, an amber ring on every box whose label
  // mentions the name, everything else faded back.
  //
  // The matcher is the same whole-identifier rule the server uses for the
  // tints, so `out` never lights up `outer`.
  const KEYWORDS = new Set(('auto break case char const continue default do double else enum ' +
    'extern float for goto if inline int long register restrict return short signed sizeof ' +
    'static struct switch typedef union unsigned void volatile while bool').split(' '));

  function wordAtCaret() {
    const value = code.value;
    const a = code.selectionStart;
    const b = code.selectionEnd;
    if (b > a) {
      const chosen = value.slice(a, b).trim();
      if (/^[A-Za-z_]\w*$/.test(chosen)) return chosen;
    }
    let start = a;
    while (start > 0 && /[A-Za-z0-9_]/.test(value[start - 1])) start--;
    let end = a;
    while (end < value.length && /[A-Za-z0-9_]/.test(value[end])) end++;
    const word = value.slice(start, end);
    if (!/^[A-Za-z_]\w*$/.test(word) || KEYWORDS.has(word)) return '';
    return word;
  }

  function countInCode() {
    // Literally the number of rings on screen: counting matches in the raw
    // text would also count comments and strings, which are not highlighted,
    // and a badge of "7" over four rings reads like a bug.
    return highlight.querySelectorAll('.tok-focus').length;
  }

  function escapeRe(text) {
    return String(text).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function clearDiagramFocus() {
    state.focusedShapes.forEach((shape) => {
      shape.style.removeProperty('stroke');
      shape.style.removeProperty('stroke-width');
    });
    state.focusedShapes = [];
    canvas.classList.remove('focus-mode');
    canvas.querySelectorAll('g.node.var-hit').forEach((group) => group.classList.remove('var-hit'));
  }

  /** Ring every node whose label mentions the focused name.  Returns the count. */
  function applyDiagramFocus() {
    clearDiagramFocus();
    const name = state.focusVar;
    if (!name || !state.hasDiagram) return 0;

    const pattern = new RegExp('(?:^|[^A-Za-z0-9_])' + escapeRe(name) + '(?![A-Za-z0-9_])');
    let hits = 0;
    canvas.querySelectorAll('g.node').forEach((group) => {
      if (!pattern.test(group.textContent || '')) return;
      group.classList.add('var-hit');
      hits++;
      // Mermaid ships its classDef rules inside the SVG, so the ring has to be
      // an inline !important style to win over them.
      group.querySelectorAll('rect, polygon, path').forEach((shape) => {
        shape.style.setProperty('stroke', 'var(--focus)', 'important');
        shape.style.setProperty('stroke-width', '3px', 'important');
        state.focusedShapes.push(shape);
      });
    });
    if (hits) canvas.classList.add('focus-mode');
    return hits;
  }

  /**
   * Scroll to the first ringed occurrence when none is on screen.
   *
   * Shift+F8 on a global from another function, or right after a paste, can
   * land somewhere the viewport does not show -- the pill would claim four
   * hits and the user would see none.  If at least one ring is already
   * visible nothing moves, so the keystroke never yanks the view around.
   */
  function revealFocus() {
    const spans = highlight.querySelectorAll('.tok-focus');
    if (!spans.length) return;
    const lh = lineHeight();
    const firstVisible = Math.floor(code.scrollTop / lh) + 1;
    const lastVisible = firstVisible + Math.floor(code.clientHeight / lh) - 1;
    const lineOf = (at) => code.value.slice(0, at).split('\n').length;

    const lines = [];
    let offset = 0;
    let index = 0;
    const walker = document.createTreeWalker(highlight, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      while (index < spans.length && spans[index].contains(node)) {
        lines.push(lineOf(offset));
        index++;
      }
      offset += node.nodeValue.length;
    }
    if (!lines.length) return;
    if (lines.some((line) => line >= firstVisible && line <= lastVisible)) return;

    code.scrollTop = Math.max(0, (lines[0] - 1) * lh - code.clientHeight / 3);
    syncScroll();
  }

  function updateFocusPill(hits) {    btnFocus.setAttribute('aria-pressed', String(Boolean(state.focusVar)));
    if (!state.focusVar) {
      focusPill.hidden = true;
      focusPill.innerHTML = '';
      return;
    }
    focusPill.hidden = false;
    focusPill.title = '已高亮 ' + state.focusVar + ' · 再按一次 Shift+F8 或 Esc 取消';
    focusPill.innerHTML = '<b>' + escapeHtml(state.focusVar) + '</b>' +
      '<span>代码 ' + countInCode() + ' · 图 ' + (hits || 0) + '</span>' +
      '<span class="off">Esc</span>';
  }

  /** Focus ``name``, or clear when it is already focused and ``toggle``. */
  function setFocus(name, toggle, announce) {
    const same = Boolean(name) && name === state.focusVar;
    const next = (toggle && same) || !name ? null : name;
    state.focusVar = next;
    redrawEditor();
    if (next) revealFocus();
    const hits = applyDiagramFocus();
    updateFocusPill(hits);
    if (announce && next) {
      toast(hits
        ? '高亮 ' + next + ' · 流程图里 ' + hits + ' 个节点提到它'
        : '已高亮 ' + next + '，但流程图里没有节点提到它');
    }
    return hits;
  }

  function focusFromCaret() {
    const word = wordAtCaret();
    if (!word) {
      toast('把光标放在一个变量名上，再按 Shift+F8');
      return;
    }
    setFocus(word, true, true);
  }

  focusPill.addEventListener('click', () => setFocus(null));
  btnFocus.addEventListener('click', focusFromCaret);

  document.addEventListener('keydown', (event) => {
    if (event.shiftKey && (event.key === 'F8' || event.code === 'F8')) {
      event.preventDefault();
      focusFromCaret();
      return;
    }
    if (event.key === 'Escape' && state.focusVar) {
      setFocus(null);
    }
  });

  // ----------------------------------------------------------------- fetching
  function remember() {
    try {
      localStorage.setItem(STORE.source, code.value);
      if (state.func) localStorage.setItem(STORE.func, state.func);
    } catch (err) { /* private mode: ignore */ }
  }

  function schedule(delay) {
    clearTimeout(state.timer);
    if (state.mode === 'manual') {
      // A manual refresh is the whole point of the mode: do not quietly
      // re-render, just say the picture no longer matches the buffer.
      markDirty();
      return;
    }
    state.timer = setTimeout(() => requestRender(), delay === undefined ? 260 : delay);
  }

  // ------------------------------------------------------------ refresh mode
  function markDirty() {
    if (state.dirty) return;
    state.dirty = true;
    staleBadge.hidden = false;
    staleHint.hidden = state.mode !== 'manual';
    viewport.classList.add('stale');
    // The counts describe the picture that is now dimmed, so they dim too.
    diffbar.classList.add('dim');
    setStatus('busy', '有未刷新的修改 · 图上仍是上一版');
  }

  function clearDirty() {
    state.dirty = false;
    staleBadge.hidden = true;
    staleHint.hidden = true;
    viewport.classList.remove('stale');
    diffbar.classList.remove('dim');
  }

  function setMode(mode, announce) {
    state.mode = mode === 'manual' ? 'manual' : 'live';
    try { localStorage.setItem(STORE.mode, state.mode); } catch (err) { /* ignore */ }
    document.documentElement.dataset.mode = state.mode;
    Array.from(modeSeg.children).forEach((btn) => {
      const active = btn.dataset.mode === state.mode;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    btnRefresh.hidden = state.mode !== 'manual';
    btnBaseline.hidden = state.mode !== 'manual';

    if (state.mode === 'live') {
      state.baseline = null;
      hideDiff();
      clearDirty();
      // Repaint without the colours the manual mode may have left behind.
      if (announce) schedule(0);
      return;
    }

    // The reference is the graph that was on screen a moment ago: editing from
    // here on is measured against what the engineer was just looking at.
    state.baseline = state.shown.source
      ? { source: state.shown.source, func: state.shown.func }
      : (code.value.trim() ? { source: code.value, func: state.func } : null);
    if (announce && state.baseline) {
      toast('手动模式：改完代码按 ⟳ 刷新，图上标出与基线的差异');
    }
  }

  function refreshNow() {
    if (!state.baseline && code.value.trim()) {
      // Nothing to compare against yet; this render becomes the reference.
      toast('这一版先记为基线 · 改完代码再按 ⟳ 就能看到差异');
    }
    requestRender(true);
  }

  function setStatus(kind, text, extra) {
    statusDot.className = 'dot ' + kind;
    statusText.textContent = text;
    statusText.className = kind === 'err' ? 'err' : (kind === 'warn' ? 'warn' : '');
    timing.textContent = extra || '';
  }

  async function requestRender(compare) {
    const source = code.value;
    if (!source.trim()) {
      state.seq++;
      canvas.innerHTML = '';
      panHint.classList.remove('show');
      state.hasDiagram = false;
      clearDiagramFocus();
      updateFocusPill(0);
      state.shown = { source: '', func: null };
      state.baseline = null;
      state.iface = null;
      renderInterface(null);
      redrawEditor();
      hideDiff();
      clearDirty();
      placeholder.hidden = false;
      placeholder.classList.remove('error');
      placeholder.innerHTML = '<p>在左侧输入或粘贴 C 代码，流程图会随之更新。</p>' +
        '<p class="hint">支持 switch 穿透、goto 清理、do-while 等结构。</p>';
      setStatus('idle', '就绪');
      flowMeta.textContent = '—';
      return;
    }

    const seq = ++state.seq;
    setStatus('busy', compare ? '刷新并对比…' : '解析中…');

    // Only a manual refresh carries a baseline: in auto mode a diff on every
    // keystroke would be noise, and its colours would be outdated the moment
    // the next character lands.
    const body = { source, function: state.func, wrap: Number(wrapInput.value) || 46 };
    if (Object.keys(state.overrides).length) body.overrides = state.overrides;
    if (compare && state.baseline && state.baseline.source) {
      body.baseline = state.baseline.source;
    }

    let payload;
    try {
      const response = await fetch('/api/render', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      payload = await response.json();
    } catch (err) {
      if (seq === state.seq) setStatus('err', '无法连接后端服务（' + err.message + '）');
      return;
    }
    if (seq !== state.seq) return;   // a newer keystroke already won
    applyPayload(payload, source, Boolean(body.baseline));
  }

  function applyPayload(payload, source, compared) {
    syncFunctionList(payload.functions || []);

    if (!payload.ok) {
      state.pinBaseline = false;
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
    // Hand edits belong to a function, so they are loaded the first time that
    // function is drawn -- including the auto-detected one at boot, which no
    // click ever selected.  One extra render applies them to the chart.
    if (payload.function && payload.function !== state.overridesFor) {
      state.overridesFor = payload.function;
      loadOverrides(payload.function);
      if (Object.keys(state.overrides).length) {
        requestRender(false);
        return;
      }
    }
    if (payload.note) toast(payload.note);
    mermaidText.textContent = state.mermaid;

    // The table and the code highlight both follow the *rendered* function,
    // not the buffer: in manual mode the diagram is a snapshot, and an
    // interface read from half-typed text would contradict it.
    renderInterface(payload.interface || null);
    redrawEditor();

    const stats = payload.stats || {};
    const summary = (stats.nodes || 0) + ' 节点 · ' + (stats.edges || 0) + ' 边 · ' +
      (stats.decisions || 0) + ' 分支';

    drawDiagram(state.mermaid).then((ok) => {
      if (!ok) return;
      state.hasDiagram = true;
      placeholder.hidden = true;
      placeholder.classList.remove('error');
      flowMeta.textContent = summary;
      // A fresh SVG means the rings were thrown away with the old one.
      updateFocusPill(applyDiagramFocus());

      // The picture now matches this exact text, whether or not it was a
      // comparison -- that is what makes "stale" mean something.
      state.shown = { source, func: payload.function };
      clearDirty();

      // In manual mode the first picture of a function *is* the reference;
      // after that it only moves when the user pins it with ⚑ 基线.
      if (state.pinBaseline) {
        state.pinBaseline = false;
        state.baseline = { source, func: payload.function };
        toast('已把这一版设为基线');
      } else if (state.mode === 'manual' && !state.baseline) {
        state.baseline = { source, func: payload.function };
      }
      if (compared) applyDiff(payload.diff);

      const warn = (payload.warnings || []).length;
      const diff = payload.diff;
      const tail = diff && diff.comparable && (diff.summary.added || diff.summary.removed ||
        diff.summary.changed || diff.summary.flow) ? ' · 已对比基线' : '';
      setStatus(warn ? 'warn' : 'ok',
        warn ? '已更新 · ' + warn + ' 处结构提示' : '已更新' + tail,
        (payload.elapsed_ms || 0) + ' ms');
      statusText.title = (payload.warnings || []).join('\n');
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

  // ------------------------------------------------------- interface variables
  // The server classifies every row, whether it is a parameter or a variable the
  // function only reads: in control code the globals are usually the interesting
  // half of the boundary.  "out" means the body writes it, which is a property
  // of the code, not of the pointer syntax.
  //
  // Two columns are editable, because the rule table is a heuristic and the
  // engineer reading the code knows better:
  //
  //   * direction -- a closed menu of four.  An edit is sent to the server and
  //     repainted everywhere (code colours, chart fills), so the table and the
  //     picture stay in agreement.
  //   * type -- a closed menu of common C types plus "自定义…".  Purely a
  //     label for reading and exporting; it never changes the analysis.
  //
  // Edits are remembered per function in localStorage, which is what makes
  // them survive the next keystroke: every render rebuilds the table from
  // scratch, and a hand edit that vanished on the next character would be
  // worse than no editing at all.
  const DIR_LABELS = { in: '输入', out: '输出', inout: '读写', unused: '未使用' };
  const DIR_ORDER = ['in', 'out', 'inout', 'unused'];
  const INFER = '__infer__';
  const CUSTOM = '__custom__';

  const TYPE_GROUPS = [
    ['基本类型', ['void', 'bool', 'char', 'unsigned char', 'short', 'unsigned short',
      'int', 'unsigned int', 'long', 'unsigned long', 'float', 'double', 'size_t']],
    ['定宽整数', ['uint8_t', 'uint16_t', 'uint32_t', 'uint64_t',
      'int8_t', 'int16_t', 'int32_t', 'int64_t']],
    ['指针', ['void *', 'char *', 'const char *', 'uint8_t *', 'uint16_t *',
      'uint32_t *', 'int *', 'float *', 'double *']],
  ];

  function typeSelectHtml(row) {
    const current = row.type || '—';
    const inferred = row.inferred_type || current;
    const edited = (row.edited || []).indexOf('type') >= 0;
    const known = TYPE_GROUPS.some((group) => group[1].indexOf(current) >= 0);

    let html = '<select class="iv-type" data-name="' + escapeAttr(row.name) +
      '" data-field="type" title="类型只用于阅读和导出，不参与流程图判断">';
    if (!known) {
      // The detected type is not in the menu (a typedef, a struct tag, an
      // array).  Show it as the current option instead of silently swapping
      // the cell to some unrelated preset.
      html += '<option value="' + escapeAttr(current) + '" selected>' +
        escapeHtml(current) + '</option>';
    }
    TYPE_GROUPS.forEach((group) => {
      html += '<optgroup label="' + escapeHtml(group[0]) + '">';
      group[1].forEach((type) => {
        html += '<option value="' + escapeAttr(type) + '"' +
          (type === current ? ' selected' : '') + '>' + escapeHtml(type) + '</option>';
      });
      html += '</optgroup>';
    });
    if (edited) {
      html += '<option value="' + INFER + '">↺ 恢复推断（' + escapeHtml(inferred) + '）</option>';
    }
    html += '<option value="' + CUSTOM + '">自定义…</option></select>';
    if (edited) html += '<span class="iv-mark" title="人工指定">●</span>';
    return html;
  }

  function dirSelectHtml(row) {
    if (row.locked) {
      return '<span class="dir-tag ' + row.dir + '">' + escapeHtml(row.label) + '</span>';
    }
    const edited = (row.edited || []).indexOf('dir') >= 0;
    let html = '<select class="iv-dir" data-name="' + escapeAttr(row.name) +
      '" data-field="dir" title="改方向会同时改变代码高亮和流程图配色">';
    DIR_ORDER.forEach((dir) => {
      html += '<option value="' + dir + '"' + (dir === row.dir ? ' selected' : '') + '>' +
        escapeHtml(DIR_LABELS[dir] || dir) + '</option>';
    });
    if (edited) {
      html += '<option value="' + INFER + '">↺ 恢复推断（' +
        escapeHtml(row.inferred_label || '') + '）</option>';
    }
    html += '</select>';
    if (edited) html += '<span class="iv-mark" title="人工指定">●</span>';
    return html;
  }

  function renderInterface(info) {
    state.iface = info || null;
    iface.hidden = !info;
    if (!info) {
      ifaceRows.innerHTML = '';
      return;
    }

    const rows = info.rows || [];
    const counts = info.counts || {};
    const bits = [];
    if (counts.in) bits.push(counts.in + ' 输入');
    if (counts.out) bits.push(counts.out + ' 输出');
    if (counts.inout) bits.push(counts.inout + ' 读写');
    if (counts.unused) bits.push(counts.unused + ' 未使用');
    if (info.extern_count) bits.push('函数外 ' + info.extern_count);
    if (info.edited_count) bits.push(info.edited_count + ' 处人工指定');
    bits.push(info.returns_value ? '返回 ' + (info.return_type || '?') : '无返回值');
    ifaceMeta.textContent = bits.join(' · ');

    // Rebuilding the table would steal focus from the very menu the user is
    // using, so remember which control was active and put the cursor back.
    const active = document.activeElement;
    const keep = active && active.dataset && active.dataset.name && active.dataset.field
      ? { name: active.dataset.name, field: active.dataset.field }
      : null;

    ifaceEmpty.hidden = rows.length > 0;
    ifaceRows.innerHTML = rows.map((row) => {
      const line = row.line ? ' data-line="' + row.line + '"' : '';
      const origin = row.origin || 'param';
      const edited = (row.edited || []).length ? ' is-edited' : '';
      const locked = row.locked ? ' locked' : '';
      return '<tr class="dir-' + row.dir + ' org-' + origin + edited + locked + '"' + line + '>' +
        '<td class="iv-name">' + escapeHtml(row.name) + '</td>' +
        '<td><span class="org-tag ' + origin + '">' +
          escapeHtml(row.origin_label || '参数') + '</span></td>' +
        '<td class="iv-type">' + typeSelectHtml(row) + '</td>' +
        '<td class="iv-dir">' + dirSelectHtml(row) + '</td>' +
        '<td class="iv-note">' + escapeHtml(row.note || '') + '</td>' +
        '</tr>';
    }).join('');

    if (keep) {
      const again = ifaceRows.querySelector(
        'select[data-name="' + escapeAttr(keep.name) + '"][data-field="' + keep.field + '"]');
      if (again) again.focus();
    }
  }

  /**
   * Apply the stored edits to the payload in the browser, before the server
   * has answered.  Without this a direction change would show the old colour
   * until the round trip finishes, which at 40 ms still looks like a dropped
   * click.
   */
  function patchRowsWithOverrides() {
    const info = state.iface;
    if (!info) return;
    const lists = [info.rows || [], info.params || [], info.externs || []];
    lists.forEach((list) => list.forEach((row) => {
      const change = state.overrides[row.name];
      if (!change) return;
      if (change.dir) {
        row.dir = change.dir;
        row.label = DIR_LABELS[change.dir] || change.dir;
        row.edited = (row.edited || []).concat('dir').filter((v, i, a) => a.indexOf(v) === i);
      }
      if (change.type) {
        row.type = change.type;
        row.edited = (row.edited || []).concat('type').filter((v, i, a) => a.indexOf(v) === i);
      }
    }));
    const counts = { in: 0, out: 0, inout: 0, unused: 0 };
    (info.params || []).concat(info.externs || []).forEach((row) => {
      counts[row.dir] = (counts[row.dir] || 0) + 1;
    });
    info.counts = counts;
    info.edited_count = (info.params || []).concat(info.externs || [])
      .filter((row) => (row.edited || []).length).length;
  }

  function loadOverrides(func) {
    state.overrides = {};
    if (!func) return;
    try {
      const raw = localStorage.getItem(STORE.ovr + func);
      const parsed = raw ? JSON.parse(raw) : null;
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) state.overrides = parsed;
    } catch (err) {
      state.overrides = {};
    }
  }

  function saveOverrides() {
    const key = STORE.ovr + (state.func || '');
    try {
      if (Object.keys(state.overrides).length) {
        localStorage.setItem(key, JSON.stringify(state.overrides));
      } else {
        localStorage.removeItem(key);
      }
    } catch (err) { /* private mode: edits last for this session only */ }
  }

  function setOverride(name, field, value) {
    const entry = state.overrides[name] || {};
    if (value) entry[field] = value;
    else delete entry[field];
    if (entry.dir || entry.type) state.overrides[name] = entry;
    else delete state.overrides[name];
    saveOverrides();

    patchRowsWithOverrides();
    renderInterface(state.iface);   // table repaints with the new direction
    redrawEditor();                 // code colours follow immediately
    // The chart is drawn from the server, so ask for it again; keeping a diff
    // on screen if one was there.
    requestRender(Boolean(state.diff));
  }

  ifaceRows.addEventListener('change', (event) => {
    const select = event.target.closest('select[data-name]');
    if (!select) return;
    const name = select.dataset.name;
    const field = select.dataset.field;
    let value = select.value;

    if (value === CUSTOM) {
      const typed = window.prompt('类型（任意 C 类型写法）', (state.iface.rows || [])
        .filter((row) => row.name === name).map((row) => row.type)[0] || '');
      if (typed === null) {
        renderInterface(state.iface);   // cancelled: put the menu back
        return;
      }
      value = typed.trim();
      if (!value) {
        renderInterface(state.iface);
        return;
      }
    }
    setOverride(name, field, value === INFER ? '' : value);
    if (field === 'dir') {
      toast(value === INFER
        ? '已恢复 ' + name + ' 的推断方向'
        : '已把 ' + name + ' 标为' + (DIR_LABELS[value] || value));
    }
  });

  function interfaceTsv() {
    const info = state.iface;
    if (!info) return '';
    const lines = ['名称\t来源\t类型\t方向\t说明'];
    (info.rows || []).forEach((row) => {
      lines.push([row.name, row.origin_label || '', row.type || '', row.label, row.note || ''].join('\t'));
    });
    return lines.join('\n');
  }

  function interfaceMarkdown() {
    const info = state.iface;
    if (!info) return '';
    const cell = (text) => String(text == null ? '' : text).replace(/\|/g, '\\|');
    const lines = [
      '### ' + (info.function || '') + ' 接口变量',
      '',
      '| 名称 | 来源 | 类型 | 方向 | 说明 |',
      '| --- | --- | --- | --- | --- |',
    ];
    (info.rows || []).forEach((row) => {
      lines.push('| `' + cell(row.name) + '` | ' + cell(row.origin_label || '') + ' | `' +
        cell(row.type || '') + '` | ' + cell(row.label) + ' | ' + cell(row.note || '') + ' |');
    });
    return lines.join('\n');
  }

  async function copyText(text, okMessage) {
    if (!text) {
      toast('还没有可复制的接口表');
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      toast(okMessage);
    } catch (err) {
      toast('复制失败，请手动选中表格');
    }
  }

  function setIfaceCollapsed(collapsed) {
    iface.classList.toggle('collapsed', collapsed);
    $('btnIfaceToggle').setAttribute('aria-expanded', String(!collapsed));
    try { localStorage.setItem(STORE.iface, collapsed ? '1' : '0'); } catch (err) { /* ignore */ }
  }

  $('btnCopyTsv').addEventListener('click', () => {
    copyText(interfaceTsv(), '已复制接口表（可直接粘进 Excel）');
  });

  $('btnCopyMd').addEventListener('click', () => {
    copyText(interfaceMarkdown(), '已复制 Markdown 表格');
  });

  $('btnIfaceToggle').addEventListener('click', () => {
    setIfaceCollapsed(!iface.classList.contains('collapsed'));
  });

  // ------------------------------------------------------------- rules panel
  // The classification rules live in tables on the server, not in prose here:
  // this panel prints the same objects the scanner walks, so "change how it
  // judges" means "edit one row of one table" and the explanation can never
  // drift from the behaviour.
  let rulesPromise = null;

  function loadRules() {
    if (state.rules && state.rules.length) return Promise.resolve(state.rules);
    if (!rulesPromise) {
      rulesPromise = fetch('/api/rules')
        .then((response) => response.json())
        .then((data) => (state.rules = data.groups || []))
        .catch(() => {
          rulesPromise = null;
          return [];
        });
    }
    return rulesPromise;
  }

  function renderRules(groups) {
    if (!groups.length) {
      rulesMeta.textContent = '';
      rulesList.innerHTML = '<p class="empty">规则表加载失败：后端没有响应 /api/rules。</p>';
      return;
    }
    const total = groups.reduce((sum, group) => sum + (group.rows || []).length, 0);
    rulesMeta.textContent = groups.length + ' 组 · ' + total + ' 条';
    rulesList.innerHTML = groups.map((group) =>
      '<section class="rules-group">' +
      '<h4>' + escapeHtml(group.title) + '</h4>' +
      '<p class="hint">' + escapeHtml(group.hint || '') + '</p>' +
      '<table><thead><tr>' +
      (group.columns || []).map((col) => '<th>' + escapeHtml(col) + '</th>').join('') +
      '</tr></thead><tbody>' +
      (group.rows || []).map((row) => '<tr>' +
        row.map((cell) => '<td>' + escapeHtml(cell) + '</td>').join('') +
        '</tr>').join('') +
      '</tbody></table></section>').join('');
  }

  $('btnRules').addEventListener('click', async () => {
    const groups = await loadRules();
    renderRules(groups);
    rulesList.scrollTop = 0;
    drawer.hidden = true;
    diffDrawer.hidden = true;
    rulesDrawer.hidden = false;
  });

  $('btnCloseRules').addEventListener('click', () => { rulesDrawer.hidden = true; });

  ifaceRows.addEventListener('click', (event) => {
    // A click that landed in the type/direction menu is an edit, not a jump:
    // focusLines() would move the caret to the editor and close the dropdown
    // the user just opened.
    if (event.target.closest('select')) return;
    const row = event.target.closest('tr[data-line]');
    if (!row) return;
    const line = Number(row.dataset.line);
    if (line) focusLines(line, line);
  });

  // ------------------------------------------------------------ version diff
  // The server paints the diff onto the current graph (green / amber / blue
  // boxes, plus a dashed cluster for deleted statements).  What is left for
  // the page is the legend, the counts, and a way to jump to each change.
  const KINDS = {
    entry: '入口', exit: '出口', process: '处理', decision: '判断',
    loop: '循环', switch: 'switch', case: 'case', label: '标签',
    io: '读写', merge: '汇合',
  };
  const MARKS = { added: '+', removed: '−', changed: '~', flow: '⇄' };
  const BUCKETS = ['added', 'removed', 'changed', 'flow'];
  const cursor = { added: 0, changed: 0, flow: 0 };

  function oneLine(text) {
    return (text || '').replace(/\s+/g, ' ').trim();
  }

  function chipOf(bucket) {
    return diffbar.querySelector('.chip[data-bucket="' + bucket + '"]');
  }

  function hideDiff() {
    state.diff = null;
    diffbar.hidden = true;
    diffDrawer.hidden = true;
    diffVerdict.textContent = '';
  }

  function applyDiff(diff) {
    if (!diff) { hideDiff(); return; }
    if (!diff.comparable) {
      hideDiff();
      toast(diff.reason || '无法与基线对比');
      return;
    }

    state.diff = diff;
    const counts = diff.summary || {};
    BUCKETS.forEach((bucket) => {
      const chip = chipOf(bucket);
      const count = counts[bucket] || 0;
      chip.querySelector('b').textContent = count;
      chip.hidden = count === 0;
    });

    const total = BUCKETS.reduce((sum, bucket) => sum + (counts[bucket] || 0), 0);
    diffbar.hidden = false;
    if (!total) {
      diffVerdict.className = 'verdict same';
      diffVerdict.textContent = '与基线一致';
      $('btnDiffList').hidden = true;
    } else {
      diffVerdict.className = 'verdict ' + (diff.structure_changed ? 'flow' : 'text');
      diffVerdict.textContent = diff.structure_changed ? '控制流已改变' : '仅语句文本变化';
      $('btnDiffList').hidden = false;
    }
    renderDiffList();
  }

  function renderDiffList() {
    const diff = state.diff;
    if (!diff || !diff.comparable) {
      diffList.innerHTML = '';
      return;
    }
    const counts = diff.summary || {};
    diffMeta.textContent = '+' + (counts.added || 0) + ' −' + (counts.removed || 0) +
      ' ~' + ((counts.changed || 0) + (counts.flow || 0));

    const changes = diff.changes || [];
    if (!changes.length) {
      diffList.innerHTML = '<p class="empty">和基线完全一致，没有语句或分支变化。</p>';
      return;
    }
    diffList.innerHTML = changes.map((change) => {
      const text = oneLine(change.new_label || change.old_label);
      const was = change.status === 'changed' && change.old_label
        ? '<em>' + escapeHtml(oneLine(change.old_label)) + '</em>'
        : '';
      const line = change.new_line ? 'L' + change.new_line : '旧 L' + (change.old_line || '?');
      const target = change.node_id == null ? '' : ' data-node="' + change.node_id + '"';
      return '<div class="drow ' + change.status + '"' + target + '>' +
        '<span class="dmark">' + (MARKS[change.status] || '?') + '</span>' +
        '<span class="dline">' + line + '</span>' +
        '<span class="dkind">' + escapeHtml(KINDS[change.kind] || change.kind) + '</span>' +
        '<span class="dtext">' + escapeHtml(text) + was + '</span>' +
        '</div>';
    }).join('');
  }

  function openDiffDrawer() {
    drawer.hidden = true;
    diffDrawer.hidden = false;
    renderDiffList();
    diffList.scrollTop = 0;
  }

  function jumpBucket(bucket) {
    if (!state.diff || !state.diff.comparable) return;
    if (bucket === 'removed') {
      // Deleted statements have no box in the current graph -- the dashed
      // cluster is the only place they exist, and the list names them.
      openDiffDrawer();
      return;
    }
    const ids = (state.diff.changes || [])
      .filter((change) => change.status === bucket && change.node_id != null)
      .map((change) => change.node_id);
    if (!ids.length) return;
    const index = cursor[bucket] % ids.length;
    cursor[bucket] = index + 1;
    focusNode(ids[index], true);
  }

  function findNodeGroup(nodeId) {
    const groups = canvas.querySelectorAll('g.node');
    for (const group of groups) {
      const match = /flowchart-n(\d+)/.exec(group.id || '');
      if (match && Number(match[1]) === Number(nodeId)) return group;
    }
    return null;
  }

  function focusNode(nodeId, revealCode) {
    const group = findNodeGroup(nodeId);
    if (!group) {
      toast('这张图里没有对应节点');
      return;
    }
    const box = viewport.getBoundingClientRect();
    const target = Math.min(1.5, Math.max(state.view.scale, 0.9));
    if (Math.abs(target - state.view.scale) > 0.02) {
      zoomAt(box.width / 2, box.height / 2, target / state.view.scale);
    }
    // Re-measure after the zoom: getBoundingClientRect already includes the
    // canvas transform, so the delta is what has to move.
    const rect = group.getBoundingClientRect();
    state.view.x += (box.left + box.width / 2) - (rect.left + rect.width / 2);
    state.view.y += (box.top + box.height / 2) - (rect.top + rect.height / 2);
    applyView();
    group.classList.add('flash');
    setTimeout(() => group.classList.remove('flash'), 1400);

    if (revealCode) {
      const node = state.nodes.find((item) => item.id === Number(nodeId));
      if (node && node.start_line) {
        focusLines(node.start_line, node.end_line || node.start_line);
      }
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
    // A theme switch re-renders the SVG, which throws the focus rings away
    // with the old one -- put them back on the new drawing.
    if (state.mermaid) {
      drawDiagram(state.mermaid).then((ok) => {
        if (ok) updateFocusPill(applyDiagramFocus());
      });
    }
  });

  // ---------------------------------------------------------------- toolbar
  modeSeg.addEventListener('click', (event) => {
    const button = event.target.closest('.seg-btn');
    if (!button || button.dataset.mode === state.mode) return;
    setMode(button.dataset.mode, true);
  });

  btnRefresh.addEventListener('click', refreshNow);

  btnBaseline.addEventListener('click', () => {
    if (!code.value.trim()) {
      toast('编辑器里还没有代码');
      return;
    }
    // Pin whatever the next successful render produces, not the raw buffer:
    // a baseline that does not parse would poison every later comparison.
    state.pinBaseline = true;
    hideDiff();
    requestRender(false);
  });

  diffbar.addEventListener('click', (event) => {
    const chip = event.target.closest('.chip');
    if (chip) jumpBucket(chip.dataset.bucket);
  });

  diffList.addEventListener('click', (event) => {
    const row = event.target.closest('.drow[data-node]');
    if (row) focusNode(Number(row.dataset.node), true);
  });

  $('btnDiffList').addEventListener('click', () => {
    diffDrawer.hidden ? openDiffDrawer() : (diffDrawer.hidden = true);
  });

  $('btnCloseDiff').addEventListener('click', () => { diffDrawer.hidden = true; });

  $('btnDiffOff').addEventListener('click', () => {
    // Repaint without the highlight classes: hiding the legend alone would
    // leave coloured boxes that no longer have an explanation.
    hideDiff();
    requestRender(false);
  });

  $('btnCopyDiff').addEventListener('click', async () => {
    const text = state.diff && state.diff.text;
    if (!text) {
      toast('没有可复制的对比结果');
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      toast('已复制对比报告');
    } catch (err) {
      toast('复制失败，请手动选中');
    }
  });

  funcSelect.addEventListener('change', () => {
    state.func = funcSelect.value || null;
    // Hand edits are stored per function; load the ones that belong to the
    // function being switched to.
    state.overridesFor = state.func;
    loadOverrides(state.func);
    // A baseline belongs to one function; switching makes it meaningless.
    state.baseline = null;
    hideDiff();
    remember();
    requestRender(false);
  });

  wrapInput.addEventListener('change', () => {
    // Wrapping is a display setting, so it always repaints immediately; if a
    // comparison is on screen it is recomputed instead of dropped.
    requestRender(Boolean(state.diff));
  });

  $('btnDemo').addEventListener('click', async () => {
    try {
      const response = await fetch('/api/demo');
      const data = await response.json();
      code.value = data.source;
      state.func = null;
      state.baseline = null;
      // The example is a different file; the next render re-loads whatever
      // hand edits belong to the function it lands on.
      state.overridesFor = null;
      state.overrides = {};
      hideDiff();
      localStorage.removeItem(STORE.func);
      redrawEditor();
      remember();
      requestRender(false);
    } catch (err) {
      toast('示例加载失败');
    }
  });

  $('btnClear').addEventListener('click', () => {
    code.value = '';
    state.func = null;
    state.baseline = null;
    state.overridesFor = null;
    state.overrides = {};
    hideDiff();
    redrawEditor();
    remember();
    requestRender(false);
    code.focus();
  });

  $('btnMermaid').addEventListener('click', () => {
    drawer.hidden = !drawer.hidden;
    if (!drawer.hidden) {
      diffDrawer.hidden = true;
      rulesDrawer.hidden = true;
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
    setMode(state.mode, false);
    try {
      if (localStorage.getItem(STORE.iface) === '1') setIfaceCollapsed(true);
    } catch (err) { /* private mode: ignore */ }

    let restored = null;
    try { restored = localStorage.getItem(STORE.source); } catch (err) { restored = null; }
    try { state.func = localStorage.getItem(STORE.func); } catch (err) { state.func = null; }
    // Edits for the remembered function load before the first render, so the
    // table never flashes the inferred value for a row the user already fixed.
    state.overridesFor = state.func;
    loadOverrides(state.func);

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
