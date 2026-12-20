"""ESC180 Pong AI (V5).

    pong_ai(paddle_frect, other_paddle_frect, ball_frect, table_size) -> "up" | "down" | None

How it plays (details and measurements: REPORT.md in the development repository):

* Tracking: the ball's exact velocity is reconstructed every frame by re-simulating the
  previous frame bit-exactly (walls, paddle bounces, side hits, substeps); unknown engine
  parameters (paddle_bounce, max_angle, wall_bounce) are inferred from mismatches.
* Prediction: closed-form flight to the next paddle window (pygame integer wall truncation,
  0.1-step backtracking, mid-frame substep effects all reproduced).  When the substep count
  is ambiguous (|v| within rounding of an integer, i.e. serves), the contact is planned to be
  valid under both possible counts.
* Defense: any ball that can be reached is reached (face hit, or a later side hit).
* Offense: among reachable contact points, pick the shot with the largest reachability
  margin against a clairvoyant opponent (forced winners first, else least opponent slack).
* Recovery: while the opponent is to hit, stand at the minimax point that minimises the
  worst-case shortfall over all its possible shots; between points wait at the position
  that best covers the (upward-biased) serve distribution.
* Budget: at most 4 shot-table entries per call (40 us cap), candidate scoring capped at
  100 us, everything inside try/except; only `math` and `time` are imported.
"""
import math
from time import perf_counter as _clock

# ----------------------------------------------------------------------------- tunables
_FILL = 4              # max shot-table entries built per call (amortised over the ball's flight)
_FILL_T = 40e-6        # s: ...but stop building after this long (at least one entry per call)
_HARD = 100e-6         # s: guard for slow machines: candidate scoring stops after this long
_EVAL_MAX = 32         # max shot candidates scored per call
_SAFE = 1.0            # px: margin above which a shot counts as a forced (unreturnable) winner
_HYST = 1.0            # px: keep previous target unless a candidate beats it by this much
_OFFENSE = True        # ablation: choose contact offset by reachability margin
_RECOVER = True        # ablation: minimax recovery positioning
_FIRST_ONLY = True     # margin from first window check only (empirically stronger, see report)
_READY = True          # wait at the serve-optimal position (not the centre) when nothing to do
_TIEBREAK = True       # among forced winners prefer those also robust to side hits


# ============================================================================ physics core
class _Geo(object):
    __slots__ = ('W', 'H', 'pw', 'ph', 'bw', 'bh', 'lx', 'rx', 'YB', 'Hi', 'BH',
                 'WL0', 'WL1', 'WR0', 'WR1', 'cx0', 'cy0', 'pmax', 'key',
                 'max_angle', 'pb', 'wb', 'hc', 'hw', 'ready', 'dust', 'cand')

    def __init__(self, key, W, H, pw, ph, bw, bh, lx, rx):
        self.key = key
        self.W = W; self.H = H; self.pw = pw; self.ph = ph; self.bw = bw; self.bh = bh
        self.lx = lx; self.rx = rx
        self.Hi = int(H); self.BH = int(bh)
        # bottom wall rect collision  <=>  int(y) + int(bh) > int(H)  <=> y >= YB
        # top wall rect collision     <=>  int(y) < 0                 <=> y <= -1
        self.YB = float(self.Hi - self.BH + 1)
        # interception windows (ball x at a substep start)
        self.WL0 = lx + pw / 2 - .5 * bw      # left:  WL0 <= x < WL1
        self.WL1 = lx + pw
        self.WR0 = rx - bw                    # right: WR0 < x <= WR1
        self.WR1 = rx + pw / 2 - .5 * bw
        self.cx0 = W / 2 - bw / 2
        self.cy0 = H / 2 - bh / 2
        self.pmax = H - ph
        self.hc = (ph - bh) / 2.0             # paddle top that centres a ball with top y: y - hc
        self.hw = (ph + bh) / 2.0
        self.max_angle = 45.0
        self.pb = 1.2
        self.wb = 1.0
        self.dust = False                     # random wall-bounce noise observed
        self.cand = None                      # unconfirmed (pb, max_angle) estimate
        self.ready = _ready_pos(self)


def _ready_pos(G, spd=2.0):
    """Waiting position (paddle top) for a fresh serve.  The engine serves from the centre
    in a random direction with vy/|v| in [-0.809, +0.309] (biased upward).  Choose the
    position that maximises the worst-case time headroom over the serve angles
    (ties: the larger mean headroom), assuming a paddle speed of 1 px/frame."""
    D = G.cx0 - G.WL1
    L = G.YB + 1.0
    pm = G.pmax
    if D <= 0.0 or L <= 0.0 or pm <= 0.0:
        return pm / 2 if pm > 0 else 0.0
    smp = []
    for i in range(12):
        u = i / 11.0                                   # include the extreme serve angles
        a = (0.4 + 0.4 * u) * math.pi + 0.5 * math.pi
        vx = spd * math.cos(a); vy = spd * math.sin(a)
        t = D / -vx
        p = (G.cy0 + vy * t + 1.0) % (2.0 * L)        # unfold the wall reflections
        if p > L:
            p = 2.0 * L - p
        smp.append((p - 1.0 - G.ph, p - 1.0 + G.bh, t + 1.0))

    def score(P0):
        worst = 1e18; tot = 0.0
        for lo, hi, t in smp:
            d = lo - P0 if P0 <= lo else (P0 - hi if P0 >= hi else 0.0)
            v = t - d
            if v < worst:
                worst = v
            tot += v
        return worst + 0.01 * tot / 12.0

    best_s = None; best_p = 0.0
    for i in range(21):
        P0 = pm * i / 20.0
        s = score(P0)
        if best_s is None or s > best_s:
            best_s = s; best_p = P0
    c = best_p; h = pm / 20.0
    for i in range(-4, 5):
        P0 = c + h * i / 4.0
        if 0.0 <= P0 <= pm:
            s = score(P0)
            if s > best_s:
                best_s = s; best_p = P0
    return float(int(best_p + 0.5))


