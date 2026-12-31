"""Lofi Jingle Bells (public-domain tune, J. Pierpont 1857), synthesized from scratch.
Everything is rendered circularly (notes, reverb, filters, wow) so the file loops seamlessly."""
import numpy as np, wave, sys

SR = 44100
BPM = 76
SPB = 60 / BPM
SWING = 0.63
rng = np.random.default_rng(2027)

INTRO, VERSE, CHORUS, OUTRO = 4, 16, 16, 4
BARS = INTRO + VERSE + CHORUS + OUTRO
L = int(round(BARS * 4 * SPB * SR))
t_all = np.arange(L) / SR

def bt(beat):
    """beat -> seconds, with swung 8ths"""
    b = np.floor(beat); f = beat - b
    if abs(f - 0.5) < 1e-6: f = SWING
    return (b + f) * SPB

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def add(buf, start_s, sig):
    i0 = int(round(start_s * SR)) % L
    n = len(sig)
    idx = (np.arange(n) + i0) % L
    np.add.at(buf, idx, sig) if n > L else None
    if n <= L:
        end = i0 + n
        if end <= L: buf[i0:end] += sig
        else:
            k = L - i0
            buf[i0:] += sig[:k]; buf[:n - k] += sig[k:]

def fft_filter(x, resp):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * resp(f), len(x))

def lp(fc, order=2): return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order))
def hp(fc, order=2): return lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order))
def bp(lo, hi, order=2): return lambda f: lp(hi, order)(f) * hp(lo, order)(f)

# ---------------- instruments ----------------
def rhodes(m, dur, vel=0.8, detune=0.0):
    f = hz(m) * (1 + detune)
    n = int((dur + 1.2) * SR); t = np.arange(n) / SR
    idx = (1.0 + 1.6 * vel) * np.exp(-t / 0.22) + 0.25
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    y += 0.10 * vel * np.sin(2 * np.pi * f * 7.1 * t) * np.exp(-t / 0.035)  # tine
    dec = 1.9 if m < 60 else 1.4
    env = np.minimum(t / 0.004, 1) * np.exp(-t / dec)
    rel = np.clip(1 - (t - dur) / 0.35, 0, 1)
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.2 * t)
    return 0.22 * vel * y * env * rel * trem

def musicbox(m, vel=0.7):
    f = hz(m); n = int(2.2 * SR); t = np.arange(n) / SR
    y = (np.sin(2*np.pi*f*t) * np.exp(-t/1.1) + 0.30*np.sin(2*np.pi*2*f*t) * np.exp(-t/0.45)
         + 0.10*np.sin(2*np.pi*3.01*f*t) * np.exp(-t/0.2) + 0.06*np.sin(2*np.pi*4.17*f*t) * np.exp(-t/0.08))
    return 0.16 * vel * y * np.minimum(t / 0.002, 1)

def bass(m, dur, vel=0.9):
    f = hz(m); n = int((dur + 0.3) * SR); t = np.arange(n) / SR
    y = np.sin(2*np.pi*f*t) + 0.18*np.sin(2*np.pi*2*f*t) + 0.05*np.sin(2*np.pi*3*f*t)
    env = np.minimum(t / 0.01, 1) * np.exp(-t / 1.2) * np.clip(1 - (t - dur) / 0.12, 0, 1)
    return 0.26 * vel * y * env

def kick(vel=1.0):
    n = int(0.45 * SR); t = np.arange(n) / SR
    fr = 45 + 75 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sin(ph) * np.exp(-t / 0.18) + 0.25 * np.exp(-t / 0.004) * rng.standard_normal(n) * 0.3
    return 0.45 * vel * y

