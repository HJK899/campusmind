/* 错题本：列表 + 录入 + 归因分析 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('wrongbook');
  if (!user) return;
  const esc = ui.esc;
  const listEl = document.getElementById('wqList');

  const TYPE_CLASS = { '概念不清': 'cyan', '计算失误': 'amber', '思路错误': 'rose', '审题问题': 'rose' };

  function item(row) {
    const hasType = !!row.error_type;
    const mastery = Number(row.mastery || 0);
    const masteryClass = mastery >= 70 ? 'green' : mastery >= 50 ? 'amber' : 'rose';
    return (
      '<article class="card wq-item" data-id="' + row.id + '">' +
      '  <div class="spread" style="align-items:flex-start"><div class="wq-q">' + esc(row.question) + '</div>' +
      (hasType ? '<span class="tag ' + (TYPE_CLASS[row.error_type] || '') + '">' + esc(row.error_type) + '</span>' : '<span class="tag off">待归因</span>') +
      '  </div>' +
      '  <div class="wq-ans">我的作答：' + esc(row.student_answer || '（未填）') + '<br/>正确答案：<b>' + esc(row.correct_answer || '（未填）') + '</b></div>' +
      '  <div class="row">' +
      (row.knowledge_point ? '<span class="tag cyan">知识点 · ' + esc(row.knowledge_point) + '</span>' : '') +
      '    <span class="tag ' + masteryClass + '">掌握度 ' + mastery + ' / 100</span>' +
      '    <span class="tag off">来源 · ' + esc(row.source || 'chat') + '</span>' +
      '    <span class="muted small">' + ui.fmtDateTime(row.created_at) + '</span>' +
      '    <div class="grow"></div>' +
      '    <button class="btn btn-sm ' + (hasType ? '' : 'btn-primary') + '" data-analyze="' + row.id + '" type="button">' + (hasType ? '重新归因' : '归因分析') + '</button>' +
      '  </div>' +
      '  <div class="progress" style="max-width:260px"><i style="width:' + mastery + '%"></i></div>' +
      '  <div class="muted small" data-remedy="' + row.id + '"></div>' +
      '</article>'
    );
  }

  function render(rows) {
    if (!rows.length) {
      listEl.innerHTML = '<div class="card"><span class="muted">还没有错题：在左侧录入，或在对话工作台里点「加入错题本」。</span></div>';
      return;
    }
    listEl.innerHTML = rows.map(item).join('');
  }

  async function load() {
    try {
      const rows = await CM.request('GET', '/api/wrong-questions');
      render(rows);
      const profile = await CM.request('GET', '/api/dashboard/summary');
      if (profile.weak_points && profile.weak_points.length) {
        listEl.insertAdjacentHTML('afterbegin',
          '<div class="card tight"><div class="spread"><span class="small muted">画像薄弱点（归因后自动更新）</span>' +
          '<span class="chips">' + profile.weak_points.map(function (w) { return '<span class="tag rose">' + esc(w) + '</span>'; }).join('') + '</span></div></div>');
      }
    } catch (err) {
      listEl.innerHTML = '<div class="card"><div class="alert err">加载失败：' + esc(err.message) + '</div></div>';
    }
  }

  listEl.addEventListener('click', async function (e) {
    const btn = e.target.closest('[data-analyze]');
    if (!btn) return;
    const id = btn.dataset.analyze;
    btn.disabled = true;
    btn.textContent = '分析师思考中…';
    try {
      const res = await CM.request('POST', '/api/wrong-questions/' + id + '/analyze');
      ui.toast('归因完成：' + res.error_type + ' · ' + res.knowledge_point + ' · 掌握度 ' + res.mastery, 'ok');
      await load();
      const tip = listEl.querySelector('[data-remedy="' + id + '"]');
      if (tip) { tip.textContent = '补救动作：' + (res.remedy || ''); }
    } catch (err) {
      ui.toast(err.message, 'err');
      btn.disabled = false;
      btn.textContent = '归因分析';
    }
  });

  document.getElementById('wqForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    const payload = {
      question: document.getElementById('fQuestion').value.trim(),
      student_answer: document.getElementById('fStudent').value.trim(),
      correct_answer: document.getElementById('fCorrect').value.trim(),
      source: document.getElementById('fSource').value,
    };
    if (!payload.question) { ui.toast('题干不能为空'); return; }
    try {
      await CM.request('POST', '/api/wrong-questions', payload);
      ui.toast('已加入错题本', 'ok');
      e.target.reset();
      await load();
    } catch (err) { ui.toast(err.message, 'err'); }
  });

  load();
})();