def _nsub(vx, vy):
    n = int((vx ** 2 + vy ** 2) ** .5)
    return n if n > 0 else 1


def _fly(x, y, vx, vy, j, nf, side, G, nn=0, out=None):
    """Advance a paddle-less ball from a substep start (frame offset 0, substep j of a
    frame with nf substeps) to the first substep start (after wall handling) that lies
    in `side`'s interception window.  Returns (g, j, x, y, vx, vy, nf, mf) or None.
    If `out` is a list: out[0] = whether that substep had a wall bounce, out[1] = number of
    wall bounces on the way."""
    YB = G.YB
    wb = G.wb
    if side == 0:
        W0 = G.WL0; W1 = G.WL1
        if vx >= 0.0:
            return None
    else:
        W0 = G.WR0; W1 = G.WR1
        if vx <= 0.0:
            return None
    if nn <= 0:
        nn = _nsub(vx, vy)
    mf = 1.0 / nf
    g = 0
    nb = 0
    for _ in range(400):
        bounced = False
        if y <= -1.0:
            sy = (-.1 * vy) * mf
            if sy <= 0.0:
                return None
            c = int((-1.0 - y) / sy) + 1
            vx2 = wb * vx; vy2 = -wb * vy
            x = x + c * ((-.1 * vx) * mf) + c * ((.1 * vx2) * mf)
            y = y + c * sy + c * ((.1 * vy2) * mf)
            if wb != 1.0:
                vx = vx2; vy = vy2; nn = _nsub(vx, vy)
            else:
                vy = vy2
            bounced = True
            nb += 1
        elif y >= YB:
            sy = (.1 * vy) * mf
            if sy <= 0.0:
                return None
            c = int((y - YB) / sy) + 1
            vx2 = wb * vx; vy2 = -wb * vy
            x = x - c * ((.1 * vx) * mf) + c * ((.1 * vx2) * mf)
            y = y - c * sy + c * ((.1 * vy2) * mf)
            if wb != 1.0:
                vx = vx2; vy = vy2; nn = _nsub(vx, vy)
            else:
                vy = vy2
            bounced = True
            nb += 1
        if side == 0:
            if x < W1:
                if x >= W0:
                    if out is not None:
                        out[0] = bounced; out[1] = nb
                    return (g, j, x, y, vx, vy, nf, mf)
                return None
        else:
            if x > W0:
                if x <= W1:
                    if out is not None:
                        out[0] = bounced; out[1] = nb
                    return (g, j, x, y, vx, vy, nf, mf)
                return None
        if bounced:
            j += 1
            if j >= nf:
                g += 1; j = 0; nf = nn; mf = 1.0 / nf
            continue
        dx = vx * mf; dy = vy * mf
        if dy < 0.0:
            t = (y + 1.0) / -dy
            kw = int(t)
            if kw < t:
                kw += 1
        elif dy > 0.0:
            t = (YB - y) / dy
            kw = int(t)
            if kw < t:
                kw += 1
        else:
            kw = 1 << 30
        if side == 0:
            kwin = int((x - W1) / -dx) + 1
        else:
            kwin = int((W0 - x) / dx) + 1
        k = kw if kw < kwin else kwin
        if nn != nf:
            r = nf - j
            if r < k:
                k = r
        x += k * dx; y += k * dy
        j += k
        if j >= nf:
            g += j // nf; j = j % nf
            if nn != nf:
                nf = nn; mf = 1.0 / nf
    return None


def _wchecks(e, eb, side, G, nn=0):
    """Every window check (frame offset g, ball top y) of a paddle-less ball from window
    check e onward, with exact substep and wall handling.  eb: e's substep had a wall bounce.
    nn: substeps per frame for the current speed (0: compute from the velocity)."""
    g, j, x, y, vx, vy, nf, mf = e
    YB = G.YB; wb = G.wb
    if side == 0:
        W0 = G.WL0; W1 = G.WL1
    else:
        W0 = G.WR0; W1 = G.WR1
    res = [(g, y)]
    moved = eb
    for _ in range(300):
        if not moved:
            x = x + vx * mf; y = y + vy * mf
        j += 1
        if j >= nf:
            g += 1; j = 0; nf = nn if nn > 0 else _nsub(vx, vy); mf = 1.0 / nf
        moved = False
        if y <= -1.0:
            sy = (-.1 * vy) * mf
            if sy <= 0.0:
                break
            c = int((-1.0 - y) / sy) + 1
            vx2 = wb * vx; vy2 = -wb * vy
            x = x + c * ((-.1 * vx) * mf) + c * ((.1 * vx2) * mf)
            y = y + c * sy + c * ((.1 * vy2) * mf)
            if wb != 1.0:
                nn = 0
            vx = vx2; vy = vy2; moved = True
        elif y >= YB:
            sy = (.1 * vy) * mf
            if sy <= 0.0:
                break
            c = int((y - YB) / sy) + 1
            vx2 = wb * vx; vy2 = -wb * vy
            x = x - c * ((.1 * vx) * mf) + c * ((.1 * vx2) * mf)
            y = y - c * sy + c * ((.1 * vy2) * mf)
            if wb != 1.0:
                nn = 0
            vx = vx2; vy = vy2; moved = True
        if side == 0:
            if not (W0 <= x < W1):
                break
        elif not (W0 < x <= W1):
            break
        res.append((g, y))
    return res


