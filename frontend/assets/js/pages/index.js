/* 首页：登录 / 注册 + 场景四选一 */
(function () {
  const tabLogin = document.getElementById('tabLogin');
  const tabRegister = document.getElementById('tabRegister');
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');
  const loginError = document.getElementById('loginError');
  const regError = document.getElementById('regError');
  const loggedHint = document.getElementById('loggedHint');

  let scene = 'course';

  function switchTab(which) {
    const isLogin = which === 'login';
    tabLogin.classList.toggle('on', isLogin);
    tabRegister.classList.toggle('on', !isLogin);
    loginForm.classList.toggle('hidden', !isLogin);
    registerForm.classList.toggle('hidden', isLogin);
  }
  tabLogin.onclick = function () { switchTab('login'); };
  tabRegister.onclick = function () { switchTab('register'); };

  document.getElementById('scenePicker').addEventListener('click', function (e) {
    const item = e.target.closest('.scene-opt');
    if (!item) return;
    scene = item.dataset.scene;
    document.querySelectorAll('.scene-opt').forEach(function (el) { el.classList.toggle('on', el === item); });
  });

  document.getElementById('fillDemo').onclick = function () {
    document.getElementById('loginUsername').value = 'demo';
    document.getElementById('loginPassword').value = '123456';
  };

  function showErr(el, msg) {
    el.textContent = msg;
    el.classList.remove('hidden');
  }

  // 已登录提示
  const existing = window.CM.getUser();
  if (window.CM.getToken() && existing) {
    loggedHint.classList.remove('hidden');
    loggedHint.innerHTML = '当前已登录：' + window.CM.ui.esc(existing.nickname || existing.username) +
      ' <a href="plaza.html" style="margin-left:8px">进入智能体广场 →</a>';
  }

  loginForm.addEventListener('submit', async function (e) {
    e.preventDefault();
    loginError.classList.add('hidden');
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;
    if (!username || !password) { showErr(loginError, '请输入用户名和密码'); return; }
    const btn = document.getElementById('loginBtn');
    btn.disabled = true;
    try {
      const data = await window.CM.request('POST', '/api/auth/login', { username: username, password: password });
      window.CM.setAuth(data.token, data.user);
      location.href = 'plaza.html';
    } catch (err) {
      showErr(loginError, err.message);
    } finally {
      btn.disabled = false;
    }
  });

  registerForm.addEventListener('submit', async function (e) {
    e.preventDefault();
    regError.classList.add('hidden');
    const payload = {
      username: document.getElementById('regUsername').value.trim(),
      password: document.getElementById('regPassword').value,
      nickname: document.getElementById('regNickname').value.trim(),
      scene: scene,
      goal: document.getElementById('regGoal').value.trim(),
      level: document.getElementById('regLevel').value,
    };
    if (payload.username.length < 2) { showErr(regError, '用户名至少 2 个字符'); return; }
    if (payload.password.length < 6) { showErr(regError, '密码至少 6 位'); return; }
    if (!payload.goal) { showErr(regError, '请填写学习目标，方便规划官与画像为你服务'); return; }
    const btn = document.getElementById('regBtn');
    btn.disabled = true;
    try {
      const data = await window.CM.request('POST', '/api/auth/register', payload);
      window.CM.setAuth(data.token, data.user);
      location.href = 'plaza.html';
    } catch (err) {
      showErr(regError, err.message);
    } finally {
      btn.disabled = false;
    }
  });
})();