/* 学习计划：计划卡片 + 任务清单 + 打卡 + 规划官生成 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('plan');
  if (!user) return;
  const esc = ui.esc;
  const plansEl = document.getElementById('plans');

  let plans = [];

  function taskRow(planId, t) {
    const done = !!t.done;
    return (
      '<div class="task' + (done ? ' done' : '') + '">' +
      '<button class="task-check' + (done ? ' on' : '') + '" type="button" data-checkin="' + t.id + '" data-plan="' + planId + '" title="点击打卡/取消">' + (done ? '✓' : '') + '</button>' +
      '<div class="task-main"><div class="task-text">' + esc(t.content) + '</div>' +
      '<div class="task-meta"><span class="prio ' + esc(t.priority) + '">' + ui.prioRank(t.priority) + '优先级</span>' +
      '<span>⏱ ' + (t.estimate_minutes || 30) + ' 分钟</span>' +
      '<span>📅 ' + (t.due_date ? ui.fmtDate(t.due_date) : '未设截止') + '</span></div></div></div>'
    );
  }

  function planCard(p) {
    const tasks = p.tasks || [];
    const done = tasks.filter(function (t) { return t.done; }).length;
    const pct = tasks.length ? Math.round(done * 100 / tasks.length) : 0;
    return (
      '<section class="card plan-card" data-plan="' + p.id + '">' +
      '  <div class="spread" style="flex-wrap:wrap">' +
      '    <div><h3 style="margin:0 0 4px;font-size:17px">' + esc(p.title) + '</h3>' +
      '      <div class="small muted">' + esc(p.milestone || '—') + ' · ' + ui.fmtDate(p.start_date) + ' → ' + ui.fmtDate(p.end_date) +
      '      · <span class="tag' + (p.status === 'active' ? ' green' : ' off') + '">' + esc(p.status || 'active') + '</span></div></div>' +
      '    <div style="min-width:150px"><div class="small muted">' + done + ' / ' + tasks.length + ' 已完成（' + pct + '%）</div>' +
      '      <div class="progress" style="margin-top:6px"><i style="width:' + pct + '%"></i></div></div>' +
      '  </div>' +
      '  <div class="stack" style="gap:8px">' +
      (tasks.length ? tasks.map(function (t) { return taskRow(p.id, t); }).join('') : '<div class="muted small">还没有任务：可以「让规划官生成」或在下方手动添加。</div>') +
      '  </div>' +
      '  <div class="row" style="align-items:center">' +
      '    <input class="input" data-add-input placeholder="添加任务，如：复盘昨天的错题" style="flex:1;min-width:220px" />' +
      '    <select data-add-prio style="width:92px"><option value="high">高</option><option value="mid" selected>中</option><option value="low">低</option></select>' +
      '    <input class="input" data-add-min type="number" value="30" min="5" step="5" style="width:86px" title="预计分钟数" />' +
      '    <input class="input" data-add-due type="date" style="width:146px" title="截止日" />' +
      '    <button class="btn btn-primary btn-sm" type="button" data-add-btn>＋ 添加</button>' +
      '  </div>' +
      '</section>'
    );
  }

  function render() {
    if (!plans.length) {
      plansEl.innerHTML = '<div class="card"><span class="muted">还没有学习计划：在上方输入目标让规划官生成，或点「手动新建计划」。</span></div>';
      return;
    }
    plansEl.innerHTML = plans.map(planCard).join('');
  }

  async function load() {
    try {
      plans = await CM.request('GET', '/api/plans');
      render();
    } catch (err) {
      plansEl.innerHTML = '<div class="card"><div class="alert err">加载失败：' + esc(err.message) + '</div></div>';
    }
  }

  plansEl.addEventListener('click', async function (e) {
    const check = e.target.closest('[data-checkin]');
    if (check) {
      const planId = check.dataset.plan;
      const taskId = check.dataset.checkin;
      try {
        const res = await CM.request('POST', '/api/plans/' + planId + '/tasks/' + taskId + '/checkin');
        ui.toast(res.done ? '打卡成功 ✓' : '已取消打卡', 'ok');
        await load();
      } catch (err) { ui.toast(err.message, 'err'); }
      return;
    }
    const addBtn = e.target.closest('[data-add-btn]');
    if (addBtn) {
      const card = addBtn.closest('[data-plan]');
      const planId = card.dataset.plan;
      const content = card.querySelector('[data-add-input]').value.trim();
      if (!content) { ui.toast('请填写任务内容'); return; }
      const payload = {
        content: content,
        priority: card.querySelector('[data-add-prio]').value,
        estimate_minutes: Number(card.querySelector('[data-add-min]').value) || 30,
        due_date: card.querySelector('[data-add-due]').value || null,
      };
      try {
        await CM.request('POST', '/api/plans/' + planId + '/tasks', payload);
        ui.toast('任务已添加', 'ok');
        await load();
      } catch (err) { ui.toast(err.message, 'err'); }
    }
  });

  document.getElementById('toggleCreate').onclick = function () {
    document.getElementById('createForm').classList.toggle('hidden');
  };

  document.getElementById('createForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    const title = document.getElementById('newTitle').value.trim();
    if (!title) { ui.toast('请填写计划标题'); return; }
    try {
      await CM.request('POST', '/api/plans', {
        title: title,
        milestone: document.getElementById('newMilestone').value.trim(),
        start_date: document.getElementById('newStart').value || null,
        end_date: document.getElementById('newEnd').value || null,
      });
      ui.toast('计划创建成功', 'ok');
      document.getElementById('newTitle').value = '';
      await load();
    } catch (err) { ui.toast(err.message, 'err'); }
  });

  document.getElementById('genBtn').onclick = async function () {
    const btn = this;
    const goal = document.getElementById('genGoal').value.trim() || user.goal || '';
    if (!goal) { ui.toast('请先填写学习目标'); return; }
    btn.disabled = true;
    btn.textContent = '规划官思考中…';
    try {
      const res = await CM.request('POST', '/api/plans/generate', { goal: goal });
      ui.toast('规划官已生成 ' + (res.tasks ? res.tasks.length : 0) + ' 条任务', 'ok');
      await load();
    } catch (err) {
      ui.toast(err.message, 'err');
    } finally {
      btn.disabled = false;
      btn.textContent = '🪄 让规划官生成计划';
    }
  };

  document.getElementById('genGoal').placeholder = user.goal ? ('当前目标：' + user.goal) : '例如：准备算法竞赛，掌握常见图论与动态规划';
  load();
})();