def _intersect(x, y, px, py, G):
    bw = G.bw
    if x < px:
        if px >= x + bw:
            return False
    elif x > px:
        if x >= px + G.pw:
            return False
    if y < py:
        if py >= y + G.bh:
            return False
    elif y > py:
        if y >= py + G.ph:
            return False
    return True


def _bounce_v(vx, vy, rel, facing, G, accel):
    sign = 1 - 2 * facing
    theta = sign * rel * G.max_angle * math.pi / 180
    c = math.cos(theta); s = math.sin(theta)
    v0 = c * vx - s * vy
    v1 = s * vx + c * vy
    v0 = -v0
    c2 = math.cos(-theta); s2 = math.sin(-theta)
    w0 = c2 * v0 - s2 * v1
    w1 = c2 * v1 + s2 * v0
    d = 2 * facing - 1
    if w0 * d < 1:
        q = w0 ** 2 + w1 ** 2 - 1
        if q < 0.0:
            q = 0.0
        if w1 == 0.0:
            w1 = 0.0
        else:
            w1 = (w1 / abs(w1)) * math.sqrt(q)
        w0 = d
    if accel:
        return w0 * G.pb, w1 * G.pb
    return w0, w1


def _impact(e, P, side, G, accel=True):
    """Exact emulation of the paddle collision at window check e with paddle top at P.
    Returns the state at the next substep start (g, j, x, y, vx, vy, nf, mf) or None if
    the paddle does not overlap the ball at this check."""
    g, j, x, y, vx, vy, nf, mf = e
    bh = G.bh; ph = G.ph
    if not (P < y + bh and y < P + ph):
        return None
    px = G.lx if side == 0 else G.rx
    YB = G.YB
    bxs = (-.1 * vx) * mf; bys = (-.1 * vy) * mf
    c = 0
    while c < 400 and _intersect(x, y, px, P, G) and not (y <= -1.0) and not (y >= YB):
        x = x + bxs; y = y + bys; c += 1
    rel = ((y + .5 * bh) - (P + ph / 2)) / ph
    if rel > 0.5:
        rel = 0.5
    elif rel < -0.5:
        rel = -0.5
    facing = 1 if side == 0 else 0
    vx2, vy2 = _bounce_v(vx, vy, rel, facing, G, accel)
    fxs = (.1 * vx2) * mf; fys = (.1 * vy2) * mf
    k = 0
    while (c > 0 or _intersect(x, y, px, P, G)) and k < 800:
        x = x + fxs; y = y + fys; c -= 1; k += 1
    j += 1
    if j >= nf:
        g += 1; j = 0; nf = _nsub(vx2, vy2); mf = 1.0 / nf
    return (g, j, x, y, vx2, vy2, nf, mf)


def _face(e, side, G):
    """Backtrack shared by every 'face' hit at check e (paddle overlapping the ball along the
    whole backtrack).  Returns (c, xb, yb, ymin, ymax) or None (walls interfere)."""
    g, j, x, y, vx, vy, nf, mf = e
    bxs = (-.1 * vx) * mf; bys = (-.1 * vy) * mf
    YB = G.YB
    c = 0
    ymin = ymax = y
    if side == 0:
        lim = G.lx + G.pw
        while x < lim:
            if y <= -1.0 or y >= YB or c > 300:
                return None
            if y < ymin:
                ymin = y
            elif y > ymax:
                ymax = y
            x = x + bxs; y = y + bys; c += 1
    else:
        px = G.rx; bw = G.bw
        while x + bw > px:
            if y <= -1.0 or y >= YB or c > 300:
                return None
            if y < ymin:
                ymin = y
            elif y > ymax:
                ymax = y
            x = x + bxs; y = y + bys; c += 1
    return (c, x, y, ymin, ymax)


def _post(e, face, P, side, G, accel):
    """State after a paddle hit at check e with paddle top P (fast path for face hits)."""
    if face is not None and face[4] - G.ph < P < face[3] + G.bh:
        c, x, y = face[0], face[1], face[2]
        bh = G.bh; ph = G.ph
        rel = ((y + .5 * bh) - (P + ph / 2)) / ph
        if rel > 0.5:
            rel = 0.5
        elif rel < -0.5:
            rel = -0.5
        vx2, vy2 = _bounce_v(e[4], e[5], rel, 1 if side == 0 else 0, G, accel)
        mf = e[7]
        x = x + c * ((.1 * vx2) * mf); y = y + c * ((.1 * vy2) * mf)
        g = e[0]; j = e[1] + 1; nf = e[6]
        if j >= nf:
            g += 1; j = 0; nf = _nsub(vx2, vy2); mf = 1.0 / nf
        return (g, j, x, y, vx2, vy2, nf, mf)
    return _impact(e, P, side, G, accel)


