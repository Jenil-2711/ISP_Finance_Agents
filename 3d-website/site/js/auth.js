/* The login: Supabase Auth with an email and a password, or with a Google account; the name (required at sign-up, or Google's) is kept in the profile.
   While js/config.js still holds the PASTE-HERE placeholders, login is "not set up yet": the login page says so and offers a preview without login,
   remembered for this browser tab only, so the site can be built and tested first. The preview disappears once both Supabase values are filled in.
   This decides who sees the pages; the site's data is synthetic and public. */
(function (root) {
  'use strict';
  const C = root.LP_CONFIG || {};
  const placeholder = (v) => !v || /PASTE-HERE/i.test(String(v));
  const configured = !placeholder(C.SUPABASE_URL) && !placeholder(C.SUPABASE_PUBLISHABLE_KEY);
  const PREVIEW = 'lp.preview';
  const subs = new Set();
  let client = null, user = null, ready = null;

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
        if (root.LP_DEV_USER) { user = { id: root.LP_DEV_USER, email: null, name: root.LP_DEV_USER, preview: false }; return user; }  /* the local test servers only (placeholder keys) */
        user = session.get(PREVIEW) ? { preview: true, email: null, name: 'Preview' } : null;
        return user;
      }
      try {
        client = root.supabase.createClient(C.SUPABASE_URL, C.SUPABASE_PUBLISHABLE_KEY, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } });
        const { data } = await client.auth.getSession();
        user = shape(data && data.session && data.session.user);
        client.auth.onAuthStateChange((_event, s) => { user = shape(s && s.user); emit(); });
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
    return { id: u.id, email: u.email, name: String(meta.name || meta.full_name || '').trim() || null, preview: false };
  }

  async function signIn(email, password) {
    if (!configured) throw new Error('Login is not set up yet.');
    const { data, error } = await client.auth.signInWithPassword({ email: email.trim(), password });
    if (error) throw new Error(words(error));
    user = shape(data.user); emit();
    return user;
  }

  /* Google: Supabase sends the person to Google's page and back to this page; the session is picked up on return (detectSessionInUrl) */
  async function signInWithGoogle() {
    if (!configured) throw new Error('Login is not set up yet.');
    const { error } = await client.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: location.origin + location.pathname } });
    if (error) throw new Error(/provider is not enabled|unsupported provider/i.test(error.message || '') ? 'Google sign-in is not switched on yet for this site. Please use email and password for now.' : words(error));
  }

  async function signUp(name, email, password) {
    if (!configured) throw new Error('Login is not set up yet.');
    if (!String(name || '').trim()) throw new Error('Please enter your name.');
    const { data, error } = await client.auth.signUp({ email: email.trim(), password, options: { data: { name: (name || '').trim() }, emailRedirectTo: location.origin + location.pathname } });
    if (error) throw new Error(words(error));
    if (!data.session) return { needsConfirm: true };  /* the project asks new users to confirm their email first */
    user = shape(data.user); emit();
    return { user };
  }

  async function reset(email) {
    if (!configured) throw new Error('Login is not set up yet.');
    if (!email.trim()) throw new Error('Type your email above first, then press "Forgot password?".');
    const { error } = await client.auth.resetPasswordForEmail(email.trim(), { redirectTo: location.origin + location.pathname });
    if (error) throw new Error(words(error));
  }

  async function signOut() {
    if (configured && client) { try { await client.auth.signOut(); } catch (e) { /* signed out locally anyway */ } }
    session.del(PREVIEW);
    user = null; emit();
  }

  /* the signed-in person's current access token (supabase-js keeps it fresh), sent with every request that changes something: the hosted
     backend checks it with Supabase (3d-website/host_api.py). None without a real login (the preview, a laptop). */
  async function accessToken() {
    if (!configured || !client) return root.LP_DEV_TOKEN || null;  /* the local test servers only; any real backend checks every token with Supabase */
    try { const { data } = await client.auth.getSession(); return (data && data.session && data.session.access_token) || null; } catch (e) { return null; }
  }

  function preview() {
    if (configured) return null;  /* never once real login is set up */
    session.set(PREVIEW, '1');
    user = { preview: true, email: null, name: 'Preview' }; emit();
    return user;
  }

  root.Auth = {
    configured, init, signIn, signInWithGoogle, signUp, reset, signOut, preview, accessToken,
    get user() { return user; },
    get signedIn() { return !!user; },
    label() { return user ? (user.preview ? 'Preview (login not set up)' : (user.name || user.email || '')) : ''; },
    onChange(fn) { subs.add(fn); return () => subs.delete(fn); },
  };
})(window);
