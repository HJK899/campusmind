/* 能力测评：出题 → 作答 → 批改 → 回写画像 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('assessment');
  if (!user) return;
  const esc = ui.esc;
  const area = document.getElementById('quizArea');
  const DIM_LABEL = { concept: '概念', logic: '逻辑', compute: '计算', express: '表达' };

  let items = [];
  let answers = {};
  let currentType = 'diagnosis';

  function renderQuiz() {
    area.innerHTML =
      '<div class="card"><div class="spread"><b>共 ' + items.length + ' 题 · 单选题</b><span class="small muted">选择后点底部「提交批改」</span></div>' +
      '<div class="stack" style="margin-top:12px">' +
      items.map(function (it) {
        const opts = (it.options || []).map(function (op) {
          const letter = String(op).trim().charAt(0).toUpperCase();
          return '<div class="q-opt" data-item="' + it.id + '" data-letter="' + letter + '">' + esc(op) + '</div>';
        }).join('');
        return '<div class="q-item"><div class="q-title">' + it.id + '. ' + esc(it.question) + '</div>' + opts + '</div>';
      }).join('') +
      '</div>' +
      '<div class="row" style="margin-top:14px;justify-content:flex-end">' +
      '<button class="btn" id="quizReset" type="button">放弃本轮</button>' +
      '<button class="btn btn-primary" id="submitQuiz" type="button">提交批改</button></div></div>';

    area.querySelectorAll('.q-opt').forEach(function (opt) {
      opt.onclick = function () {
        const itemId = Number(opt.dataset.item);
        answers[itemId] = opt.dataset.letter;
        area.querySelectorAll('.q-opt[data-item="' + itemId + '"]').forEach(function (el) {
          el.classList.toggle('on', el === opt);
        });
      };
    });

    document.getElementById('quizReset').onclick = function () { items = []; answers = {}; area.innerHTML = ''; };
    document.getElementById('submitQuiz').onclick = submit;
  }

  async function start() {
    currentType = document.getElementById('typeSel').value;
    const btn = document.getElementById('startBtn');
    btn.disabled = true;
    btn.textContent = '组卷中…';
    try {
      const res = await CM.request('POST', '/api/assessment/generate', { type: currentType });
      items = res.items || [];
      answers = {};
      renderQuiz();
      ui.toast('已按你的薄弱点生成 ' + items.length + ' 题', 'ok');
    } catch (err) {
      ui.toast(err.message, 'err');
    } finally {
      btn.disabled = false;
      btn.textContent = '开始测评';
    }
  }

  async function submit() {
    if (!items.length) return;
    const missing = items.filter(function (it) { return !answers[it.id]; }).length;
    if (missing > 0) { ui.toast('还有 ' + missing + ' 题未作答', 'err'); return; }
    const payload = {
      type: currentType,
      answers: items.map(function (it) { return { item_id: it.id, answer: answers[it.id] }; }),
    };
    try {
      const res = await CM.request('POST', '/api/assessment/submit', payload);
      renderResult(res);
    } catch (err) { ui.toast(err.message, 'err'); }
  }

  function renderResult(res) {
    const detail = res.mastery_detail || {};
    const prof = res.updated_profile || {};
    const dims = ['concept', 'logic', 'compute', 'express'].map(function (d) {
      const v = Number(detail[d] || 0);
      return '<div style="min-width:120px;flex:1"><div class="spread"><span class="small">' + DIM_LABEL[d] + '</span><span class="small">' + v + '</span></div>' +
        '<div class="progress" style="margin-top:6px"><i style="width:' + v + '%"></i></div></div>';
    }).join('');
    area.innerHTML =
      '<div class="card"><div class="row" style="align-items:center;gap:18px">' +
      '<div class="stat-num" style="font-size:40px">' + res.score + '<span style="font-size:14px;color:var(--muted)"> 分</span></div>' +
      '<div style="flex:1"><div>' + esc(res.summary || '') + '</div>' +
      '<div class="row" style="margin-top:12px;gap:18px">' + dims + '</div></div></div>' +
      '<div class="row" style="margin-top:16px">' +
      (prof.weak_points && prof.weak_points.length ? '<span class="small muted">当前薄弱点：</span>' + prof.weak_points.map(function (w) { return '<span class="tag rose">' + esc(w) + '</span>'; }).join('') : '') +
      '</div>' +
      '<div class="row" style="margin-top:16px"><button class="btn btn-primary" id="againBtn" type="button">再来一轮</button>' +
      ' <a class="btn" href="dashboard.html">去数据看板看变化 →</a>' +
      ' <a class="btn btn-ghost" href="wrongbook.html">把错题记入错题本</a></div></div>';
    document.getElementById('againBtn').onclick = function () { items = []; answers = {}; area.innerHTML = ''; };
  }

  document.getElementById('startBtn').onclick = start;
})();