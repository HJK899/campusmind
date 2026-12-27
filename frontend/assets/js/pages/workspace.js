/* 对话工作台：多轮对话、切换智能体、自动调度、回复动作（加入错题/同类题/加入计划） */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('workspace');
  if (!user) return;
  const esc = ui.esc;

  const messagesEl = document.getElementById('messages');
  const inputEl = document.getElementById('input');
  const sendBtn = document.getElementById('sendBtn');
  const autoEl = document.getElementById('autoRoute');
  const idCard = document.getElementById('idCard');

  let agents = [];
  let convId = null;
  let currentAgent = CM.getCurrentAgent();
  let sending = false;

  autoEl.checked = localStorage.getItem('cm_auto') === '1';
  autoEl.onchange = function () { localStorage.setItem('cm_auto', autoEl.checked ? '1' : '0'); renderIdentity(); };

  function scrollBottom() { messagesEl.scrollTop = messagesEl.scrollHeight; }

  function renderIdentity() {
    const a = currentAgent;
    const autoTag = autoEl.checked ? '<span class="tag cyan">调度官已接管</span>' : '<span class="tag green">当前智能体</span>';
    if (!a) {
      idCard.innerHTML = '<div class="agent-avatar">🧭</div><div><div style="font-weight:700">自动调度官</div>' +
        '<div class="small muted">scheduler · 按你的问题自动路由到最合适的智能体</div></div><div class="grow"></div>' + autoTag;
      return;
    }
    idCard.innerHTML =
      '<div class="agent-avatar">' + ui.roleIcon(a.role) + '</div>' +
      '<div><div style="font-weight:700">' + esc(a.name) + '</div>' +
      '<div class="small muted">' + esc(a.role) + ' · ' + esc(a.tags || '') + '</div></div>' +
      '<div class="grow"></div>' + autoTag;
  }

  function addUserMsg(text) {
    messagesEl.insertAdjacentHTML('beforeend',
      '<div class="msg user"><div><div class="who" style="text-align:right">我</div><div class="bubble">' + esc(text) + '</div></div></div>');
    scrollBottom();
  }

  function addBotMsg(content, agent, actions, questionText) {
    const name = agent ? agent.name : '智能体';
    const icon = agent ? ui.roleIcon(agent.role) : '🤖';
    let acts = '';
    if (actions && actions.length) {
      const btns = actions.map(function (a) {
        if (a === 'add_wrong') return '<button class="btn btn-sm" data-act="add_wrong" data-msg="' + esc(questionText || '') + '" type="button">加入错题本</button>';
        if (a === 'similar_question') return '<button class="btn btn-sm" data-act="similar_question" type="button">来道同类题</button>';
        if (a === 'add_plan') return '<button class="btn btn-sm" data-act="add_plan" data-msg="' + esc(questionText || '') + '" type="button">加入计划</button>';
        return '';
      }).join('');
      acts = '<div class="msg-actions">' + btns + '</div>';
    }
    messagesEl.insertAdjacentHTML('beforeend',
      '<div class="msg bot"><div style="min-width:0"><div class="who">' + icon + ' ' + esc(name) + '</div>' +
      '<div class="bubble">' + esc(content) + acts + '</div></div></div>');
    scrollBottom();
  }

  function welcome() {
    const a = currentAgent;
    messagesEl.innerHTML = '';
    addBotMsg(
      a
        ? '我是「' + a.name + '」：' + (a.description || '') + '\n试试在下面输入你的问题；也可以开启上方「自动调度」，让我按你的问题自动换人。'
        : '当前由调度官接管：直接输入问题即可，我会按关键词把它路由给最合适的智能体（规划 / 错题 / 面试 / 算法 / 答疑）。',
      a || { name: '调度官', role: 'scheduler' }, [], ''
    );
  }

  async function send(text) {
    text = (text || '').trim();
    if (!text || sending) return;
    sending = true;
    sendBtn.disabled = true;
    addUserMsg(text);
    inputEl.value = '';
    const payload = { message: text, auto_route: !!autoEl.checked };
    if (convId) payload.conversation_id = convId;
    if (!autoEl.checked && currentAgent) payload.agent_id = currentAgent.id;
    try {
      const data = await CM.request('POST', '/api/chat', payload);
      convId = data.conversation_id;
      if (data.agent) {
        const found = agents.find(function (a) { return a.id === data.agent.id; });
        currentAgent = Object.assign({}, currentAgent || {}, data.agent, found || {});
        renderIdentity();
      }
      addBotMsg(data.reply, data.agent, data.actions || [], text);
    } catch (err) {
      ui.toast(err.message, 'err');
      addBotMsg('（请求失败：' + err.message + '）', null, [], '');
    } finally {
      sending = false;
      sendBtn.disabled = false;
      inputEl.focus();
    }
  }

  function openModal(title, html, onSubmit) {
    const mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML = '<div class="modal"><h3>' + title + '</h3><form id="mForm">' + html +
      '<div class="row" style="justify-content:flex-end;margin-top:14px">' +
      '<button type="button" class="btn" id="mCancel">取消</button>' +
      '<button type="submit" class="btn btn-primary">保存</button></div></form></div>';
    document.body.appendChild(mask);
    mask.querySelector('#mCancel').onclick = function () { mask.remove(); };
    mask.querySelector('#mForm').onsubmit = async function (e) {
      e.preventDefault();
      try {
        await onSubmit(mask);
        mask.remove();
      } catch (err) {
        ui.toast(err.message, 'err');
      }
    };
  }

  async function addWrong(questionText) {
    openModal('加入错题本',
      '<div class="field"><label>题干</label><textarea id="wqQ">' + esc(questionText) + '</textarea></div>' +
      '<div class="field"><label>我的作答（可留空，分析时更准确）</label><textarea id="wqA"></textarea></div>' +
      '<div class="field"><label>正确答案 / 要点（可留空）</label><textarea id="wqC"></textarea></div>',
      async function (mask) {
        const payload = {
          question: mask.querySelector('#wqQ').value.trim(),
          student_answer: mask.querySelector('#wqA').value.trim(),
          correct_answer: mask.querySelector('#wqC').value.trim(),
          source: 'chat',
        };
        if (!payload.question) throw new Error('题干不能为空');
        await CM.request('POST', '/api/wrong-questions', payload);
        ui.toast('已加入错题本，可去「归因分析」', 'ok');
      });
  }

  async function addToPlan(questionText) {
    const content = ('来自对话：' + (questionText || '复习任务')).slice(0, 120);
    let plans = await CM.request('GET', '/api/plans');
    let planId;
    if (plans && plans.length) {
      planId = plans[0].id;
    } else {
      const created = await CM.request('POST', '/api/plans', { title: '对话生成的学习计划', milestone: '把对话里的问题变成可打卡任务' });
      planId = created.id;
    }
    await CM.request('POST', '/api/plans/' + planId + '/tasks', { content: content, priority: 'mid', estimate_minutes: 30 });
    ui.toast('已加入学习计划，去 plan.html 打卡', 'ok');
  }

  messagesEl.addEventListener('click', async function (e) {
    const btn = e.target.closest('[data-act]');
    if (!btn) return;
    const act = btn.dataset.act;
    if (act === 'add_wrong') addWrong(btn.dataset.msg || '');
    if (act === 'similar_question') send('请给我一道同类型的变式题，只给出题目，不要给答案。');
    if (act === 'add_plan') {
      btn.disabled = true;
      try { await addToPlan(btn.dataset.msg || ''); } catch (err) { ui.toast(err.message, 'err'); }
      btn.disabled = false;
    }
  });

  sendBtn.onclick = function () { send(inputEl.value); };
  inputEl.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(inputEl.value); }
  });

  document.getElementById('newChat').onclick = function () { convId = null; welcome(); };

  // 侧边栏：知识库 + 画像 + 快捷提问
  async function refreshKnowledge() {
    try {
      const docs = await CM.request('GET', '/api/knowledge');
      document.getElementById('kbList').innerHTML = docs.length
        ? docs.slice(0, 5).map(function (d) { return '📄 ' + esc(d.title); }).join('<br/>') + '<br/><span class="muted">已接入 RAG：答疑会自动检索相关资料</span>'
        : '还没有资料。<a href="knowledge.html">上传文档</a> 后答疑会自动作为参考上下文。';
    } catch (err) {
      document.getElementById('kbList').textContent = '资料加载失败';
    }
  }

  async function refreshProfile() {
    try {
      const s = await CM.request('GET', '/api/dashboard/summary');
      document.getElementById('weakBox').innerHTML = (s.weak_points && s.weak_points.length)
        ? s.weak_points.map(function (w) { return '<span class="tag rose">' + esc(w) + '</span>'; }).join('')
        : '<span class="muted small">暂无</span>';
      document.getElementById('strongBox').innerHTML = (s.strength_points && s.strength_points.length)
        ? s.strength_points.map(function (w) { return '<span class="tag green">' + esc(w) + '</span>'; }).join('')
        : '<span class="muted small">暂无</span>';
    } catch (err) { /* 静默 */ }
  }

  const QUICK = [
    '帮我规划本周的学习计划',
    '这道动态规划题怎么入手：0-1 背包为什么倒序遍历容量？',
    '帮我归因：一道错题我算成了 90，正确答案是 45，错在哪？',
    '来一次模拟面试',
    '请介绍 Dijkstra 的时间复杂度与易错点',
  ];
  document.getElementById('quick').innerHTML = QUICK.map(function (q) {
    return '<button class="btn btn-sm" type="button" data-q="' + esc(q) + '">' + esc(q.slice(0, 14)) + (q.length > 14 ? '…' : '') + '</button>';
  }).join('');
  document.getElementById('quick').addEventListener('click', function (e) {
    const b = e.target.closest('[data-q]');
    if (b) send(b.dataset.q);
  });

  async function loadLatest() {
    try {
      const list = await CM.request('GET', '/api/chat/conversations');
      if (!list || !list.length) { welcome(); return; }
      const conv = list[0];
      const msgs = await CM.request('GET', '/api/chat/history?conversation_id=' + conv.id);
      convId = conv.id;
      const found = agents.find(function (a) { return a.id === conv.agent_id; });
      if (found) { currentAgent = found; renderIdentity(); }
      messagesEl.innerHTML = '';
      (msgs || []).forEach(function (m) {
        if (m.role === 'user') addUserMsg(m.content || '');
        else if (m.role === 'assistant') {
          const ag = agents.find(function (a) { return a.id === m.agent_id; }) || currentAgent;
          addBotMsg(m.content || '', ag, ['add_wrong', 'similar_question', 'add_plan'], '');
        }
      });
      if (!messagesEl.children.length) welcome();
    } catch (err) {
      welcome();
    }
  }

  async function init() {
    renderIdentity();
    try {
      agents = await CM.request('GET', '/api/agents');
    } catch (err) { agents = []; }
    if (currentAgent && !currentAgent.id) currentAgent = null;
    if (!currentAgent && !autoEl.checked && agents.length) currentAgent = agents[0];
    renderIdentity();
    await refreshKnowledge();
    refreshProfile();
    await loadLatest();
  }

  init();
})();