def snare(vel=1.0):
    n = int(0.35 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = fft_filter(noise, bp(900, 5000))
    y = 0.6 * noise * np.exp(-t / 0.09) + 0.35 * np.sin(2*np.pi*190*t) * np.exp(-t / 0.05)
    return 0.20 * vel * y

def hat(vel=1.0, open_=False):
    n = int(0.25 * SR); t = np.arange(n) / SR
    noise = fft_filter(rng.standard_normal(n), hp(6500, 3))
    return 0.075 * vel * noise * np.exp(-t / (0.09 if open_ else 0.028))

_jingle_bank = None
def jingle(vel=1.0):
    """one shake of sleigh bells: a cluster of tiny bells + shaker noise"""
    n = int(0.4 * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for _ in range(9):
        f = rng.uniform(3800, 7600); d = int(rng.uniform(0, 0.045) * SR)
        tt = t[: n - d]
        y[d:] += np.sin(2*np.pi*f*tt + rng.uniform(0, 6)) * np.exp(-tt / rng.uniform(0.04, 0.11))
    noise = fft_filter(rng.standard_normal(n), bp(5000, 11000))
    y = 0.12 * y + 0.5 * noise * np.exp(-t / 0.05)
    return 0.16 * vel * y

# ---------------- score ----------------
V = dict(  # voicings (bass, chord tones)
    Gmaj7=(43, [59, 62, 66, 69]), Em7=(40, [55, 59, 62, 66]), Am7=(45, [55, 60, 64, 71]),
    D9=(38, [54, 60, 64, 69]), D7=(38, [54, 60, 66, 69]), Cmaj7=(36, [55, 59, 62, 64]),
    Bm7=(47, [57, 62, 66, 71]), A9=(45, [55, 59, 61, 64]), E7b9=(40, [56, 62, 65, 71]),
)
intro = ["Cmaj7", "Bm7", "Am7", "D9"]
verse = ["Gmaj7", "Em7", "Gmaj7", "Cmaj7", "Am7", "D9", "D7", "Gmaj7",
         "Gmaj7", "Em7", "Gmaj7", "Cmaj7", "Am7", "D9", ("Am7", "D7"), "Gmaj7"]
chorus = ["Gmaj7", "Em7", "Am7", "D9", "Cmaj7", "Bm7", "A9", "D9",
          "Gmaj7", "Em7", "Am7", "D9", "Cmaj7", ("Bm7", "E7b9"), ("Am7", "D7"), "Gmaj7"]
outro = ["Gmaj7", "Em7", "Cmaj7", "D9"]
song = intro + verse + chorus + outro

Q = lambda notes: [(s, d, m) for s, d, m in notes]
verse_mel = [(0,1,62),(1,1,71),(2,1,69),(3,1,67),(4,3,62),(7,.5,62),(7.5,.5,62),
             (8,1,62),(9,1,71),(10,1,69),(11,1,67),(12,4,64),
             (16,1,64),(17,1,72),(18,1,71),(19,1,69),(20,4,66),
             (24,1,74),(25,1,74),(26,1,72),(27,1,69),(28,4,71),
             (32,1,62),(33,1,71),(34,1,69),(35,1,67),(36,4,62),
             (40,1,62),(41,1,71),(42,1,69),(43,1,67),(44,3,64),(47,1,64),
             (48,1,64),(49,1,72),(50,1,71),(51,1,69),(52,1,74),(53,1,74),(54,1,74),(55,1,74),
             (56,1,76),(57,1,74),(58,1,72),(59,1,69),(60,2,67),(62,2,74)]
half = [(0,1,71),(1,1,71),(2,2,71),(4,1,71),(5,1,71),(6,2,71),
        (8,1,71),(9,1,74),(10,1.5,67),(11.5,.5,69),(12,4,71)]
chorus_mel = (half +
    [(16,1,72),(17,1,72),(18,1.5,72),(19.5,.5,72),(20,1,72),(21,1,71),(22,1,71),(23,.5,71),(23.5,.5,71),
     (24,1,71),(25,1,69),(26,1,69),(27,1,71),(28,2,69),(30,2,74)] +
    [(s + 32, d, m) for s, d, m in half] +
    [(48,1,72),(49,1,72),(50,1.5,72),(51.5,.5,72),(52,1,72),(53,1,71),(54,1,71),(55,.5,71),(55.5,.5,71),
     (56,1,74),(57,1,74),(58,1,72),(59,1,69),(60,4,67)])

keysL = np.zeros(L); keysR = np.zeros(L)
leadL = np.zeros(L); leadR = np.zeros(L)
boxL = np.zeros(L); boxR = np.zeros(L)
bas = np.zeros(L); drm = np.zeros(L); jin = np.zeros(L)

def hum(): return rng.normal(0, 0.006)

for bar, ch in enumerate(song):
    b0 = bar * 4
    parts = [(ch, 0, 4)] if isinstance(ch, str) else [(ch[0], 0, 2), (ch[1], 2, 2)]
    sect = "intro" if bar < INTRO else "verse" if bar < INTRO + VERSE else "chorus" if bar < INTRO + VERSE + CHORUS else "outro"
    for name, off, dur in parts:
        root, tones = V[name]
        # keys: strum the chord slightly, re-strike softly on the swung "and" of 3 for full-bar chords
        hits = [(off, dur - 0.1, 0.75)] if dur == 2 else [(0, 2.4, 0.8), (2.5, 1.4, 0.5)]
        for hs, hd, hv in hits:
            for k, m in enumerate(tones):
                s = bt(b0 + hs) + k * 0.012 + hum()
                v = hv * rng.uniform(.85, 1)
                add(keysL, s, rhodes(m, hd * SPB, v, 0.0012)); add(keysR, s, rhodes(m, hd * SPB, v, -0.0012))
        # bass
        if sect != "intro" or bar >= 2:
            if dur == 4:
                add(bas, bt(b0) + hum(), bass(root, 1.6 * SPB))
                add(bas, bt(b0 + 2.5) + hum(), bass(root + (7 if bar % 2 else 0), 1.2 * SPB, 0.7))
            else:
                add(bas, bt(b0 + off) + hum(), bass(root, 1.8 * SPB))
    # drums
    if sect in ("verse", "chorus") or (sect == "intro" and bar >= 2) or (sect == "outro" and bar < INTRO + VERSE + CHORUS + 3):
        add(drm, bt(b0) + hum(), kick(1.0))
        add(drm, bt(b0 + 2.5) + hum(), kick(0.8))
        if bar % 2: add(drm, bt(b0 + 3.5) + hum(), kick(0.45))
        add(drm, bt(b0 + 1) + hum() + 0.01, snare(1.0))
        add(drm, bt(b0 + 3) + hum() + 0.01, snare(0.95))
        for e in range(8):
            v = (0.9 if e % 2 == 0 else 0.55) * rng.uniform(.8, 1)
            add(drm, bt(b0 + e * 0.5) + hum(), hat(v, open_=(e == 7 and bar % 4 == 3)))
    if sect == "chorus" or (sect == "outro" and bar < INTRO + VERSE + CHORUS + 2):
        for e in range(8):
            v = (1.0 if e % 4 == 0 else 0.7 if e % 2 == 0 else 0.5) * rng.uniform(.8, 1)
            add(jin, bt(b0 + e * 0.5) + hum(), jingle(v))
    # music-box twinkles in intro / outro
    if sect in ("intro", "outro"):
        root, tones = V[song[bar] if isinstance(song[bar], str) else song[bar][0]]
        arp = [tones[0] + 24, tones[2] + 24, tones[3] + 24, tones[1] + 24]
        for k, m in enumerate(arp):
            s = bt(b0 + 0.5 + k * 1.0) + hum()
            sig = musicbox(m, 0.55 if k else 0.7)
            add(boxL, s, sig * 0.8); add(boxR, s, sig)

def place_melody(mel, start_bar, rh=True, box=False, rh_vel=0.75):
    for s, d, m in mel:
        st = bt(start_bar * 4 + s) + hum()
        if rh:
            sig = rhodes(m, d * SPB * 0.9, rh_vel * rng.uniform(.9, 1))
            add(leadL, st, sig); add(leadR, st, sig)
        if box:
            sig = musicbox(m + 12, 0.75)
            add(boxL, st, sig); add(boxR, st, sig * 0.85)

place_melody(verse_mel, INTRO, rh=True, box=False, rh_vel=0.7)
place_melody(chorus_mel, INTRO + VERSE, rh=True, box=True, rh_vel=0.75)

# ---------------- mix ----------------
def pan(x, p):  # p -1..1
    a = (p + 1) * np.pi / 4
    return x * np.cos(a), x * np.sin(a)

L_ = 0.9 * keysL + 1.05 * leadL + 0.8 * boxL + 0.25 * jin
R_ = 0.9 * keysR + 1.05 * leadR + 0.8 * boxR + 0.25 * jin
jl, jr = pan(jin, 0.35); L_ += jl * 0.8; R_ += jr * 0.8
L_ += bas + drm; R_ += bas + drm

# reverb send (circular convolution: tails wrap into the loop start)
send_L = 0.32 * keysL + 0.30 * leadL + 0.45 * boxL + 0.15 * jin + 0.06 * drm
send_R = 0.32 * keysR + 0.30 * leadR + 0.45 * boxR + 0.15 * jin + 0.06 * drm
def ir(seed):
    r = np.random.default_rng(seed); n = int(2.6 * SR); t = np.arange(n) / SR
    h = r.standard_normal(n) * np.exp(-t / 0.55) * np.minimum(t / 0.02, 1)
    h = fft_filter(h, lp(4500)); h /= np.sqrt(np.sum(h ** 2))
    out = np.zeros(L); out[:n] = h; return out
def cconv(x, h): return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h), L)
L_ += 0.55 * cconv(send_L, ir(1)); R_ += 0.55 * cconv(send_R, ir(2))

