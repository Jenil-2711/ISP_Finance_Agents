/* The only settings of the LoanPilot website. Everything else is decided by the code.

   SERVER                     where the LoanPilot API is. Blank: the same server that sent these pages also answers /api (as the old website did).
                              Otherwise the full address, with no slash at the end. It is chosen below by itself: on this computer (localhost, as
                              serve_site.py and the tests run it) the local backend; anywhere else (Vercel) the always-on backend on Render
                              (render.yaml, host_api.py).
   SUPABASE_URL               your Supabase project's URL, for example "https://abcd1234.supabase.co".
   SUPABASE_PUBLISHABLE_KEY   your project's publishable key ("sb_publishable_…", or the older "anon" key). It is made to be seen in a web page.
                              Never put the secret key ("sb_secret_…" or "service_role") here.

   While the two Supabase values still say PASTE-HERE, the login page says that login is not set up yet and offers a preview without login,
   so the site can be built and tested first. The preview button disappears as soon as both values are filled in. */
const LP_ON_THIS_COMPUTER = ['localhost', '127.0.0.1', '[::1]', '::1'].includes(location.hostname);
window.LP_CONFIG = {
  SERVER: LP_ON_THIS_COMPUTER ? '' : 'https://loanpilot-api-kdad.onrender.com',
  SUPABASE_URL: 'https://yrlmwzrolbepwiqtfldc.supabase.co',
  SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_03VV41a2CUlRk4WVMK71Gg_7FBk5kpQ',
};