def _emulate_frame(x, y, vx, vy, prev, nf, ly, ry, G):
    """Exact replica of one game frame of ball motion with both paddles present.
    Returns (x, y, vx, vy, prev, hit, hinfo, wall)."""
    mf = 1.0 / nf
    YB = G.YB
    lx = G.lx; rx = G.rx; bw = G.bw; bh = G.bh; pw = G.pw; ph = G.ph
    hit = -1
    hinfo = None
    wall = False
    for _s in range(nf):
        moved = False
        if y <= -1.0:
            c = 0
            while y <= -1.0 and c < 400:
                x = x + (-.1 * vx) * mf; y = y + (-.1 * vy) * mf; c += 1
            vx, vy = (G.wb * vx * 1.0, -G.wb * vy * 1.0)
            while c > 0 or y <= -1.0:
                x = x + (.1 * vx) * mf; y = y + (.1 * vy) * mf; c -= 1
                if c < -400:
                    break
            moved = True
            wall = True
        if y >= YB:
            c = 0
            while y >= YB and c < 400:
                x = x + (-.1 * vx) * mf; y = y + (-.1 * vy) * mf; c += 1
            vx, vy = (G.wb * vx * 1.0, -G.wb * vy * 1.0)
            while c > 0 or y >= YB:
                x = x + (.1 * vx) * mf; y = y + (.1 * vy) * mf; c -= 1
                if c < -400:
                    break
            moved = True
            wall = True
        for i in (0, 1):
            px = lx if i == 0 else rx
            py = ly if i == 0 else ry
            if py is None or not _intersect(x, y, px, py, G):
                continue
            cx = x + .5 * bw
            pcx = px + pw / 2
            if (i == 0 and cx < pcx) or (i == 1 and cx > pcx):
                continue
            c = 0
            while c < 400 and _intersect(x, y, px, py, G) and not (y <= -1.0) and not (y >= YB):
                x = x + (-.1 * vx) * mf; y = y + (-.1 * vy) * mf; c += 1
            rel = ((y + .5 * bh) - (py + ph / 2)) / ph
            if rel > 0.5:
                rel = 0.5
            elif rel < -0.5:
                rel = -0.5
            hinfo = (vx, vy, rel, prev != i)
            vx, vy = _bounce_v(vx, vy, rel, 1 if i == 0 else 0, G, prev != i)
            prev = i
            hit = i
            k = 0
            while (c > 0 or _intersect(x, y, px, py, G)) and k < 800:
                x = x + (.1 * vx) * mf; y = y + (.1 * vy) * mf; c -= 1; k += 1
            moved = True
        if not moved:
            x = x + vx * mf; y = y + vy * mf
    return x, y, vx, vy, prev, hit, hinfo, wall


# ============================================================================ tracking
class _Side(object):
    def __init__(self):
        self.frame = 0
        self.last = None          # last observed ball position (x, y)
        self.st = None            # model [x, y, vx, vy] at current frame start
        self.prev = None          # last paddle index that hit the ball (None/0/1)
        self.nf = 0               # substeps per frame hypothesis for current velocity
        self.nalt = 0             # alternative hypothesis (0 = none)
        self.opp_prev = None      # opponent paddle y seen at previous call
        self.traj = 0             # trajectory id (changes whenever velocity changes)
        self.pending = None       # (kind, info) awaiting a clean velocity to estimate params
        self.fresh = 0            # 1 if model was re-established from differences this frame
        self.sp = 1.0             # paddle speed estimate
        self.last_my = None
        self.last_cmd = None
        self.target = None
        # incoming plan
        self.ip_traj = -1
        self.ip_e = None
        self.ip_f0 = 0
        self.ip_g = 0             # frame offset of the earliest possible first check
        self.ip_base = 0.0
        self.ip_klo = 0
        self.ip_khi = -1
        self.ip_tab = None
        self.ip_todo = ()
        self.ip_i = 0
        self.ip_face = None
        self.ip_accel = True
        self.ip_best = None
        self.ip_eb = False        # first check's substep had a wall bounce
        self.ip_nb = 0            # wall bounces before the first check
        self.ip_chk = None        # all window checks of the incoming ball (lazy)
        # outgoing plan
        self.op_traj = -1
        self.op_e = None
        self.op_f0 = 0
        self.op_base = 0.0
        self.op_klo = 0
        self.op_khi = -1
        self.op_tab = None
        self.op_todo = ()
        self.op_i = 0
        self.op_face = None
        self.op_accel = True


_SIDES = {}
_GEO = [None]


def _set_n(S, vx, vy):
    s = (vx ** 2 + vy ** 2) ** .5
    m = int(s + 0.5)
    if m >= 2 and abs(s - m) < 1e-9:
        S.nf = m; S.nalt = m - 1
    else:
        S.nf = int(s) if s >= 1.0 else 1
        S.nalt = 0


