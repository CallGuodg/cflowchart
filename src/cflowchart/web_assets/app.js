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

  const state = {
    func: null,
    functions: [],
    nodes: [],
    mermaid: '',
    // interface of the function currently drawn: parameters, directions and
    // the span the highlight may touch.  Comes from the server, never guessed
    // here, so the table and the diagram can never disagree.
    iface: null,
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
      if (cls === 'var') cls = 'tok-' + (dirs.get(token) || 'in');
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
    const span = dirs.size ? functionSpan(source) : null;
    if (!span) return paintSegment(source, PLAIN_CODE.re, PLAIN_CODE.classes, dirs) + '\n';

    const { re, classes } = buildCodeRegex(Array.from(dirs.keys()));
    return paintSegment(source.slice(0, span.from), PLAIN_CODE.re, PLAIN_CODE.classes, dirs) +
      paintSegment(source.slice(span.from, span.to), re, classes, dirs) +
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
  // of the code, not of the pointer syntax.  The page only formats and copies.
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
    bits.push(info.returns_value ? '返回 ' + (info.return_type || '?') : '无返回值');
    ifaceMeta.textContent = bits.join(' · ');

    ifaceEmpty.hidden = rows.length > 0;
    ifaceRows.innerHTML = rows.map((row) => {
      const line = row.line ? ' data-line="' + row.line + '"' : '';
      const origin = row.origin || 'param';
      return '<tr class="dir-' + row.dir + ' org-' + origin + '"' + line + '>' +
        '<td class="iv-name">' + escapeHtml(row.name) + '</td>' +
        '<td><span class="org-tag ' + origin + '">' +
          escapeHtml(row.origin_label || '参数') + '</span></td>' +
        '<td class="iv-type">' + escapeHtml(row.type || '—') + '</td>' +
        '<td><span class="dir-tag ' + row.dir + '">' + escapeHtml(row.label) + '</span></td>' +
        '<td class="iv-note">' + escapeHtml(row.note || '') + '</td>' +
        '</tr>';
    }).join('');
  }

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

  ifaceRows.addEventListener('click', (event) => {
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
    if (state.mermaid) drawDiagram(state.mermaid);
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
