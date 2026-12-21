/* The only settings of the LoanPilot website. Everything else is decided by the code.

   SERVER                     where the LoanPilot API is. Leave it blank when the same server that sends these pages also answers /api
                              (as the old website did). Otherwise the full address, for example "https://example.trycloudflare.com" (no slash at the end).
   SUPABASE_URL               your Supabase project's URL, for example "https://abcd1234.supabase.co".
   SUPABASE_PUBLISHABLE_KEY   your project's publishable key ("sb_publishable_…", or the older "anon" key). It is made to be seen in a web page.
                              Never put the secret key ("sb_secret_…" or "service_role") here.

   While the two Supabase values still say PASTE-HERE, the login page says that login is not set up yet and offers a preview without login,
   so the site can be built and tested first. The preview button disappears as soon as both values are filled in. */
window.LP_CONFIG = {
  SERVER: '',
  SUPABASE_URL: 'PASTE-HERE',
  SUPABASE_PUBLISHABLE_KEY: 'PASTE-HERE',
};
