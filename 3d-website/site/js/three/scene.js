/* The three.js layer (three.js r171, MIT, shipped with the site in vendor/).
   1. The background: 1,000 points of light, one per synthetic borrower, drifting slowly behind the login page (bright) and the content screens (dim).
   2. The intro after sign-in: the points gather into a ring, the ring tilts, a black veil falls, and the sphere is revealed (like the reference's film).
   3. The Trust page's field: 1,483 points, one per loan, coloured by the Refinance Monitor batch run's verdicts.
   Under reduced motion nothing moves (one still frame) and the intro is skipped. Without WebGL the canvas is hidden and the intro shows a gradient. */
import * as THREE from '../../vendor/three.module.min.js';

const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const canvas = document.getElementById('bg');
let renderer = null;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
} catch (e) {
  renderer = null;
}

/* a soft round sprite, drawn once */
function dotTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)');
  r.addColorStop(0.35, 'rgba(255,255,255,.55)');
  r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/* a fixed pseudo-random sequence, so the field looks the same on every visit */
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

const COUNT = 1000;
let scene, camera, points, geo, home, ring, mode = 'off', raf = 0, t0 = performance.now(), intro = null;

if (renderer) {
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);
  camera.position.set(0, 0, 7);
  const rand = rng(1000);
  home = new Float32Array(COUNT * 3);
  ring = new Float32Array(COUNT * 3);
  const colors = new Float32Array(COUNT * 3);
  const warm = new THREE.Color('#f4f2ef'), green = new THREE.Color('#7fd4a8'), amber = new THREE.Color('#e7b765');
  for (let i = 0; i < COUNT; i++) {
    /* the drifting cloud: a wide, flattened volume */
    const u = rand() * Math.PI * 2, v = Math.acos(2 * rand() - 1), r = 2.2 + Math.pow(rand(), 0.7) * 5.2;
    home[i * 3] = Math.sin(v) * Math.cos(u) * r * 1.35;
    home[i * 3 + 1] = Math.cos(v) * r * 0.62;
    home[i * 3 + 2] = Math.sin(v) * Math.sin(u) * r - 1.5;
    /* the ring the intro gathers them into (a thin torus) */
    const a = (i / COUNT) * Math.PI * 2 + rand() * 0.004, tube = (rand() - 0.5) * 0.16, R = 2.35;
    ring[i * 3] = Math.cos(a) * (R + tube);
    ring[i * 3 + 1] = (rand() - 0.5) * 0.12;
    ring[i * 3 + 2] = Math.sin(a) * (R + tube);
    const c = rand() < 0.04 ? green : rand() < 0.03 ? amber : warm;
    colors.set([c.r, c.g, c.b], i * 3);
  }
  geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(home.slice(), 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const mat = new THREE.PointsMaterial({ size: 0.075, map: dotTexture(), vertexColors: true, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending });
  points = new THREE.Points(geo, mat);
  scene.add(points);
  const fit = () => {
    const w = innerWidth, h = innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w < 700 ? 68 : 55;
    camera.updateProjectionMatrix();
    renderOnce();
  };
  addEventListener('resize', fit);
  fit();
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); else if (mode !== 'off') start(); });
}

function renderOnce() { if (renderer && scene) renderer.render(scene, camera); }

function tick() {
  raf = 0;
  const t = (performance.now() - t0) / 1000;
  if (intro) introStep(t); else {
    points.rotation.y = t * 0.018;
    points.rotation.x = Math.sin(t * 0.07) * 0.06;
  }
  renderer.render(scene, camera);
  if (mode !== 'off' && !reduce.matches) raf = requestAnimationFrame(tick);
}
function start() { if (!renderer || raf || reduce.matches) { renderOnce(); return; } raf = requestAnimationFrame(tick); }
function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; }

/* the background mode: 'login' (bright), 'content' (dim), 'off' (the sphere's page) */
function setMode(m) {
  if (!renderer) return;
  mode = m;
  document.body.classList.remove('scene-login', 'scene-content', 'scene-intro');
  if (m === 'login' || m === 'content') document.body.classList.add('scene-' + m);
  points.material.opacity = m === 'login' ? 0.9 : 0.6;
  if (m === 'off') stop(); else start();
}

