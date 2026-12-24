/* Every call the website makes to the LoanPilot API, in one place. The paths, the request bodies and the way errors are read are the old website's,
   unchanged (src/loanpilot/screens/app.js `api()`, cases.js, confirm.html): JSON in and out, the error message taken from the server's `detail`
   (a sentence, or a list of problems), and the HTTP status kept on the error. Only the server's address is added (LP_CONFIG.SERVER; blank = this page's own). */
(function (root) {
  'use strict';
  const base = () => String((root.LP_CONFIG && root.LP_CONFIG.SERVER) || '').replace(/\/+$/, '');
  const url = (path) => base() + path;
  const listeners = new Set();  /* told when the server becomes reachable or unreachable (the shell shows a quiet bar) */
  let reachable = true;

  function setReachable(ok) {
    if (ok === reachable) return;
    reachable = ok;
    listeners.forEach((fn) => { try { fn(ok); } catch (e) { /* a listener's problem is not the call's */ } });
  }

  async function read(res) {
    let data = null;
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    if (!res.ok) {
      const d = data && data.detail;
      const err = new Error(typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x.msg).join('; ') : `The request failed (${res.status}).`);
      err.status = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  async function send(path, init) {
    /* a request that changes something carries the person's login, which the hosted backend checks (reading needs none, so no extra round trip) */
    /* outside the demo every page is the person's own, which the backend shows to nobody else, so reading carries the login too */
    const post = !!(init && init.method === 'POST'), own = !post && root.Shell && root.Auth && root.Auth.user && !root.Shell.inDemo();
    if ((post || own) && root.Auth && root.Auth.accessToken) {
      const token = await root.Auth.accessToken();
      if (token) init = Object.assign({}, init, { headers: Object.assign({}, (init || {}).headers, { Authorization: `Bearer ${token}` }) });
    }
    let res;
    try { res = await fetch(url(path), init); } catch (e) {
      setReachable(false);
      const err = new Error("Can't reach the LoanPilot server. Nothing was changed.");
      err.status = 0;
      err.offline = true;
      throw err;
    }
    setReachable(true);
    return read(res);
  }

  /* GET when there is no body; POST with a JSON body otherwise (exactly the old api(path, body)) */
  function api(path, body) {
    return send(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined);
  }

  /* POST with no body at all (the old confirm.html sent the Document Reader's actions this way, and the news dismiss) */
  function post(path) { return send(path, { method: 'POST' }); }

  /* the Document Reader's one-file upload: the file's own bytes as the body (as the old screen did) */
  async function postBytes(path, buffer) { return send(path, { method: 'POST', body: buffer }); }

  const API = {
    url, api, post, postBytes,
    get reachable() { return reachable; },
    onReachable(fn) { listeners.add(fn); return () => listeners.delete(fn); },

    // ---------------------------------------------------------------- the app
    health: () => api('/api/health'),
    /* LoanPilot Help (D-073): the signed-in person's own chat; every call carries the login */
    helpHistory: async () => {
      const token = root.Auth && root.Auth.accessToken ? await root.Auth.accessToken() : null;
      return send('/api/help', token ? { headers: { Authorization: `Bearer ${token}` } } : undefined);
    },
    helpAsk: (message) => api('/api/help', { message }),
    helpClear: () => post('/api/help/clear'),
    /* the signed-in person's own cases and letters (their sphere); the login is sent so the backend knows whose (D-070) */
    me: async () => {
      const token = root.Auth && root.Auth.accessToken ? await root.Auth.accessToken() : null;
      return send('/api/me', token ? { headers: { Authorization: `Bearer ${token}` } } : undefined);
    },
    demoBorrowers: () => api('/api/borrowers?demo_only=true'),
    borrower: (id) => api(`/api/borrowers/${encodeURIComponent(id)}`),
    loan: (id) => api(`/api/loans/${encodeURIComponent(id)}`),
    loanCharts: (id) => api(`/api/loans/${encodeURIComponent(id)}/charts`),
    refinanceChart: (loan, offer) => api(`/api/loans/${encodeURIComponent(loan)}/charts/refinance/${encodeURIComponent(offer)}`),
    benchmarkChanges: () => api('/api/benchmark-changes?limit=20'),
    rules: (id) => api(`/api/rules/${encodeURIComponent(id)}`),
    startCase: (body) => api('/api/events', body),
    /* one case, read with the login: the answer says whether this person may decide it */
    caseAsMe: async (id) => {
      const token = root.Auth && root.Auth.accessToken ? await root.Auth.accessToken() : null;
      return send(`/api/cases/${encodeURIComponent(id)}`, token ? { headers: { Authorization: `Bearer ${token}` } } : undefined);
    },
    getCase: (id) => api(`/api/cases/${encodeURIComponent(id)}`),
    decide: (id, body) => api(`/api/cases/${encodeURIComponent(id)}/decision`, body),
    resume: (id) => api(`/api/cases/${encodeURIComponent(id)}/resume`, {}),
    giveFee: (body) => api('/api/facts/conversion-fee', body),
    giveReturn: (body) => api('/api/facts/investment-return', body),
    /* the live trace (server-sent events); the browser reconnects by itself and sends Last-Event-ID */
    stream: (id, after, key) => new EventSource(url(`/api/cases/${encodeURIComponent(id)}/stream?after=${after}`) + (key ? '&key=' + encodeURIComponent(key) : '')),

    // ---------------------------------------------------------------- the news search engine
    newsStatus: () => api('/api/news/status'),
    notices: (query) => api(`/api/news/notices?${query}`),
    dismiss: (id) => post(`/api/news/notices/${encodeURIComponent(id)}/dismiss`),

    // ---------------------------------------------------------------- the Document Reader
    samples: () => api('/api/samples'),
    demos: () => api('/api/demos'),
    readSample: (name) => post(`/api/read-sample/${encodeURIComponent(name)}`),
    readDemo: (kind) => post(`/api/demo/${encodeURIComponent(kind)}`),
    readFile: (buffer) => postBytes('/api/read', buffer),
    readPages: (pages) => api('/api/read-pages', { pages }),
    edit: (session, key, value, reason) => api(`/api/${encodeURIComponent(session)}/edit`, { key, value, reason: reason || '' }),
    check: (session, key) => api(`/api/${encodeURIComponent(session)}/check`, { key }),
    carryOn: (session) => post(`/api/${encodeURIComponent(session)}/carry-on`),
    confirm: (session) => post(`/api/${encodeURIComponent(session)}/confirm?demo=${root.Shell.inDemo()}`),  /* a letter read in the demo is nobody's */
    /* every agent, one after another, on one of the person's own loans (D-087): the rate-check route, looking from the latest rate change on record */
    fullCheck: async (borrower, loan) => {
      const moves = await api('/api/benchmark-changes?limit=20');
      return api('/api/events', { event_type: 'rate_change', borrower_id: borrower, loan_id: loan, detail: { effective_date: moves.changes[0].effective_date, full_check: true } });
    },
    addLoan: (body) => api('/api/me/loans', body),
    cancel: (session) => post(`/api/${encodeURIComponent(session)}/cancel`),
  };

  root.API = API;
})(window);
