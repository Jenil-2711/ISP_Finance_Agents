"""Original score, sound effects and voice mix for the LoanPilot film. Everything is synthesised here; no samples are used."""
import json, os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly

R = 48000; D = 120; N = R * D
rng = np.random.default_rng(4)
mus = np.zeros((N, 2)); sfx = np.zeros((N, 2)); vo = np.zeros(N)


def put(b, x, t, g=1, pan=0):
    i = int(t * R); n = min(len(x), N - i)
    if n <= 0: return
    if x.ndim == 1: x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.2
    b[i:i + n] += x[:n] * g


f = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda d: np.arange(int(d * R)) / R
lp = lambda x, c, o=2: sosfilt(butter(o, c, 'low', fs=R, output='sos'), x, axis=0)
hp = lambda x, c, o=2: sosfilt(butter(o, c, 'high', fs=R, output='sos'), x, axis=0)


def env(n, a, r):
    e = np.ones(n); a = max(1, min(int(a * R), n)); r = max(1, min(int(r * R), n))
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def piano(m, d=5, v=1):
    t = T(d); x = 0
    for k in range(1, 9):
        fr = f(m) * k * np.sqrt(1 + .0004 * k * k)
        x = x + np.sin(2 * np.pi * fr * t + k) * np.exp(-t * (.55 + .42 * k)) / k ** 1.7 * (v ** (k * .25))
    x += .05 * lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 40)
    return x * np.minimum(1, t / .006) * env(len(t), .001, .4) * .3


def pad(ms, d, c=900, a=1.6, r=2.2):
    t = T(d + r); o = np.zeros((len(t), 2))
    for m in ms:
        for ch in (0, 1):
            for det in (-.07, .05, 0):
                p = f(m + det * (1 if ch else -1)) * t + rng.random(); o[:, ch] += 2 * (p % 1) - 1
    return lp(lp(o, c), c * 1.6) * env(len(t), a, r)[:, None] * .035


def pluck(m, d=.5, c=2600):
    t = T(d); x = (2 * ((f(m) * t) % 1) - 1) * .5 + np.sin(2 * np.pi * f(m) * t)
    return lp(x, c) * np.exp(-t * 9) * np.minimum(1, t / .004) * .16


def sub(m, d): t = T(d); return np.sin(2 * np.pi * f(m) * t) * env(len(t), .5, .7) * .2
def kick(): t = T(.4); return np.sin(2 * np.pi * (46 * t + 7 * (1 - np.exp(-t * 26)))) * np.exp(-t * 9) * .5
def tick(): t = T(.05); return hp(rng.standard_normal(len(t)), 6000) * np.exp(-t * 140) * .1


def boom():
    t = T(3.5)
    return (np.sin(2 * np.pi * (34 * t + 5 * (1 - np.exp(-t * 9)))) * np.exp(-t * 1.6) + .12 * lp(rng.standard_normal(len(t)), 300) * np.exp(-t * 4)) * np.minimum(1, t / .005) * .8


def whoosh(d, up=.7):
    n = int(d * R); x = rng.standard_normal((n, 2)); u = np.linspace(0, 1, n)
    lo = lp(x, 500); hi = hp(lp(x, 3800), 500)
    e = np.where(u < up, (u / up) ** 2.6, ((1 - u) / (1 - up)).clip(0) ** 1.6)
    return (lo * .6 + hi * (e ** 1.4)[:, None] * .5) * e[:, None] * .32


def ping(m): t = T(1.6); return (np.sin(2 * np.pi * f(m) * t) + .3 * np.sin(2 * np.pi * f(m) * 2.01 * t)) * np.exp(-t * 4.5) * np.minimum(1, t / .003) * .11
def uiclick(): t = T(.06); return (np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 120) + .5 * hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 220)) * .22


# ---- score: 40 bars of 3 s (80 bpm), D minor, resolving to D major
Dm, Bb, Fm, C, Gm, A = [50, 57, 62, 65], [46, 58, 62, 65], [53, 57, 60, 65], [48, 55, 64, 67], [43, 58, 62, 67], [45, 57, 61, 64]
Dj = [50, 57, 62, 66]
bars = [Dm, Dm, Bb, Bb, Fm, C, Dm, Gm, Bb, Dm, C, A, Dm, Bb, Fm, C, Dm, Bb, Gm, A, Dm, Dm, Bb, Fm, C, Dm, Bb, Fm, C, Gm, Bb, Fm, C, Dm, Bb, Gm, Bb, C, Dj, Dj]
lvl = np.interp(np.arange(40) * 3, [0, 9, 18, 24, 36, 48, 54, 63, 69, 72, 90, 96, 105, 111, 117], [.35, .5, .95, .55, .65, 1, .6, .8, .7, .42, .5, .55, .65, 1, 1])
for i, c in enumerate(bars):
    t = i * 3; L = lvl[i]
    put(mus, pad(c, 3.0, 500 + 900 * L), t, L * 1.25); put(mus, sub(c[0] - 12 if c[0] > 45 else c[0], 3.3), t, L * .9)
    if i == 39: continue
    if t < 24 or t >= 90:
        for k, (o, j) in enumerate([(0, 2), (.75, 3), (1.5, 1), (2.25, 2)] if t >= 9 else [(0, 2), (1.5, 3)]):
            put(mus, piano(c[j] + 12, 4, .7), t + o, .62 if t < 111 else .8, (-.3, .3)[k % 2])
    elif 69 <= t < 90:
        for o, j in [(0, 3), (1.5, 2)]: put(mus, piano(c[j] + 12, 4, .5), t + o, .4, .2)
    if 36 <= t < 54 or 69 <= t < 90 or 108 <= t < 117:
        g = .55 if t < 54 else .2 if t < 100 else .33
        for k in range(16): put(mus, pluck(c[[1, 2, 3, 2][k % 4]] + (12 if k % 8 < 4 else 24), .45, 1500 + 1200 * L), t + k * .1875, g * (1 if k % 4 == 0 else .65), np.sin(k * 1.1) * .6)
    if 54 <= t < 66:
        for k in range(12):
            put(mus, pluck(c[1 + k % 3] + 24, .22, 4200), t + k * .25, .3, (-.5, .5)[k % 2]); put(mus, tick(), t + k * .25, .8, (.4, -.4)[k % 2])
    if 24 <= t < 66 or 108 <= t < 114:
        for k in range(4):
            if 39 <= t < 66 or k % 2 == 0: put(mus, kick(), t + k * .75, .42 * L)
            if t >= 39: put(mus, tick(), t + k * .75 + .375, .9, .2)
