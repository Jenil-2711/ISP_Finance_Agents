/* The login: Supabase Auth with an email and a password (the simplest form), and an optional name kept in the user's profile.
   While js/config.js still holds the PASTE-HERE placeholders, login is "not set up yet": the login page says so and offers a preview without login,
   remembered for this browser tab only, so the site can be built and tested first. The preview disappears once both Supabase values are filled in.
   This decides who sees the pages, and its access token is sent with every API call (js/api.js), so a server with the login check on
   (src/loanpilot/backend/login_guard.py) answers only signed-in people. */
(function (root) {
  'use strict';
  const C = root.LP_CONFIG || {};
  const placeholder = (v) => !v || /PASTE-HERE/i.test(String(v));
  const configured = !placeholder(C.SUPABASE_URL) && !placeholder(C.SUPABASE_PUBLISHABLE_KEY);
  const PREVIEW = 'lp.preview';
  const subs = new Set();
  let client = null, user = null, ready = null, token = null;  /* token: the current Supabase access token, kept fresh by the library */

  const session = {
    get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, v); } catch (e) { /* ignore */ } },
    del(k) { try { sessionStorage.removeItem(k); } catch (e) { /* ignore */ } },
  };

  function emit() { subs.forEach((fn) => { try { fn(user); } catch (e) { /* ignore */ } }); }

  /* plain words for Supabase's errors */
  function words(err) {
    const m = String((err && (err.message || err.error_description)) || err || '');
    if (/invalid login credentials/i.test(m)) return 'That email and password do not match an account. Check them, or create an account.';
    if (/email not confirmed/i.test(m)) return 'Please confirm your email first: open the link in the message Supabase sent you.';
    if (/already registered|already been registered|user already exists/i.test(m)) return 'An account with this email already exists. Sign in instead.';
    if (/password should be at least|weak password/i.test(m)) return 'Please choose a longer password (at least 6 characters).';
    if (/rate limit|too many/i.test(m)) return 'Too many tries in a short time. Please wait a minute and try again.';
    if (/failed to fetch|network/i.test(m)) return "Can't reach the login service. Check the internet connection and try again.";
    if (/valid email|invalid email|unable to validate email/i.test(m)) return 'Please enter a valid email address.';
    return m || 'Something went wrong. Please try again.';
  }

  function init() {
    if (ready) return ready;
    ready = (async () => {
      if (!configured) {
        user = session.get(PREVIEW) ? { preview: true, email: null, name: 'Preview' } : null;
        return user;
      }
      try {
        client = root.supabase.createClient(C.SUPABASE_URL, C.SUPABASE_PUBLISHABLE_KEY, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } });
        const { data } = await client.auth.getSession();
        user = shape(data && data.session && data.session.user);
        token = (data && data.session && data.session.access_token) || null;
        client.auth.onAuthStateChange((_event, s) => { user = shape(s && s.user); token = (s && s.access_token) || null; emit(); });
      } catch (e) {
        user = null;
      }
      return user;
    })();
    return ready;
  }

  function shape(u) {
    if (!u) return null;
    const meta = u.user_metadata || {};
    return { id: u.id, email: u.email, name: (meta.name || '').trim() || null, preview: false };
  }

  async function signIn(email, password) {
    if (!configured) throw new Error('Login is not set up yet.');
    const { data, error } = await client.auth.signInWithPassword({ email: email.trim(), password });
    if (error) throw new Error(words(error));
    token = (data.session && data.session.access_token) || token;
    user = shape(data.user); emit();
    return user;
  }

  async function signUp(name, email, password) {
    if (!configured) throw new Error('Login is not set up yet.');
    const { data, error } = await client.auth.signUp({ email: email.trim(), password, options: { data: { name: (name || '').trim() }, emailRedirectTo: location.origin + location.pathname } });
    if (error) throw new Error(words(error));
    if (!data.session) return { needsConfirm: true };  /* the project asks new users to confirm their email first */
    token = data.session.access_token || token;
    user = shape(data.user); emit();
    return { user };
  }

  async function reset(email) {
    if (!configured) throw new Error('Login is not set up yet.');
    if (!email.trim()) throw new Error('Type your email above first, then press "Forgot password?".');
    const { error } = await client.auth.resetPasswordForEmail(email.trim(), { redirectTo: location.origin + location.pathname });
    if (error) throw new Error(words(error));
  }

  /* for the API: the access token, refreshed by Supabase when it is close to expiring (null in preview or when signed out) */
  async function accessToken() {
    if (!configured) return null;
    await init();
    if (!client) return null;
    try {
      const { data } = await client.auth.getSession();
      token = (data && data.session && data.session.access_token) || null;
    } catch (e) { /* keep the last one; the server says if it is no longer good */ }
    return token;
  }

  async function signOut() {
    if (configured && client) { try { await client.auth.signOut(); } catch (e) { /* signed out locally anyway */ } }
    session.del(PREVIEW);
    user = null; token = null; emit();
  }

  function preview() {
    if (configured) return null;  /* never once real login is set up */
    session.set(PREVIEW, '1');
    user = { preview: true, email: null, name: 'Preview' }; emit();
    return user;
  }

  root.Auth = {
    configured, init, signIn, signUp, reset, signOut, preview, accessToken,
    currentToken() { return token; },
    get user() { return user; },
    get signedIn() { return !!user; },
    label() { return user ? (user.preview ? 'Preview (login not set up)' : (user.name || user.email || '')) : ''; },
    onChange(fn) { subs.add(fn); return () => subs.delete(fn); },
  };
})(window);
