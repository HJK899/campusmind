/* 数据看板：雷达图 + 近 7 天趋势折线 + 完成率（ECharts 加载失败时降级为文字） */
(function () {
  const CM = window.CM;
  const ui = CM.ui;
  const user = ui.initPage('dashboard');
  if (!user) return;
  const esc = ui.esc;

  const DIM_LABEL = { concept: '概念', logic: '逻辑', compute: '计算', express: '表达' };
  const DEMO = {
    radar: { concept: 68, logic: 62, compute: 78, express: 66 },
    trend: [
      { date: '', practice: 2, wrong: 1 }, { date: '', practice: 3, wrong: 0 }, { date: '', practice: 1, wrong: 1 },
      { date: '', practice: 4, wrong: 2 }, { date: '', practice: 2, wrong: 0 }, { date: '', practice: 3, wrong: 1 }, { date: '', practice: 5, wrong: 2 },
    ],
    completion_rate: 25, weak_points: ['动态规划', '图论'], strength_points: ['计算能力'],
  };

  function drawRadar(data) {
    const el = document.getElementById('radarChart');
    const r = data.radar || {};
    const values = [Number(r.concept || 0), Number(r.logic || 0), Number(r.compute || 0), Number(r.express || 0)];
    if (!window.echarts) {
      ui.chartFallback(el, '概念 ' + values[0] + ' · 逻辑 ' + values[1] + ' · 计算 ' + values[2] + ' · 表达 ' + values[3]);
      return;
    }
    const chart = window.echarts.init(el);
    chart.setOption({
      radar: {
        indicator: Object.keys(DIM_LABEL).map(function (k) { return { name: DIM_LABEL[k], max: 100 }; }),
        splitLine: { lineStyle: { color: 'rgba(255,255,255,0.14)' } },
        axisLine: { lineStyle: { color: 'rgba(255,255,255,0.18)' } },
        axisName: { color: '#c7d4ff', fontSize: 13 },
        splitArea: { areaStyle: { color: ['rgba(255,255,255,0.02)', 'rgba(255,255,255,0.04)'] } },
      },
      series: [{
        type: 'radar',
        symbolSize: 6,
        data: [{
          value: values, name: '能力雷达',
          lineStyle: { color: '#6d8bff', width: 2.5 },
          itemStyle: { color: '#22d3ee' },
          areaStyle: { color: 'rgba(109,139,255,0.35)' },
        }],
      }],
    });
    window.addEventListener('resize', function () { chart.resize(); });
  }

  function drawTrend(data) {
    const el = document.getElementById('trendChart');
    const trend = data.trend || [];
    if (!window.echarts) {
      ui.chartFallback(el, trend.map(function (p) { return (p.date || '').slice(5) + ' 练习 ' + p.practice + ' / 错题 ' + p.wrong; }).join('；'));
      return;
    }
    const chart = window.echarts.init(el);
    chart.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['练习量', '错题'], textStyle: { color: '#98a3c7' }, top: 0 },
      grid: { left: 40, right: 18, top: 34, bottom: 26 },
      xAxis: { type: 'category', data: trend.map(function (p) { return (p.date || '').slice(5); }),
        axisLine: { lineStyle: { color: 'rgba(255,255,255,0.2)' } }, axisLabel: { color: '#98a3c7' } },
      yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } }, axisLabel: { color: '#98a3c7' } },
      series: [
        { name: '练习量', type: 'line', smooth: true, data: trend.map(function (p) { return p.practice; }),
          lineStyle: { width: 3, color: '#6d8bff' }, itemStyle: { color: '#6d8bff' }, areaStyle: { color: 'rgba(109,139,255,0.18)' } },
        { name: '错题', type: 'line', smooth: true, data: trend.map(function (p) { return p.wrong; }),
          lineStyle: { width: 2, color: '#fb7185' }, itemStyle: { color: '#fb7185' } },
      ],
    });
    window.addEventListener('resize', function () { chart.resize(); });
  }

  function chips(elId, list, cls) {
    const el = document.getElementById(elId);
    el.innerHTML = list && list.length
      ? list.map(function (w) { return '<span class="tag ' + cls + '">' + esc(w) + '</span>'; }).join('')
      : '<span class="muted small">暂无数据</span>';
  }

  function render(data) {
    const r = data.radar || {};
    const avg = Math.round((Number(r.concept || 0) + Number(r.logic || 0) + Number(r.compute || 0) + Number(r.express || 0)) / 4);
    const practiceSum = (data.trend || []).reduce(function (a, p) { return a + Number(p.practice || 0); }, 0);
    const wrongSum = (data.trend || []).reduce(function (a, p) { return a + Number(p.wrong || 0); }, 0);
    document.getElementById('sCompletion').textContent = (data.completion_rate || 0) + '%';
    document.getElementById('sPractice').textContent = practiceSum;
    document.getElementById('sWrong').textContent = wrongSum;
    document.getElementById('sRadar').textContent = avg;
    chips('weakChips', data.weak_points, 'rose');
    chips('strongChips', data.strength_points, 'green');
    drawRadar(data);
    drawTrend(data);
  }

  (async function () {
    try {
      const data = await CM.request('GET', '/api/dashboard/summary');
      render(data);
    } catch (err) {
      const hint = document.getElementById('hint');
      hint.textContent = '加载失败，已展示示例数据（' + err.message + '）';
      hint.classList.remove('hidden');
      render(DEMO);
    }
  })();
})();