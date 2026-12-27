/* 公共部分：导航壳、登录态校验、通用渲染函数 */
(function () {
  const CM = window.CM || (window.CM = {});
  const SCENES = { course: '课程学习', postgraduate: '考研备考', contest: '算法竞赛', english: '英语四六级' };
  const LEVELS = { beginner: '入门', intermediate: '中级', advanced: '进阶' };
  const ROLE_META = {
    tutor: { icon: '📘' },
    coach: { icon: '♟️' },
    planner: { icon: '🗺️' },
    analyzer: { icon: '🔎' },
    interviewer: { icon: '🎙️' },
  };
  const NAV = [
    { key: 'plaza', href: 'plaza.html', label: '智能体广场', ic: '🧭' },
    { key: 'workspace', href: 'workspace.html', label: '对话工作台', ic: '💬' },
    { key: 'plan', href: 'plan.html', label: '学习计划', ic: '🗓️' },
    { key: 'wrongbook', href: 'wrongbook.html', label: '错题本', ic: '📕' },
    { key: 'assessment', href: 'assessment.html', label: '能力测评', ic: '🧪' },
    { key: 'dashboard', href: 'dashboard.html', label: '数据看板', ic: '📊' },
    { key: 'interview', href: 'interview.html', label: '模拟面试', ic: '🎤' },
    { key: 'knowledge', href: 'knowledge.html', label: '知识资料库', ic: '📚' },
    { key: 'admin', href: 'admin.html', label: '智能体配置', ic: '⚙️' },
  ];

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  let toastTimer = null;
  function toast(msg, type) {
    let el = document.getElementById('cmToast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'cmToast';
      document.body.appendChild(el);
    }
    el.className = 'toast ' + (type || '');
    el.textContent = msg;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.classList.remove('show'); }, 2800);
  }

  function requireLogin() {
    if (!CM.getToken()) {
      location.href = 'index.html';
      return false;
    }
    return true;
  }

  function renderShell(active) {
    const user = CM.getUser() || {};
    const side = document.getElementById('sidebar');
    if (side) {
      side.innerHTML =
        '<div class="brand">' +
        '  <div class="brand-logo">C</div>' +
        '  <div><div class="brand-name">CampusMind</div><div class="brand-sub">智学众智 · AI 学习搭子</div></div>' +
        '</div>' +
        NAV.map(function (n) {
          return '<a class="nav-item' + (n.key === active ? ' active' : '') + '" href="' + n.href + '"><span class="ic">' + n.ic + '</span>' + n.label + '</a>';
        }).join('') +
        '<div class="side-foot">5 个智能体 + 1 位调度官<br/>数据沉淀为能力画像<br/>云端大模型 / 离线 mock 双模式</div>';
    }
    const top = document.getElementById('topbar');
    if (top) {
      const scene = SCENES[user.scene] || '课程学习';
      const nick = user.nickname || user.username || '同学';
      top.innerHTML =
        '<div class="row" style="gap:8px"><span class="tag cyan">' + esc(scene) + '</span>' +
        '<span class="tag">' + esc(LEVELS[user.level] || '中级') + '</span></div>' +
        '<div class="grow"></div>' +
        '<div class="avatar">' + esc(String(nick).slice(0, 1)) + '</div>' +
        '<div style="font-size:13px">' + esc(nick) + '</div>' +
        '<button class="btn btn-sm" id="logoutBtn" type="button">退出</button>';
      const btn = document.getElementById('logoutBtn');
      if (btn) btn.onclick = function () { CM.clearAuth(); location.href = 'index.html'; };
    }
  }

  function initPage(active) {
    if (!requireLogin()) return null;
    renderShell(active);
    return CM.getUser();
  }

  function fmtDate(value) {
    if (!value) return '—';
    const s = String(value);
    return s.length >= 10 ? s.slice(0, 10) : s;
  }

  function fmtDateTime(value) {
    if (!value) return '—';
    return String(value).replace('T', ' ').slice(0, 16);
  }

  function roleIcon(role) {
    return (ROLE_META[role] || { icon: '🤖' }).icon;
  }

  function prioRank(p) {
    return p === 'high' ? '高' : p === 'mid' ? '中' : '低';
  }

  function chartFallback(el, text) {
    if (el) el.innerHTML = '<div class="chart-fallback">图表组件未加载，以下为数据文字：<br/>' + text + '</div>';
  }

  CM.ui = {
    SCENES: SCENES,
    LEVELS: LEVELS,
    esc: esc,
    toast: toast,
    renderShell: renderShell,
    initPage: initPage,
    requireLogin: requireLogin,
    fmtDate: fmtDate,
    fmtDateTime: fmtDateTime,
    roleIcon: roleIcon,
    prioRank: prioRank,
    chartFallback: chartFallback,
  };
})();