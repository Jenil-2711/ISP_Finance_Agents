/* Charts as plain SVG, no library, nothing from the internet. The engine's series come ready to plot (plan item 1.3).
   Numbers are turned into pixel positions only; every label shown is the engine's own text for that point (never a computed value).
   Call Charts.size(width) with the real width of the box first, so text is drawn at its true size on a laptop and on a phone. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./format.js'));
  else root.Charts = factory(root.Fmt);
})(this, function (Fmt) {
  let W = 560, H = 270, L = 92, R = 14, T = 18, B = 62, PW = 0, PH = 0, uid = 0;

  function size(width) {
    W = Math.max(300, Math.round(width || 560));
    H = Math.max(250, Math.round(W * 0.5));
    L = 104;  /* wide enough for the longest label, such as ₹35,00,000.00 */
    PW = W - L - R; PH = H - T - B;
  }
  size(560);

  const frame = (inner, label) => `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${Fmt.esc(label)}" class="chart">${inner}</svg>`;
  const num = (t) => Number(t);
  const axis = () => `<line x1="${L}" y1="${T}" x2="${L}" y2="${T + PH}" class="ax"/><line x1="${L}" y1="${T + PH}" x2="${L + PW}" y2="${T + PH}" class="ax"/>`;
  const label = (x, y, text, anchor = 'middle', cls = 'tl') => `<text x="${x.toFixed ? x.toFixed(1) : x}" y="${y}" text-anchor="${anchor}" class="${cls}">${Fmt.esc(text)}</text>`;
  const empty = (text) => `<p class="muted">${Fmt.esc(text)}</p>`;

  /* Balance over time: what is already paid is a solid line, what is still to come is dashed. `paid` is the number of EMIs paid. */
  function balance(series, paid, startLabel) {
    if (!series || series.length < 2) return empty('No balance series for this loan.');
    const top = Math.max(...series.map((p) => num(p.balance)));
    const n = series.length - 1;
    const x = (i) => L + (PW * i) / n, y = (v) => T + PH - (PH * v) / (top || 1);
    const pts = (a, b) => series.slice(a, b + 1).map((p, k) => `${x(a + k).toFixed(1)},${y(num(p.balance)).toFixed(1)}`).join(' ');
    const split = Math.min(Math.max(paid, 0), n);
    const topRow = series.find((p) => num(p.balance) === top);
    return frame(
      axis() +
      `<polyline points="${pts(0, split)}" class="ln solid"/>` +
      (split < n ? `<polyline points="${pts(split, n)}" class="ln dashed"/>` : '') +
      `<line x1="${x(split).toFixed(1)}" y1="${T}" x2="${x(split).toFixed(1)}" y2="${T + PH}" class="today"/>` +
      label(x(split) + 5, T + 14, 'today', 'start', 'tl tb') +
      label(L - 8, T + 12, Fmt.inr(topRow.balance), 'end') + label(L - 8, T + PH, '₹0', 'end') +
      label(L, H - 36, startLabel || '', 'start') + label(L + PW, H - 36, Fmt.date(series[n].due_date), 'end') +
      label(L + PW / 2, H - 10, W < 460 ? 'Balance owed (dashed: still to come)' : 'Balance still owed (solid: paid so far, dashed: still to come)', 'middle', 'tl tm'),
      'Balance over time');
  }

  /* Interest against principal, month by month, as two stacked areas. Months already paid are solid, months to come are lighter. */
  function interestPrincipal(rows, paid) {
    if (!rows || rows.length < 2) return empty('No schedule for this loan.');
    const stack = rows.map((r) => num(r.interest) + num(r.principal));
    const top = Math.max(...stack), n = rows.length - 1;
    const x = (i) => L + (PW * i) / n, y = (v) => T + PH - (PH * v) / (top || 1), base = T + PH;
    const interestTop = rows.map((r, i) => `${x(i).toFixed(1)},${y(num(r.interest)).toFixed(1)}`);
    const totalTop = rows.map((r, i) => `${x(i).toFixed(1)},${y(num(r.interest) + num(r.principal)).toFixed(1)}`);
    const interestArea = `${x(0).toFixed(1)},${base} ${interestTop.join(' ')} ${x(n).toFixed(1)},${base}`;
    const principalArea = `${totalTop.join(' ')} ${interestTop.slice().reverse().join(' ')}`;
    const xs = x(Math.min(Math.max(paid, 0), n));
    const id = `c${++uid}`;
    const layer = (cls, clip) => `<g clip-path="url(#${id}-${clip})" class="${cls}"><polygon points="${interestArea}" class="bi"/><polygon points="${principalArea}" class="bp"/></g>`;
    let hover = '';
    rows.forEach((r, i) => {
      const bw = PW / rows.length;
      hover += `<rect x="${(L + bw * i).toFixed(1)}" y="${T}" width="${bw.toFixed(2)}" height="${PH}" fill="transparent"><title>${Fmt.esc(Fmt.date(r.due_date))}: interest ${Fmt.esc(Fmt.inr(r.interest))}, principal ${Fmt.esc(Fmt.inr(r.principal))}</title></rect>`;
    });
    const widest = rows[stack.indexOf(top)];
    return frame(
      `<defs><clipPath id="${id}-past"><rect x="${L}" y="${T}" width="${(xs - L).toFixed(1)}" height="${PH}"/></clipPath><clipPath id="${id}-future"><rect x="${xs.toFixed(1)}" y="${T}" width="${(L + PW - xs).toFixed(1)}" height="${PH}"/></clipPath></defs>` +
      axis() + layer('past', 'past') + layer('future', 'future') +
      `<line x1="${xs.toFixed(1)}" y1="${T}" x2="${xs.toFixed(1)}" y2="${T + PH}" class="today"/>` + hover +
      label(L - 8, T + 12, Fmt.inr(widest.paid), 'end') + label(L - 8, T + PH, '₹0', 'end') +
      label(L, H - 36, Fmt.date(rows[0].due_date), 'start') + label(L + PW, H - 36, Fmt.date(rows[n].due_date), 'end') +
      `<rect x="${L}" y="${H - 22}" width="13" height="13" class="bi lg"/>` + label(L + 19, H - 11, 'interest', 'start') +
      `<rect x="${L + 100}" y="${H - 22}" width="13" height="13" class="bp lg"/>` + label(L + 119, H - 11, 'principal', 'start') +
      (W >= 460 ? label(L + PW, H - 11, 'lighter: still to come', 'end') : ''),
      'Interest against principal each month');
  }

  /* The EMI you would pay for each tenure: one bar per tenure, with the engine's own EMI written up the bar (so labels never crowd) and the months beneath. */
  function emiTenure(rows) {
    if (!rows || rows.length < 1) return empty('No tenure options for this loan.');
    const top = Math.max(...rows.map((r) => num(r.emi)));
    const pad = 12, slot = (PW - 2 * pad) / rows.length, bw = Math.min(slot * 0.62, 60);
    const y = (v) => T + PH - (PH * v) / (top || 1);
    let out = axis();
    rows.forEach((r, i) => {
      const cx = L + pad + slot * i + slot / 2, yy = y(num(r.emi));
      out += `<rect x="${(cx - bw / 2).toFixed(1)}" y="${yy.toFixed(1)}" width="${bw.toFixed(1)}" height="${(T + PH - yy).toFixed(1)}" class="bar"><title>${Fmt.esc(Fmt.months(r.months))}: EMI ${Fmt.esc(Fmt.inr(r.emi))}, interest ${Fmt.esc(Fmt.inr(r.total_interest))}</title></rect>`;
      out += `<text transform="translate(${(cx + 5).toFixed(1)} ${T + PH - 8}) rotate(-90)" text-anchor="start" class="tl tw${W < 460 ? " ts" : ""}">${Fmt.esc(Fmt.inr(r.emi))}</text>`;
      out += label(cx, T + PH + 17, W < 460 ? `${r.months}` : `${r.months} mo`, 'middle');
    });
    return frame(out + label(L - 8, T + PH, '₹0', 'end') + label(L + PW / 2, H - 10, W < 460 ? 'EMI for each tenure in months' : 'Monthly EMI for each possible tenure (months left)', 'middle', 'tl tm'), 'EMI against tenure');
  }

  /* Horizontal bars, one per row: the label on the left (wrapped if long), the bar sized by the value, the engine's own text at the end of the bar.
     items: [{ label, value (text, used only for the bar's length), text (what is written), mark (a row to colour differently) }] */
  function hbars(items, title) {
    if (!items || !items.length) return empty('Nothing to compare.');
    const top = Math.max(...items.map((i) => num(i.value)), 0);
    const lab = Math.min(Math.round(W * 0.44), 230), right = 118, rowH = 40, padT = 10, hh = padT * 2 + rowH * items.length + 22;
    const bw = Math.max(W - lab - right, 40);
    const wrap = (text) => {  /* two lines at most, split at a space: layout only */
      const max = Math.max(Math.floor((lab - 12) / 7), 10);
      if (text.length <= max) return [text];
      const cut = text.lastIndexOf(' ', max); const at = cut > 4 ? cut : max;
      const rest = text.slice(at).trim();
      return [text.slice(0, at), rest.length > max ? rest.slice(0, max - 1) + '…' : rest];
    };
    let out = `<line x1="${lab}" y1="${padT}" x2="${lab}" y2="${hh - 22}" class="ax"/>`;
    items.forEach((it, i) => {
      const y = padT + rowH * i, v = top > 0 ? Math.max(num(it.value), 0) / top : 0;
      const lines = wrap(String(it.label));
      lines.forEach((ln, k) => { out += `<text x="${lab - 8}" y="${y + (lines.length === 1 ? 24 : 17 + k * 14)}" text-anchor="end" class="tl">${Fmt.esc(ln)}</text>`; });
      out += `<rect x="${lab}" y="${y + 8}" width="${Math.max(bw * v, 2).toFixed(1)}" height="22" rx="3" class="bar${it.mark ? ' mark' : ''}"><title>${Fmt.esc(it.label)}: ${Fmt.esc(it.text)}</title></rect>`;
      out += `<text x="${(lab + Math.max(bw * v, 2) + 6).toFixed(1)}" y="${y + 24}" class="tl">${Fmt.esc(it.text)}</text>`;
    });
    return `<svg viewBox="0 0 ${W} ${hh}" width="${W}" height="${hh}" role="img" aria-label="${Fmt.esc(title)}" class="chart">${out}</svg>`;
  }

  /* How the saving from switching builds up: the saving so far against what switching costs. Every label is the engine's own text; the numbers only place the lines. */
  function breakeven(series, info) {
    if (!series || series.length < 2) return empty('No break-even curve for this offer.');
    const cost = num(info.switchingCost), n = series.length;
    const top = Math.max(...series.map((p) => num(p.cumulative_saving)), cost, 1);
    /* the two labels sit in a key above the plot (its own band), so they never collide with the curve, the cost line or the axis labels */
    const key = 40, pt = T + key, ph = PH - key, kx = W < 460 ? 6 : L;  /* on a phone the key starts at the left edge, where there is room */
    const x = (i) => L + (PW * i) / (n - 1), y = (v) => pt + ph - (ph * v) / top;
    const line = series.map((p, i) => `${x(i).toFixed(1)},${y(Math.max(num(p.cumulative_saving), 0)).toFixed(1)}`).join(' ');
    const be = info.breakEvenMonth ? series.findIndex((p) => p.month === info.breakEvenMonth) : -1;
    const last = series[n - 1];
    const bestRow = series.reduce((a, p) => (num(p.cumulative_saving) > num(a.cumulative_saving) ? p : a), series[0]);
    const topLabel = cost > num(bestRow.cumulative_saving) ? Fmt.inr(info.switchingCost) : Fmt.inr(bestRow.cumulative_saving);  /* the engine's text for whichever sets the top of the axis */
    return frame(
      `<line x1="${L}" y1="${pt}" x2="${L}" y2="${pt + ph}" class="ax"/><line x1="${L}" y1="${pt + ph}" x2="${L + PW}" y2="${pt + ph}" class="ax"/>` +
      `<line x1="${L}" y1="${y(cost).toFixed(1)}" x2="${L + PW}" y2="${y(cost).toFixed(1)}" class="today"/>` +
      `<polyline points="${line}" class="ln solid"/>` +
      (be >= 0 ? `<circle cx="${x(be).toFixed(1)}" cy="${y(cost).toFixed(1)}" r="5" fill="#15803d"/>` : '') +
      `<line x1="${kx}" y1="${T + 6}" x2="${kx + 18}" y2="${T + 6}" class="today"/>` + label(kx + 24, T + 10, `cost of switching ${Fmt.inr(info.switchingCost)}`, 'start', 'tl tb') +
      (be >= 0 ? `<circle cx="${kx + 9}" cy="${T + 25}" r="5" fill="#15803d"/>` + label(kx + 24, T + 29, `break-even: month ${info.breakEvenMonth}`, 'start', 'tl tb') : '') +
      label(L - 8, pt + 12, topLabel, 'end') + label(L - 8, pt + ph, '₹0', 'end') +
      label(L, H - 36, 'month 1', 'start') + label(L + PW, H - 36, `month ${last.month}`, 'end') +
      label(L + PW / 2, H - 10, W < 460 ? 'Saving so far against the cost' : 'What switching saves so far, against what it costs', 'middle', 'tl tm'),
      'Break-even curve');
  }

  return { size, balance, interestPrincipal, emiTenure, hbars, breakeven };
});
