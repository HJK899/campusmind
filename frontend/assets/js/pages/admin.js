/* 智能体配置页：列表 / 新建 / 编辑（名称、标签、Prompt、职责、启用状态） */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('admin');
  if (!user) return;
  const esc = ui.esc;

  const rowsEl = document.getElementById('rows');
  const mask = document.getElementById('editMask');
  const form = document.getElementById('editForm');
  let all = [];

  function row(a) {
    return (
      '<tr data-id="' + a.id + '">' +
      '<td class="muted">' + a.id + '</td>' +
      '<td><b>' + esc(a.name) + '</b></td>' +
      '<td><span class="tag">' + esc(a.role) + '</span></td>' +
      '<td class="muted">' + esc(a.tags || '—') + '</td>' +
      '<td>' + a.sort_no + '</td>' +
      '<td>' + (a.enabled ? '<span class="tag green">启用</span>' : '<span class="tag off">停用</span>') + '</td>' +
      '<td><button class="btn btn-sm" type="button" data-edit="' + a.id + '">编辑</button></td>' +
      '</tr>'
    );
  }

  async function load() {
    try {
      all = await CM.request('GET', '/api/agents/all');
      rowsEl.innerHTML = all.map(row).join('');
    } catch (err) {
      rowsEl.innerHTML = '<tr><td colspan="7"><div class="alert err">加载失败：' + esc(err.message) + '</div></td></tr>';
    }
  }

  function openEdit(agent) {
    document.getElementById('editTitle').textContent = agent ? '编辑智能体 · ' + agent.name : '新建智能体';
    document.getElementById('eName').value = agent ? agent.name : '';
    document.getElementById('eRole').value = agent ? agent.role : '';
    document.getElementById('eRole').disabled = false;
    document.getElementById('eTags').value = agent ? agent.tags || '' : '';
    document.getElementById('eDesc').value = agent ? agent.description || '' : '';
    document.getElementById('ePrompt').value = agent ? agent.system_prompt || '' : '';
    document.getElementById('eTemp').value = agent ? (agent.temperature != null ? agent.temperature : 0.7) : 0.7;
    document.getElementById('eSort').value = agent ? agent.sort_no : 99;
    document.getElementById('eEnabled').value = agent && !agent.enabled ? '0' : '1';
    form.dataset.id = agent ? agent.id : '';
    mask.classList.remove('hidden');
  }

  document.getElementById('eCancel').onclick = function () { mask.classList.add('hidden'); };
  mask.addEventListener('click', function (e) { if (e.target === mask) mask.classList.add('hidden'); });

  document.getElementById('newBtn').onclick = function () { openEdit(null); };

  rowsEl.addEventListener('click', function (e) {
    const btn = e.target.closest('[data-edit]');
    if (!btn) return;
    const id = Number(btn.dataset.edit);
    openEdit(all.find(function (a) { return a.id === id; }));
  });

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    const id = form.dataset.id ? Number(form.dataset.id) : null;
    const temperature = Number(document.getElementById('eTemp').value);
    const payload = {
      name: document.getElementById('eName').value.trim(),
      role: document.getElementById('eRole').value.trim(),
      tags: document.getElementById('eTags').value.trim(),
      description: document.getElementById('eDesc').value.trim(),
      system_prompt: document.getElementById('ePrompt').value,
      params: JSON.stringify({ temperature: isNaN(temperature) ? 0.7 : temperature }),
      sort_no: Number(document.getElementById('eSort').value) || 99,
      enabled: Number(document.getElementById('eEnabled').value),
    };
    if (!payload.name || !payload.role) { ui.toast('名称和 role 不能为空', 'err'); return; }
    try {
      if (id) await CM.request('PUT', '/api/agents/' + id, payload);
      else await CM.request('POST', '/api/agents', payload);
      ui.toast('已保存：' + payload.name + '（刷新广场即可见）', 'ok');
      mask.classList.add('hidden');
      await load();
    } catch (err) {
      ui.toast(err.message, 'err');
    }
  });

  load();
})();