// ---------------------------------------------------------------- the intro
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
function introStep(t) {
  const k = t - intro.start;
  const pos = geo.attributes.position.array;
  const g = ease(Math.min(1, Math.max(0, (k - 0.5) / 2.6)));  /* 0.5 s of drift, then 2.6 s to gather */
  for (let i = 0; i < COUNT * 3; i++) pos[i] = intro.from[i] + (ring[i] - intro.from[i]) * g;
  geo.attributes.position.needsUpdate = true;
  points.rotation.y = intro.ry + k * 0.22;
  points.rotation.x = intro.rx + (0.42 - intro.rx) * ease(Math.min(1, Math.max(0, (k - 2.2) / 1.6)));  /* the ring tilts towards the sphere's angle */
  camera.position.z = 7 - 1.3 * ease(Math.min(1, k / 4.4));
  if (k > 2.7 && !intro.titled) { intro.titled = true; intro.onTitle(); }
  if (k > 4.4 && !intro.done) { intro.done = true; intro.onEnd(); }
}

/* play the intro; resolves when it is over (or skipped). onTitle shows the wordmark, onEnd starts the veil. */
function playIntro(hooks) {
  return new Promise((resolve) => {
    if (!renderer || reduce.matches) { resolve(false); return; }
    document.body.classList.remove('scene-login', 'scene-content');
    document.body.classList.add('scene-intro');
    mode = 'intro';
    intro = { start: (performance.now() - t0) / 1000, from: geo.attributes.position.array.slice(), rx: points.rotation.x, ry: points.rotation.y,
      onTitle: hooks.onTitle || (() => {}), onEnd: () => { (hooks.onEnd || (() => {}))(); }, titled: false, done: false };
    stop(); start();
    hooks.registerSkip && hooks.registerSkip(() => { if (intro && !intro.done) { intro.done = true; intro.onEnd(); } });
    hooks.whenFinished && hooks.whenFinished(() => {
      intro = null;
      geo.attributes.position.array.set(home);
      geo.attributes.position.needsUpdate = true;
      camera.position.z = 7;
      document.body.classList.remove('scene-intro');
      resolve(true);
    });
  });
}

// ---------------------------------------------------------------- the Trust page's verdict field
function verdictField(container, groups) {
  let r;
  try { r = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' }); } catch (e) { return null; }
  r.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  container.prepend(r.domElement);
  const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(45, 1, 0.1, 50);
  cam.position.set(0, 0, 6.2);
  const total = groups.reduce((s, g) => s + g.count, 0);
  const pos = new Float32Array(total * 3), col = new Float32Array(total * 3);
  const GA = Math.PI * (3 - Math.sqrt(5));
  /* each verdict keeps its own band of the sphere, so the share of each colour reads at a glance */
  let i = 0;
  for (const g of groups) {
    const c = new THREE.Color(g.color);
    for (let k = 0; k < g.count; k++, i++) {
      const y = 1 - (i / (total - 1)) * 2, rad = Math.sqrt(1 - y * y), th = i * GA, R = 2.1;
      pos.set([Math.cos(th) * rad * R, y * R, Math.sin(th) * rad * R], i * 3);
      col.set([c.r, c.g, c.b], i * 3);
    }
  }
  const g2 = new THREE.BufferGeometry();
  g2.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g2.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const pts = new THREE.Points(g2, new THREE.PointsMaterial({ size: 0.095, map: dotTexture(), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  pts.rotation.x = 0.35;
  sc.add(pts);
  let visible = false, id = 0;
  const fit = () => { const w = container.clientWidth, h = container.clientHeight; r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); r.render(sc, cam); };
  const loop = () => { id = 0; pts.rotation.y += 0.0025; r.render(sc, cam); if (visible && !reduce.matches) id = requestAnimationFrame(loop); };
  const io = new IntersectionObserver((e) => { visible = e[0].isIntersecting; if (visible && !id) loop(); });
  io.observe(container);
  const ro = new ResizeObserver(fit);
  ro.observe(container);
  fit();
  return { dispose() { io.disconnect(); ro.disconnect(); if (id) cancelAnimationFrame(id); r.dispose(); r.domElement.remove(); } };
}

window.Scene = { ok: !!renderer, setMode, playIntro, verdictField, renderOnce };
window.dispatchEvent(new Event('scene-ready'));
