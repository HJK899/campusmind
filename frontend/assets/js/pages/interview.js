/* 模拟面试：开局抽题 → 多轮追问 → 四维评分雷达 + 改进清单 */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('interview');
  if (!user) return;
  const esc = ui.esc;

  const chatCard = document.getElementById('chatCard');
  const msgs = document.getElementById('ivMessages');
  const input = document.getElementById('ivInput');
  const sendBtn = document.getElementById('ivSend');
  const progress = document.getElementById('ivProgress');
  const resultArea = document.getElementById('resultArea');
  const DIM = [['accuracy', '准确性'], ['logic', '逻辑性'], ['express', '表达'], ['depth', '深度']];

  let sessionId = null;
  let direction = '';
  let round = 0;
  let ended = true;

  async function loadDirections() {
    try {
      const list = await CM.request('GET', '/api/interview/directions');
      document.getElementById('dirSel').innerHTML = list.map(function (d) {
        return '<option value="' + esc(d) + '">' + esc(d) + '</option>';
      }).join('');
    } catch (err) {
      document.getElementById('dirSel').innerHTML = '<option value="后端开发">后端开发</option>';
    }
  }

  function addBubble(role, who, text) {
    msgs.insertAdjacentHTML('beforeend',
      '<div class="msg ' + (role === 'me' ? 'user' : 'bot') + '"><div style="min-width:0;max-width:100%">' +
      '<div class="who">' + esc(who) + '</div><div class="bubble">' + esc(text) + '</div></div></div>');
    msgs.scrollTop = msgs.scrollHeight;
  }

  document.getElementById('startBtn').onclick = async function () {
    const btn = this;
    direction = document.getElementById('dirSel').value;
    btn.disabled = true;
    resultArea.innerHTML = '';
    try {
      const res = await CM.request('POST', '/api/interview/start', { direction: direction });
      sessionId = res.session_id;
      round = 1;
      ended = false;
      chatCard.classList.remove('hidden');
      msgs.innerHTML = '';
      addBubble('bot', '面试官 · ' + direction, res.question);
      progress.textContent = '第 1 / 3 轮 · 连续追问中，请尽量结合项目或场景作答';
      input.value = '';
      input.focus();
    } catch (err) {
      ui.toast(err.message, 'err');
    } finally {
      btn.disabled = false;
    }
  };

  async function submitAnswer() {
    if (ended || !sessionId) { ui.toast('请先点击「开始面试」'); return; }
    const answer = input.value.trim();
    if (!answer) { ui.toast('请先作答'); return; }
    addBubble('me', '我', answer);
    input.value = '';
    sendBtn.disabled = true;
    try {
      const res = await CM.request('POST', '/api/interview/evaluate', { session_id: sessionId, answer: answer });
      if (res.follow_up) {
        round += 1;
        addBubble('bot', '面试官 · 追问', res.follow_up);
        progress.textContent = '第 ' + round + ' / 3 轮 · 面试官正在根据你的回答追问';
      } else {
        ended = true;
        progress.textContent = '面试结束，已生成评分';
        chatCard.classList.add('hidden');
        renderResult(res);
      }
    } catch (err) {
      ui.toast(err.message, 'err');
    } finally {
      sendBtn.disabled = false;
    }
  }
  sendBtn.onclick = submitAnswer;
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); submitAnswer(); }
  });

  function renderResult(res) {
    const scores = res.scores || {};
    const cards = DIM.map(function (d) {
      return '<div class="card stat-card"><div class="stat-num">' + Number(scores[d[0]] || 0) + '</div><div class="stat-label">' + d[1] + '</div></div>';
    }).join('');
    const list = (res.improvements || []).map(function (s) { return '<li>' + esc(s) + '</li>'; }).join('');
    resultArea.innerHTML =
      '<div class="grid cols-4">' + cards + '</div>' +
      '<div class="grid cols-2" style="margin-top:16px">' +
      '  <section class="card"><b>四维评分雷达</b><div class="chart" id="ivRadar" style="height:300px"></div></section>' +
      '  <section class="card"><b>面试官点评</b><p style="margin-top:10px;line-height:1.8">' + esc(res.comment || '') + '</p>' +
      '    <b style="display:block;margin-top:12px">改进清单</b><ul style="margin:8px 0 0 18px;line-height:1.9;padding:0">' + list + '</ul>' +
      '    <div class="row" style="margin-top:14px"><button class="btn btn-primary btn-sm" id="againBtn" type="button">再来一轮</button>' +
      '    <a class="btn btn-sm" href="dashboard.html">看板已更新 →</a></div></section>' +
      '</div>';

    const el = document.getElementById('ivRadar');
    const vals = [Number(scores.accuracy || 0), Number(scores.logic || 0), Number(scores.express || 0), Number(scores.depth || 0)];
    if (!window.echarts) {
      ui.chartFallback(el, '准确性 ' + vals[0] + ' · 逻辑性 ' + vals[1] + ' · 表达 ' + vals[2] + ' · 深度 ' + vals[3]);
    } else {
      const chart = window.echarts.init(el);
      chart.setOption({
        radar: {
          indicator: DIM.map(function (d) { return { name: d[1], max: 100 }; }),
          splitLine: { lineStyle: { color: 'rgba(255,255,255,0.14)' } },
          axisLine: { lineStyle: { color: 'rgba(255,255,255,0.18)' } },
          axisName: { color: '#c7d4ff', fontSize: 13 },
          splitArea: { areaStyle: { color: ['rgba(255,255,255,0.02)', 'rgba(255,255,255,0.04)'] } },
        },
        series: [{
          type: 'radar', data: [{ value: vals, name: '四维评分', lineStyle: { color: '#8b5cf6', width: 2.5 }, itemStyle: { color: '#22d3ee' }, areaStyle: { color: 'rgba(139,92,246,0.35)' } }],
        }],
      });
      window.addEventListener('resize', function () { chart.resize(); });
    }
    document.getElementById('againBtn').onclick = function () {
      resultArea.innerHTML = '';
      msgs.innerHTML = '';
      sessionId = null; ended = true; round = 0;
      document.getElementById('startBtn').click();
    };
  }

  loadDirections();
})();