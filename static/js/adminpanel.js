(function () {
  var shell = document.querySelector('.ap-shell');
  var btn = document.getElementById('apMenuBtn');
  var backdrop = document.getElementById('apBackdrop');
  if (!shell || !btn) return;

  function open() {
    shell.classList.add('is-open');
    if (backdrop) backdrop.hidden = false;
  }
  function close() {
    shell.classList.remove('is-open');
    if (backdrop) backdrop.hidden = true;
  }
  function toggle() {
    if (shell.classList.contains('is-open')) close();
    else open();
  }

  btn.addEventListener('click', toggle);
  if (backdrop) backdrop.addEventListener('click', close);
  window.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') close();
  });
})();

/* confirm before publishing / restoring, and filter drop-downs that apply at once
   (kept here instead of inline onsubmit / onchange so the site can use a strict Content-Security-Policy) */
(function () {
  document.addEventListener('submit', function (e) {
    var msg = e.target.getAttribute && e.target.getAttribute('data-confirm');
    if (msg && !window.confirm(msg)) e.preventDefault();
  });
  document.addEventListener('change', function (e) {
    if (e.target.hasAttribute && e.target.hasAttribute('data-autosubmit') && e.target.form) e.target.form.submit();
  });
})();

/* Site Settings → colour scheme: show the three colour pickers only for "Custom colours",
   keep the custom card's swatches in step with the pickers, and point "Preview" at the chosen scheme */
(function () {
  var picker = document.querySelector('[data-scheme-picker]');
  if (!picker) return;
  var form = picker.closest('form');
  var names = ['primary', 'accent', 'dark'];
  var inputs = names.map(function (n) { return form.querySelector('[name="color_' + n + '"]'); });
  var custom = picker.querySelector('[data-scheme-custom]');
  var preview = form.querySelector('[data-scheme-preview]');

  function update() {
    var chosen = picker.querySelector('input:checked');
    var key = chosen ? chosen.value : '';
    var isCustom = key === 'custom';
    inputs.forEach(function (input, i) {
      if (!input) return;
      var box = input.closest('[data-field]');
      if (box) box.hidden = !isCustom;
      custom.style.setProperty('--c' + (i + 1), input.value);
    });
    var q = '?scheme=' + encodeURIComponent(key);
    if (isCustom) inputs.forEach(function (input, i) { if (input) q += '&' + names[i] + '=' + encodeURIComponent(input.value); });
    if (preview) preview.href = '/' + q;
  }
  picker.addEventListener('change', update);
  inputs.forEach(function (input) { if (input) input.addEventListener('input', update); });
  update();
})();

/* Copy buttons (dashboard: sitemap address). */
document.addEventListener('click', function (e) {
  var btn = e.target.closest('[data-copy]');
  if (!btn || !navigator.clipboard) return;
  navigator.clipboard.writeText(btn.getAttribute('data-copy')).then(function () {
    var label = btn.textContent;
    btn.textContent = 'Copied';
    setTimeout(function () { btn.textContent = label; }, 1500);
  });
});

/* Small status notice (bottom corner), e.g. "Order saved". */
function apToast(text, isError) {
  var t = document.createElement('div');
  t.className = 'ap-toast' + (isError ? ' is-error' : '');
  t.setAttribute('role', isError ? 'alert' : 'status');
  t.textContent = text;
  document.body.appendChild(t);
  setTimeout(function () { t.classList.add('is-leaving'); }, 2200);
  setTimeout(function () { t.remove(); }, 2700);
}

/* Lists: tick rows, choose an action, Apply (the button stays off until both are chosen). */
(function () {
  var form = document.querySelector('[data-bulk]');
  if (!form) return;
  var all = document.querySelector('[data-bulk-all]');
  var items = [].slice.call(document.querySelectorAll('[data-bulk-item]'));
  var count = form.querySelector('[data-bulk-count]');
  var action = form.querySelector('[data-bulk-action]');
  var apply = form.querySelector('[data-bulk-apply]');
  var idle = count.textContent;

  function update() {
    var n = items.filter(function (i) { return i.checked; }).length;
    count.textContent = n ? n + ' selected' : idle;
    form.classList.toggle('has-selection', n > 0);
    apply.disabled = !(n && action.value);
    if (all) {
      all.checked = n > 0 && n === items.length;
      all.indeterminate = n > 0 && n < items.length;
    }
    items.forEach(function (i) { i.closest('tr').classList.toggle('is-selected', i.checked); });
  }
  if (all) all.addEventListener('change', function () {
    items.forEach(function (i) { i.checked = all.checked; });
    update();
  });
  items.forEach(function (i) { i.addEventListener('change', update); });
  action.addEventListener('change', update);
  var plain = form.getAttribute('data-confirm');
  form.addEventListener('submit', function () {  /* runs before the shared confirm handler further up */
    form.setAttribute('data-confirm', action.value === 'delete' ? form.getAttribute('data-delete-confirm') : plain);
  }, true);
  update();
})();