def _estimate(G, kind, info, vx, vy):
    """Infer engine parameters from a bounce whose outcome we failed to predict."""
    if kind == 0:   # paddle bounce: info = (vin_x, vin_y, rel, accel, facing)
        ix, iy, rel, accel, facing = info
        sin_ = (ix * ix + iy * iy) ** .5
        sout = (vx * vx + vy * vy) ** .5
        if sin_ <= 0.0:
            return
        pb = G.pb
        if accel:
            r = sout / sin_
            if 1.0 <= r <= 3.0:
                pb = r
        ma = G.max_angle
        w0 = vx / pb if accel else vx
        w1 = vy / pb if accel else vy
        if not (abs(abs(w0) - 1.0) < 1e-9 or abs(rel) < 0.05):
            phi = math.atan2(iy, ix)
            two_theta = math.pi - phi - math.atan2(w1, w0)
            two_theta = (two_theta + math.pi) % (2 * math.pi) - math.pi
            sign = 1 - 2 * facing
            m = (two_theta / 2) / (sign * rel * math.pi / 180)
            if 1.0 <= m <= 89.9:
                ma = m
        if G.dust:
            # noisy game: adopt new values only when two independent bounces agree
            c = G.cand
            G.cand = (pb, ma)
            if c is None or abs(c[0] - pb) > 1e-6 * pb or abs(c[1] - ma) > 1e-6 * ma:
                return
        G.pb = pb; G.max_angle = ma
    else:           # wall bounce: info = (vin_x, vin_y)
        ix, iy = info
        if iy != 0.0 and ix != 0.0:
            r = abs(vy / iy)
            # a deterministic restitution scales both components identically; unequal
            # factors mean random 'dust' noise: keep the deterministic model then
            if 0.2 <= r <= 2.0 and abs(abs(vx / ix) - r) < 1e-9 * r:
                G.wb = r
            else:
                G.dust = True


def _track(S, G, side, bx, by, my_y, opp_y):
    st = S.st
    if bx == G.cx0 and by == G.cy0:
        S.st = None; S.prev = None; S.last = (bx, by); S.traj += 1; S.pending = None
        return
    if st is not None:
        x, y, vx, vy = st
        if abs(x + vx - bx) < 1e-7 and abs(y + vy - by) < 1e-7:
            S.st = [bx, by, vx, vy]
            if S.pending is not None and S.fresh:
                _estimate(G, S.pending[0], S.pending[1], vx, vy)
                S.pending = None
            S.fresh = 0
        else:
            if side == 0:
                ly = my_y; ry = opp_y
            else:
                ly = S.opp_prev; ry = my_y
            matches = []
            r = None
            for n in ((S.nf, S.nalt) if S.nalt else (S.nf,)):
                r = _emulate_frame(x, y, vx, vy, S.prev, n, ly, ry, G)
                if abs(r[0] - bx) < 1e-6 and abs(r[1] - by) < 1e-6:
                    matches.append((n, r))
            if matches:
                n, r = matches[0]
                vx2 = r[2]; vy2 = r[3]
                if r[5] >= 0 or G.wb != 1.0:
                    _set_n(S, vx2, vy2)
                elif S.nalt and len(matches) == 1:
                    S.nf = n; S.nalt = 0
                if vx2 != vx or vy2 != vy:
                    S.traj += 1
                S.st = [bx, by, vx2, vy2]
                S.prev = r[4]
                S.fresh = 0
            else:
                if r is not None and S.fresh == 0:
                    if r[5] >= 0 and r[6] is not None:
                        if not r[7]:      # a wall bounce in the same frame could explain it
                            h = r[6]
                            S.pending = (0, (h[0], h[1], h[2], h[3], 1 if r[5] == 0 else 0))
                        S.prev = r[5]
                    elif r[2] != vx or r[3] != vy:
                        S.pending = (1, (vx, vy))
                S.st = None
                S.traj += 1
    if S.st is None and S.last is not None:
        vx = bx - S.last[0]; vy = by - S.last[1]
        if vx != 0.0 or vy != 0.0:
            S.st = [bx, by, vx, vy]
            _set_n(S, vx, vy)
            S.traj += 1
            S.fresh = 1
    S.last = (bx, by)


def _geo(paddle_frect, other_paddle_frect, ball_frect, table_size):
    px = paddle_frect.pos[0]; ox = other_paddle_frect.pos[0]
    lx, rx = (px, ox) if px < ox else (ox, px)
    key = (table_size[0], table_size[1], paddle_frect.size[0], paddle_frect.size[1],
           ball_frect.size[0], ball_frect.size[1], lx, rx)
    G = _GEO[0]
    if G is None or G.key != key:
        G = _Geo(key, table_size[0], table_size[1], paddle_frect.size[0], paddle_frect.size[1],
                 ball_frect.size[0], ball_frect.size[1], lx, rx)
        _GEO[0] = G
    return G


# ============================================================================ strategy
_ORDER = {}


def _order(n):
    """Coarse-to-fine permutation of range(n) (cached)."""
    o = _ORDER.get(n)
    if o is None:
        seen = [False] * n
        o = []
        for st in (8, 4, 2, 1):
            for i in range(0, n, st):
                if not seen[i]:
                    seen[i] = True; o.append(i)
            if n and not seen[n - 1]:
                seen[n - 1] = True; o.append(n - 1)
        o = tuple(o)
        _ORDER[n] = o
    return o


def _krange(y, base, sp, G):
    """Lattice indices k (P = base + k*sp) with P strictly inside (y - ph, y + bh) and in [0, pmax]."""
    klo = math.floor((y - G.ph - base) / sp) + 1
    khi = math.ceil((y + G.bh - base) / sp) - 1
    a = math.ceil((0.0 - base) / sp - 1e-9)
    b = math.floor((G.pmax - base) / sp + 1e-9)
    return (klo if klo > a else a), (khi if khi < b else b)


