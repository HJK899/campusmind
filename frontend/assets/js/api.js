/* 统一 fetch 封装：token 存取、401 跳登录、JSON 解析与错误提示 */
(function () {
  const TOKEN_KEY = 'cm_token';
  const USER_KEY = 'cm_user';
  const AGENT_KEY = 'cm_agent';

  function getToken() { return localStorage.getItem(TOKEN_KEY) || ''; }
  function getUser() {
    try { return JSON.parse(localStorage.getItem(USER_KEY) || 'null'); } catch (e) { return null; }
  }
  function setAuth(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
  function clearAuth() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(AGENT_KEY);
  }
  function getCurrentAgent() {
    try { return JSON.parse(localStorage.getItem(AGENT_KEY) || 'null'); } catch (e) { return null; }
  }
  function setCurrentAgent(agent) {
    if (agent) localStorage.setItem(AGENT_KEY, JSON.stringify(agent));
  }

  async function request(method, url, body) {
    const headers = { 'Content-Type': 'application/json' };
    const token = getToken();
    if (token) headers['Authorization'] = 'Bearer ' + token;
    let resp;
    try {
      resp = await fetch(url, {
        method: method,
        headers: headers,
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (e) {
      throw new Error('网络异常：请确认后端已启动（http://localhost:8000）');
    }
    let data = null;
    try { data = await resp.json(); } catch (e) { data = null; }
    if (resp.status === 401) {
      clearAuth();
      const file = location.pathname.split('/').pop() || 'index.html';
      if (file !== 'index.html' && file !== '') location.href = 'index.html';
      throw new Error((data && data.detail) || '登录已过期，请重新登录');
    }
    if (!resp.ok) {
      let msg = '请求失败（' + resp.status + '）';
      if (data && data.detail) msg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
      throw new Error(msg);
    }
    return data;
  }

  window.CM = {
    request,
    getToken,
    getUser,
    setAuth,
    clearAuth,
    getCurrentAgent,
    setCurrentAgent,
  };
})();