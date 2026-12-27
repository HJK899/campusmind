/* 知识资料库（RAG）：列表 / 新增 / 删除 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('knowledge');
  if (!user) return;
  const esc = ui.esc;
  const listEl = document.getElementById('kbList');

  function card(d) {
    return (
      '<article class="card" data-id="' + d.id + '">' +
      '  <div class="spread" style="align-items:flex-start"><b>' + esc(d.title) + '</b>' +
      '    <div class="row"><span class="muted small">' + ui.fmtDateTime(d.created_at) + '</span>' +
      '    <button class="btn btn-sm btn-danger" type="button" data-del="' + d.id + '">删除</button></div>' +
      '  </div>' +
      '  <div class="wq-ans" style="margin-top:8px;white-space:pre-wrap;max-height:120px;overflow:hidden">' + esc((d.content || '').slice(0, 300)) + ((d.content || '').length > 300 ? '…' : '') + '</div>' +
      '</article>'
    );
  }

  async function load() {
    try {
      const docs = await CM.request('GET', '/api/knowledge');
      listEl.innerHTML = docs.length ? docs.map(card).join('')
        : '<div class="card"><span class="muted">资料库还是空的：在左侧粘贴一段课程笔记试试，回到工作台提问时会被引用。</span></div>';
    } catch (err) {
      listEl.innerHTML = '<div class="card"><div class="alert err">加载失败：' + esc(err.message) + '</div></div>';
    }
  }

  listEl.addEventListener('click', async function (e) {
    const btn = e.target.closest('[data-del]');
    if (!btn) return;
    if (!confirm('确定删除这份资料吗？')) return;
    try {
      await CM.request('DELETE', '/api/knowledge/' + btn.dataset.del);
      ui.toast('已删除', 'ok');
      await load();
    } catch (err) { ui.toast(err.message, 'err'); }
  });

  document.getElementById('kbForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    const payload = { title: document.getElementById('kbTitle').value.trim(), content: document.getElementById('kbContent').value.trim() };
    if (!payload.title || !payload.content) { ui.toast('标题和正文都要填写'); return; }
    try {
      await CM.request('POST', '/api/knowledge', payload);
      ui.toast('资料已入库，去工作台提问试试', 'ok');
      e.target.reset();
      await load();
    } catch (err) { ui.toast(err.message, 'err'); }
  });

  load();
})();