/* Drag-and-drop ordering: a table body with data-sort-url, rows with data-id and a .ap-drag handle.
   Pointer events, so it works with a mouse, a finger and a pen; arrow keys on the handle move a row too.
   The new order is saved at once (POST ids in order) and the Order column is renumbered 10, 20, 30… */
(function () {
  var token = document.querySelector('input[name="csrfmiddlewaretoken"]');
  [].forEach.call(document.querySelectorAll('[data-sort-url]'), function (tbody) {
    var dragging = null;
    var before = order();

    function rows() { return [].slice.call(tbody.querySelectorAll(':scope > tr')); }
    function order() { return rows().map(function (r) { return r.getAttribute('data-id'); }).join(','); }

    function save() {
      var now = order();
      if (now === before) return;
      var data = new FormData();
      if (token) data.append('csrfmiddlewaretoken', token.value);
      rows().forEach(function (r, i) {
        data.append('ids', r.getAttribute('data-id'));
        var cell = r.querySelector('[data-order-cell]');
        if (cell) cell.textContent = (i + 1) * 10;
      });
      fetch(tbody.getAttribute('data-sort-url'), { method: 'POST', body: data, credentials: 'same-origin' })
        .then(function (res) { return res.json().then(function (body) { return { ok: res.ok, body: body }; }); })
        .then(function (r) {
          if (!r.ok) throw new Error(r.body.error || 'error');
          before = now;
          apToast('Order saved');
        })
        .catch(function (e) {
          apToast(e.message && e.message !== 'error' ? e.message : 'The order could not be saved. Reload the page and try again.', true);
        });
    }

    tbody.addEventListener('pointerdown', function (e) {
      var handle = e.target.closest('.ap-drag');
      if (!handle || e.button > 0) return;
      dragging = handle.closest('tr');
      dragging.classList.add('is-dragging');
      handle.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    tbody.addEventListener('pointermove', function (e) {
      if (!dragging) return;
      var next = null;
      rows().some(function (r) {
        if (r === dragging) return false;
        var box = r.getBoundingClientRect();
        if (e.clientY < box.top + box.height / 2) { next = r; return true; }
        return false;
      });
      if (next !== dragging.nextElementSibling) tbody.insertBefore(dragging, next);
    });
    function drop() {
      if (!dragging) return;
      dragging.classList.remove('is-dragging');
      dragging = null;
      save();
    }
    tbody.addEventListener('pointerup', drop);
    tbody.addEventListener('pointercancel', drop);
    tbody.addEventListener('keydown', function (e) {
      var handle = e.target.closest('.ap-drag');
      if (!handle || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return;
      var row = handle.closest('tr');
      var sibling = e.key === 'ArrowUp' ? row.previousElementSibling : row.nextElementSibling;
      if (!sibling) return;
      e.preventDefault();
      tbody.insertBefore(row, e.key === 'ArrowUp' ? sibling : sibling.nextElementSibling);
      handle.focus();
      save();
    });
  });
})();

/* Media library: drop photos on the upload box, and show which files were chosen. */
(function () {
  var zone = document.querySelector('[data-dropzone]');
  if (!zone) return;
  var input = zone.querySelector('[data-dropzone-input]');
  var label = zone.querySelector('[data-dropzone-files]');
  function show() {
    var n = input.files.length;
    if (n) label.textContent = n === 1 ? input.files[0].name : n + ' photos chosen';
    zone.classList.toggle('has-files', n > 0);
  }
  input.addEventListener('change', show);
  ['dragenter', 'dragover'].forEach(function (t) {
    zone.addEventListener(t, function (e) { e.preventDefault(); zone.classList.add('is-over'); });
  });
  ['dragleave', 'drop'].forEach(function (t) {
    zone.addEventListener(t, function () { zone.classList.remove('is-over'); });
  });
  zone.addEventListener('drop', function (e) {
    e.preventDefault();
    if (e.dataTransfer && e.dataTransfer.files.length) { input.files = e.dataTransfer.files; show(); }
  });
})();
