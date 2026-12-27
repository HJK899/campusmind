/* 智能体广场：卡片网格 + 启用 → 工作台 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('plaza');
  if (!user) return;

  const grid = document.getElementById('grid');

  function card(a) {
    const tags = String(a.tags || '').split(',').filter(Boolean).map(function (t) {
      return '<span class="tag cyan">' + ui.esc(t.trim()) + '</span>';
    }).join('');
    const enabled = a.enabled ? '<span class="tag green"><span class="badge-dot"></span>已启用</span>' : '<span class="tag off">已停用</span>';
    return (
      '<article class="card agent-card" data-id="' + a.id + '">' +
      '  <div class="glow"></div>' +
      '  <div class="row" style="justify-content:space-between;align-items:flex-start">' +
      '    <div class="agent-avatar">' + ui.roleIcon(a.role) + '</div>' + enabled +
      '  </div>' +
      '  <div><h3>' + ui.esc(a.name) + '</h3><div class="role">' + ui.esc(a.role) + '</div></div>' +
      '  <div class="desc">' + ui.esc(a.description || '') + '</div>' +
      '  <div class="chips">' + tags + '</div>' +
      '  <button class="btn btn-primary btn-sm" type="button" data-enable="' + a.id + '">启用该智能体 →</button>' +
      '</article>'
    );
  }

  function render(list) {
    if (!list.length) {
      grid.innerHTML = '<div class="card"><span class="muted">暂无启用的智能体，请去 admin.html 启用或新增。</span></div>';
      return;
    }
    grid.innerHTML = list.map(card).join('');
    grid.querySelectorAll('[data-enable]').forEach(function (btn) {
      btn.onclick = function () {
        const id = Number(btn.dataset.enable);
        const agent = list.find(function (x) { return x.id === id; });
        CM.setCurrentAgent(agent);
        localStorage.setItem('cm_auto', '0');
        location.href = 'workspace.html';
      };
    });
  }

  async function load() {
    try {
      const list = await CM.request('GET', '/api/agents');
      render(list);
    } catch (err) {
      grid.innerHTML = '<div class="card"><div class="alert err">加载失败：' + ui.esc(err.message) + '</div></div>';
    }
  }

  document.getElementById('autoBtn').onclick = function () {
    localStorage.setItem('cm_auto', '1');
    location.href = 'workspace.html';
  };

  load();
})();