put(mus, piano(38, 8, .8) + piano(50, 8, .7) + piano(62, 8) + piano(66, 8) + piano(74, 8), 117, .6)

# ---- effects, placed on the picture
for t, d in [(7.9, 2.6), (18.2, 2), (21.8, 1.8), (35.2, 2.2), (48.6, 1.6), (53.8, 2), (63.7, 1.6), (68.4, 2), (88.4, 1.4), (91.1, 1.4), (101.3, 1.7), (105.2, 2), (109.2, 2.4)]: put(sfx, whoosh(d), t, .8)
for t, g in [(17.4, .8), (65.2, .75), (102.5, .7), (111.2, .85)]: put(sfx, boom(), t, g)
for t, m in zip([1.2, 2.0, 2.8, 3.6], [74, 77, 81, 86]): put(sfx, ping(m), t, .45, (-.5, .5)[m % 2])
for t, m in zip([24, 25.6, 27.6, 29.4, 31], [69, 74, 72, 77, 76]): put(sfx, ping(m), t, .4)
for t, m in zip([39.6, 41.1, 42.6, 44.1, 45.6], [74, 77, 81, 84, 86]): put(sfx, ping(m), t, .75, (m % 5 - 2) / 3)
for i in range(4): put(sfx, ping(86 + i * 2), 60.6 + i * .75, .45, .3)
for t in (75.6, 77.4, 82.9, 85.6, 97.6): put(sfx, uiclick(), t, .35)
put(sfx, uiclick(), 97.6 + 3.9 - .9, 1)
for k in range(60): put(sfx, ping(int(rng.choice([86, 89, 93, 98]))), rng.uniform(8.6, 12.4) if k < 34 else rng.uniform(109, 112), .07, rng.uniform(-.9, .9))

n = int(3.2 * R); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / R * 2.1)[:, None]; ir = lp(hp(ir, 180), 5200); ir /= np.sqrt((ir ** 2).sum(0))
rv = lambda x, w: x + w * np.stack([fftconvolve(x[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
mus = rv(mus, .38); sfx = rv(sfx, .4)

# ---- voice
cues = []


def rd(name):
    a, sr = sf.read(f'tts/af_heart_{name}.wav'); e = np.abs(a) > .01; i = np.argmax(e); j = len(e) - np.argmax(e[::-1])
    return resample_poly(a[max(0, i - 500):j + 2500], R // 1000, sr // 1000)


def say(x, t, name):
    x = x * env(len(x), .005, .05); i = int(t * R); vo[i:i + len(x)] += x; cues.append((name, t, t + len(x) / R))


for name, t in [('s1', 2.6), ('s2a', 10.6), ('s2b', 17.5), ('s3', 23.9), ('s4', 37.9), ('s5', 55.6), ('s7', 92.9), ('s8a', 106.2), ('s8b', 111.6), ('s8c', 115.3)]: say(rd(name), t, name)
x = rd('s6'); w = int(.02 * R); q = np.array([np.sqrt((x[i:i + w] ** 2).mean()) for i in range(0, len(x) - w, w)]) < .012
gaps = []; i = 0
while i < len(q):
    if q[i]:
        j = i
        while j < len(q) and q[j]: j += 1
        if j - i >= 5: gaps.append((round(i * .02, 2), round(j * .02, 2)))
        i = j
    i += 1
print('scene 6 pauses', gaps)
if os.path.exists('s6cuts.json'):
    p = [0] + json.load(open('s6cuts.json')) + [len(x) / R]
    for k, t in enumerate([71.2, 77.5, 83.0, 86.0]): say(x[int(p[k] * R):int(p[k + 1] * R)], t, 's6' + 'abcd'[k])
vo = hp(vo, 75); k = int(.12 * R); lev = np.sqrt(fftconvolve(vo ** 2, np.ones(k) / k, 'same').clip(0))
vo = vo / np.maximum(1, lev / .09) ** .35; vo /= np.abs(vo).max()
v2 = rv(np.stack([vo, vo], 1), .035) * .8
k = int(.7 * R); h = np.hanning(k); duck = np.clip(fftconvolve((np.abs(vo) > .02).astype(float), h / h.sum(), 'same') * 2.2, 0, 1)
mus /= np.abs(mus).max(); sfx /= np.abs(sfx).max()
mix = mus * (.62 * (1 - .62 * duck))[:, None] + sfx * (.42 * (1 - .35 * duck))[:, None] + v2
mix *= env(N, .4, 1.2)[:, None]; mix = np.tanh(mix * .95); mix /= np.abs(mix).max() / .9
sf.write('mix.wav', mix, R); sf.write('vo.wav', vo, R)
cues.sort(key=lambda c: c[1])
for c in cues: print(c[0], round(c[1], 2), round(c[2], 2))
json.dump(cues, open('cues.json', 'w'))