def _summ(e2, so, G, fbase):
    """Window-check summary at side `so` for flight entry e2 (absolute frames).

    The opponent's reach grows in whole frames while the ball moves per substep, so the
    binding check is always one of: the first check, the first check of the 2nd frame,
    the first check of the last frame, or the last check.  Returns
    (ylo, yhi, F_a, y_a, F_b, y_b, ...) with those (frame, ball-top y) points."""
    g, j, x, y, vx, vy, nf, mf = e2
    dx = vx * mf; dy = vy * mf
    if so == 1:
        K = int((G.WR1 - x) / dx) + 1
    else:
        K = int((x - G.WL0) / -dx) + 1
    if K < 1:
        K = 1
    F0 = fbase + g
    YB = G.YB
    yl = y + (K - 1) * dy
    if yl <= -1.0 or yl >= YB:
        bounce = True
    else:
        bounce = False
    out = [0.0, 0.0, F0, y]
    k1 = nf - j
    kl = K - 1
    if k1 < K:
        yy = y + k1 * dy
        if bounce:
            yy = -2.0 - yy if yy <= -1.0 else (2.0 * YB - yy if yy >= YB else yy)
        out.append(F0 + 1); out.append(yy)
        ks = k1 + ((K - 1 - k1) // nf) * nf
        if ks > k1:
            yy = y + ks * dy
            if bounce:
                yy = -2.0 - yy if yy <= -1.0 else (2.0 * YB - yy if yy >= YB else yy)
            out.append(F0 + 1 + (ks - k1) // nf); out.append(yy)
        if kl > ks:
            yy = yl
            if bounce:
                yy = -2.0 - yy if yy <= -1.0 else (2.0 * YB - yy if yy >= YB else yy)
            out.append(fbase + g + (j + kl) // nf); out.append(yy)
    elif kl > 0:
        yy = yl
        if bounce:
            yy = -2.0 - yy if yy <= -1.0 else (2.0 * YB - yy if yy >= YB else yy)
        out.append(F0); out.append(yy)
    if bounce:
        if yl <= -1.0:
            ylo = -1.0; yhi = y
            for i in range(5, len(out), 2):
                if out[i] > yhi:
                    yhi = out[i]
        else:
            yhi = YB; ylo = y
            for i in range(5, len(out), 2):
                if out[i] < ylo:
                    ylo = out[i]
    elif y < yl:
        ylo = y; yhi = yl
    else:
        ylo = yl; yhi = y
    out[0] = ylo; out[1] = yhi
    return tuple(out)


def _margin(rec, O, f, dl, sp, G):
    """Clairvoyant reachability margin (px) of a shot for an opponent paddle at O now.
    > 0  : unreachable even with perfect play from now (forced winner).
    <= 0 : -(slack) the opponent has."""
    c = O + G.hc                     # ball-top y that is centred on the opponent paddle at O
    if rec[0] <= c <= rec[1]:
        return -((rec[2] - f + dl) * sp + G.hw)
    pmax = G.pmax; bh = G.bh; ph = G.ph
    best = 1e18
    n = 4 if _FIRST_ONLY else len(rec)
    i = 2
    while i < n:
        r = (rec[i] - f + dl) * sp
        yy = rec[i + 1]
        lo = O - r
        if lo < 0.0:
            lo = 0.0
        hi = O + r
        if hi > pmax:
            hi = pmax
        a = lo - yy - bh; b = yy - ph - hi
        if b > a:
            a = b
        if a < best:
            best = a
        i += 2
    return best


def _margin_all(rec, O, f, dl, sp, G):
    """Margin over every window check (side hits included)."""
    pmax = G.pmax; bh = G.bh; ph = G.ph
    best = 1e18
    n = len(rec)
    i = 2
    while i < n:
        r = (rec[i] - f + dl) * sp
        yy = rec[i + 1]
        lo = O - r
        if lo < 0.0:
            lo = 0.0
        hi = O + r
        if hi > pmax:
            hi = pmax
        a = lo - yy - bh; b = yy - ph - hi
        if b > a:
            a = b
        if a < best:
            best = a
        i += 2
    return best


def _score(rec, O, f, dl, sp, G):
    m = _margin(rec, O, f, dl, sp, G)
    if m > _SAFE and _TIEBREAK:
        return 1000.0 + _margin_all(rec, O, f, dl, sp, G) + 0.1 * m
    return m


def _budget_ok(t_fill, done):
    return done < _FILL and (done == 0 or _clock() < t_fill)


def _late(t_hard):
    return _clock() > t_hard


# --------------------------------------------------------------- incoming (our hit)
def _in_new(S, G, side, my_y, sp):
    x, y, vx, vy = S.st
    fb = [False, 0]
    e = _fly(x, y, vx, vy, 0, S.nf, side, G, S.nf, fb)
    S.ip_traj = S.traj
    S.ip_e = e
    S.ip_eb = fb[0]
    S.ip_nb = fb[1]
    S.ip_chk = None
    S.ip_f0 = S.frame
    S.ip_tab = {}
    S.ip_best = None
    S.ip_i = 0
    S.ip_todo = ()
    if e is None:
        return
    S.ip_base = my_y
    klo, khi = _krange(e[3], my_y, sp, G)
    S.ip_g = e[0]
    if S.nalt:
        # |v| within 1e-9 of an integer (a serve): the engine may use either substep count,
        # which can move the first check by one substep.  Plan a contact valid for both.
        ea = _fly(x, y, vx, vy, 0, S.nalt, side, G, S.nalt)
        if ea is not None:
            a, b = _krange(ea[3], my_y, sp, G)
            if a < klo:
                a = klo
            if b > khi:
                b = khi
            if a <= b:
                klo = a; khi = b
                if ea[0] < e[0]:
                    S.ip_g = ea[0]
    S.ip_klo = klo; S.ip_khi = khi
    if khi >= klo:
        S.ip_todo = _order(khi - klo + 1)
    S.ip_accel = (S.prev != side)
    S.ip_face = _face(e, side, G)


def _in_fill(S, G, side, sp, flo, fhi, t_fill):
    todo = S.ip_todo
    n = len(todo)
    i = S.ip_i
    if i >= n:
        return
    tab = S.ip_tab; klo = S.ip_klo; base = S.ip_base
    e = S.ip_e; face = S.ip_face; accel = S.ip_accel
    o = 1 - side
    fb = S.ip_f0
    done = 0
    while i < n and _budget_ok(t_fill, done):
        k = klo + todo[i]
        i += 1
        if k < flo or k > fhi:
            continue
        post = _post(e, face, base + k * sp, side, G, accel)
        rec = None
        if post is not None:
            e2 = _fly(post[2], post[3], post[4], post[5], post[1], post[6], o, G)
            if e2 is not None:
                rec = _summ(e2, o, G, fb + post[0])
        tab[k] = rec
        done += 1
    S.ip_i = i


def _emergency(S, G, side, my_y, sp):
    """Face hit impossible: find the earliest later window check (side hit, possibly after
    a wall bounce inside the window) that we can still reach, and go for it."""
    chk = S.ip_chk
    if chk is None:
        chk = S.ip_chk = _wchecks(S.ip_e, S.ip_eb, side, G, S.nf if G.wb == 1.0 else 0)
    f = S.frame
    ph = G.ph; bh = G.bh; pmax = G.pmax
    for (g, yk) in chk:
        mv = (S.ip_f0 + g - f + 1) * sp
        if mv <= 0:
            continue
        lo = yk - ph; hi = yk + bh             # need lo < P < hi
        a = my_y - mv
        if a < 0.0:
            a = 0.0
        b = my_y + mv
        if b > pmax:
            b = pmax
        if b > lo and a < hi:
            t = my_y
            if t <= lo:
                t = lo + 0.5
            elif t >= hi:
                t = hi - 0.5
            return t
    return None if _READY else S.ip_e[3] - G.hc


def _in_choose(S, G, side, my_y, O, sp, dl, t_hard):
    e = S.ip_e
    f = S.frame
    T = S.ip_f0 + S.ip_g - f
    mv = T + 1
    kn = (my_y - S.ip_base) / sp
    k_now = int(math.floor(kn + 0.5))
    flo = k_now - mv
    if flo < S.ip_klo:
        flo = S.ip_klo
    fhi = k_now + mv
    if fhi > S.ip_khi:
        fhi = S.ip_khi
    if flo > fhi:
        t = _emergency(S, G, side, my_y, sp)
        if t is None:
            if G.dust and S.ip_nb > 0:
                return e[3] - G.hc        # noisy bounces ahead: the ball may still come to us
            return G.ready
        return t
    defend = e[3] - G.hc               # paddle top that centres the ball
    if not _OFFENSE:
        t = defend
        lo = S.ip_base + flo * sp; hi = S.ip_base + fhi * sp
        return lo if t < lo else (hi if t > hi else t)
    _in_fill(S, G, side, sp, flo, fhi, t_hard - (_HARD - _FILL_T))
    tab = S.ip_tab
    width = fhi - flo + 1
    stride = 1 if width <= _EVAL_MAX else (width + _EVAL_MAX - 1) // _EVAL_MAX
    best_m = -1e18; best_k = None
    prevk = S.ip_best
    prev_m = None
    k = flo
    cnt = 0
    while k <= fhi:
        rec = tab.get(k)
        if rec is not None:
            m = _score(rec, O, f, dl, sp, G)
            if m > best_m:
                best_m = m; best_k = k
        k += stride
        cnt += 1
        if not (cnt & 7) and _late(t_hard):
            break
    if stride > 1 and best_k is not None and not _late(t_hard):
        for k in range(best_k - stride + 1, best_k + stride):
            if flo <= k <= fhi and k != best_k:
                rec = tab.get(k)
                if rec is not None:
                    m = _score(rec, O, f, dl, sp, G)
                    if m > best_m:
                        best_m = m; best_k = k
    if prevk is not None and flo <= prevk <= fhi and prevk != best_k:
        rec = tab.get(prevk)
        if rec is not None:
            prev_m = _score(rec, O, f, dl, sp, G)
            if prev_m >= best_m - _HYST:
                best_k = prevk; best_m = prev_m
    if best_k is None:
        lo = S.ip_base + flo * sp; hi = S.ip_base + fhi * sp
        return lo if defend < lo else (hi if defend > hi else defend)
    S.ip_best = best_k
    return S.ip_base + best_k * sp


# --------------------------------------------------------------- outgoing (recovery)
def _out_new(S, G, side, O, sp):
    x, y, vx, vy = S.st
    o = 1 - side
    eo = _fly(x, y, vx, vy, 0, S.nf, o, G, S.nf)
    S.op_traj = S.traj
    S.op_e = eo
    S.op_f0 = S.frame
    S.op_tab = {}
    S.op_i = 0
    S.op_todo = ()
    if eo is None:
        return
    S.op_base = O
    klo, khi = _krange(eo[3], O, sp, G)
    S.op_klo = klo; S.op_khi = khi
    if khi >= klo:
        S.op_todo = _order(khi - klo + 1)
    S.op_accel = (S.prev != o)
    S.op_face = _face(eo, o, G)


def _out_fill(S, G, side, sp, flo, fhi, t_fill):
    todo = S.op_todo
    n = len(todo)
    i = S.op_i
    if i >= n:
        return
    tab = S.op_tab; klo = S.op_klo; base = S.op_base
    eo = S.op_e; face = S.op_face; accel = S.op_accel
    o = 1 - side
    done = 0
    while i < n and _budget_ok(t_fill, done):
        k = klo + todo[i]
        i += 1
        if k < flo or k > fhi:
            continue
        post = _post(eo, face, base + k * sp, o, G, accel)
        rec = None
        if post is not None:
            e2 = _fly(post[2], post[3], post[4], post[5], post[1], post[6], side, G)
            if e2 is not None:
                rec = (post[0] + e2[0], e2[3])     # frame offset (from op_f0) of our check, ball y
        tab[k] = rec
        done += 1
    S.op_i = i


def _out_choose(S, G, side, my_y, O, sp, dl, t_hard):
    centre = G.ready if _READY else G.pmax / 2
    eo = S.op_e
    if eo is None or not _RECOVER:
        return centre
    f = S.frame
    To = S.op_f0 + eo[0] - f
    ro = To + dl
    ko = int(math.floor((O - S.op_base) / sp + 0.5))
    flo = ko - ro
    if flo < S.op_klo:
        flo = S.op_klo
    fhi = ko + ro
    if fhi > S.op_khi:
        fhi = S.op_khi
    if flo > fhi:
        return centre                     # opponent cannot reach: our shot wins
    _out_fill(S, G, side, sp, flo, fhi, t_hard - (_HARD - _FILL_T))
    tab = S.op_tab
    L = -1e18; U = 1e18
    ph = G.ph; bh = G.bh
    g0 = eo[0]
    width = fhi - flo + 1
    stride = 1 if width <= 2 * _EVAL_MAX else (width + 2 * _EVAL_MAX - 1) // (2 * _EVAL_MAX)
    k = flo
    found = False
    cnt = 0
    while True:
        rec = tab.get(k)
        if rec is not None:
            found = True
            slack = (rec[0] - g0) * sp
            lo = rec[1] - ph - slack
            hi = rec[1] + bh + slack
            if lo > L:
                L = lo
            if hi < U:
                U = hi
        if k == fhi:
            break
        k += stride
        if k > fhi:
            k = fhi
        cnt += 1
        if not (cnt & 15) and _late(t_hard):
            break
    if not found:
        return centre
    return (L + U) * 0.5


# ============================================================================ entry point
def _decide(paddle_frect, other_paddle_frect, ball_frect, table_size, t0):
    G = _geo(paddle_frect, other_paddle_frect, ball_frect, table_size)
    side = 0 if paddle_frect.pos[0] < other_paddle_frect.pos[0] else 1
    S = _SIDES.get(side)
    if S is None:
        S = _SIDES[side] = _Side()
    my_y = paddle_frect.pos[1]
    O = other_paddle_frect.pos[1]
    # own paddle speed estimate (from our previous command)
    lm = S.last_my
    if lm is not None and S.last_cmd is not None:
        d = my_y - lm
        if d < 0:
            d = -d
        if d > 1e-9 and 1e-9 < my_y < G.pmax - 1e-9:
            S.sp = d
    sp = S.sp
    bx, by = ball_frect.pos
    _track(S, G, side, bx, by, my_y, O)
    S.opp_prev = O
    S.frame += 1
    dl = 1 if side == 0 else 0
    t_hard = t0 + _HARD
    st = S.st
    target = None
    if st is not None:
        vx = st[2]
        toward = (vx < 0) if side == 0 else (vx > 0)
        if toward:
            if S.ip_traj != S.traj:
                _in_new(S, G, side, my_y, sp)
            else:
                # re-plan if our paddle left the planned lattice (wall clamp with a
                # non-integer speed, or a changed speed estimate)
                kn = (my_y - S.ip_base) / sp
                if abs(kn - math.floor(kn + 0.5)) > 1e-6:
                    _in_new(S, G, side, my_y, sp)
            if S.ip_e is not None:
                target = _in_choose(S, G, side, my_y, O, sp, dl, t_hard)
            else:
                target = st[1] - G.hc
        else:
            if S.op_traj != S.traj:
                _out_new(S, G, side, O, sp)
            target = _out_choose(S, G, side, my_y, O, sp, dl, t_hard)
    if target is None:
        if st is None and not (bx == G.cx0 and by == G.cy0):
            # Tracking can briefly be lost after an unexpected bounce or parameter change.
            # Follow the observed ball position until the next frame restores a velocity model.
            target = by - G.hc
        elif _READY:
            target = G.ready
        else:
            target = S.target if S.target is not None else G.pmax / 2
    S.target = target
    if target < 0.0:
        target = 0.0
    elif target > G.pmax:
        target = G.pmax
    h = sp * 0.5
    S.last_my = my_y
    if my_y < target - h:
        S.last_cmd = "down"
        return "down"
    if my_y > target + h:
        S.last_cmd = "up"
        return "up"
    S.last_cmd = None
    return None


def pong_ai(paddle_frect, other_paddle_frect, ball_frect, table_size):
    t0 = _clock()
    try:
        return _decide(paddle_frect, other_paddle_frect, ball_frect, table_size, t0)
    except Exception:
        # never crash: fall back to plain ball following
        try:
            pc = paddle_frect.pos[1] + paddle_frect.size[1] / 2
            bc = ball_frect.pos[1] + ball_frect.size[1] / 2
            if pc < bc - 1:
                return "down"
            if pc > bc + 1:
                return "up"
        except Exception:
            pass
        return None
