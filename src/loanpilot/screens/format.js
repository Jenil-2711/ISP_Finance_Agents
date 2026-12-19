/* Display formatting only. Every figure the person sees comes from the engine as text; these helpers change how it is written
   (₹ and Indian digit grouping, dates like "18 Feb 2027") and never change its value. They work on the text itself, not on floating-point numbers,
   so no digit can be lost. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Fmt = factory();
})(this, function () {
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const NUMBER = /^-?\d+(\.\d+)?$/;

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  /* 5500000 -> 55,00,000 : the last three digits, then groups of two */
  function group(digits) {
    if (digits.length <= 3) return digits;
    return digits.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + digits.slice(-3);
  }

  /* "3023269.56" -> "₹30,23,269.56" ; the engine's own decimals are kept exactly */
  function inr(text) {
    if (text == null || text === '') return '—';
    const s = String(text).trim();
    if (!NUMBER.test(s)) return esc(s);
    const negative = s.startsWith('-');
    const [whole, fraction] = (negative ? s.slice(1) : s).split('.');
    return (negative ? '-' : '') + '₹' + group(whole) + (fraction !== undefined ? '.' + fraction : '');
  }

  function plain(text) { /* a number with Indian grouping and no ₹ (for counts such as loans affected) */
    if (text == null || text === '') return '—';
    const s = String(text).trim();
    if (!NUMBER.test(s)) return esc(s);
    const [whole, fraction] = s.split('.');
    return group(whole.replace('-', '')).replace(/^/, s.startsWith('-') ? '-' : '') + (fraction !== undefined ? '.' + fraction : '');
  }

  function pct(text) {
    if (text == null || text === '') return '—';
    const s = String(text).trim();
    return NUMBER.test(s) ? s + '%' : esc(s);
  }

  /* "2027-02-18" -> "18 Feb 2027" */
  function date(text) {
    if (text == null || text === '') return '—';
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(text));
    if (!m) return esc(text);
    const month = MONTHS[Number(m[2]) - 1];
    return month ? `${Number(m[3])} ${month} ${m[1]}` : esc(text);
  }

  function months(n) {
    if (n == null || n === '') return '—';
    return `${n} ${Number(n) === 1 ? 'month' : 'months'}`;
  }

  /* "rate_change" -> "Rate change" */
  function words(text) {
    const s = String(text == null ? '' : text).replace(/_/g, ' ');
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  return { esc, group, inr, plain, pct, date, months, words, NUMBER };
});