# lofi tone: gentle low-pass, low cut, soft saturation
tone = lambda f: lp(6500, 2)(f) * hp(35, 2)(f) * (1 + 0.25 * np.exp(-((f - 120) / 80) ** 2))
L_ = fft_filter(L_, tone); R_ = fft_filter(R_, tone)

# tape wow (whole number of cycles per loop, so it stays seamless)
cyc = round(L / SR * 0.45)
wob = 0.0016 * np.sin(2 * np.pi * cyc * np.arange(L) / L) + 0.0006 * np.sin(2 * np.pi * (cyc * 3 + 1) * np.arange(L) / L)
src = (np.arange(L) + wob * SR) % L
def warp(x):
    xx = np.concatenate([x, x[:2]])
    return np.interp(src, np.arange(L + 2), xx)
L_, R_ = warp(L_), warp(R_)

pk = max(np.abs(L_).max(), np.abs(R_).max())
L_ /= pk; R_ /= pk
L_ = np.tanh(1.4 * L_) / np.tanh(1.4); R_ = np.tanh(1.4 * R_) / np.tanh(1.4)

# vinyl crackle + hiss
n_clicks = int(L / SR * 7)
crk = np.zeros(L)
pos = rng.integers(0, L, n_clicks)
amp = rng.exponential(1, n_clicks) * rng.choice([-1, 1], n_clicks)
crk[pos] += amp
crk = fft_filter(crk, bp(1200, 7000, 1))
crk = crk / np.abs(crk).max() * 0.06
hiss = fft_filter(rng.standard_normal(L), lambda f: bp(300, 9000, 1)(f) / np.sqrt(np.maximum(f, 20) / 300))
hiss = hiss / np.std(hiss) * 0.004
L_ += crk + hiss; R_ += crk + hiss * 0.9

pk = max(np.abs(L_).max(), np.abs(R_).max())
L_ *= 0.89 / pk; R_ *= 0.89 / pk
out = np.stack([L_, R_], 1)
pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("seconds", L / SR, "bars", BARS)
