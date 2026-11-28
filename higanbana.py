import math
import time
import tkinter as tk
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk

W, H = 960, 756
CW, CH = 6, 12
COLS, ROWS = W // CW, H // CH
DURATION = 11.0
SCALE = 420.0

MESSAGE = "higanbana "
RAMP = " .,:;+*xo%#@"
GLITCH = "01><{}[]#$%&*+?%!A@X2"

KIND_STEM = 1
KIND_PETAL = 2
KIND_FILAMENT = 3
KIND_ANTHER = 4


def ss(a, b, x):
    k = np.clip((x - a) / (b - a), 0.0, 1.0)
    return k * k * (3.0 - 2.0 * k)


def norm3(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)


def build_atlas():
    font = None
    for path in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/courbd.ttf",
    ):
        try:
            font = ImageFont.truetype(path, 11)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    atlas = np.zeros((128, CH, CW), dtype=np.uint16)
    for code in range(32, 127):
        img = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(img).text((0, 1), chr(code), fill=255, font=font)
        atlas[code] = np.asarray(img, dtype=np.uint16)
    return atlas


ATLAS_U16 = build_atlas()
RAMP_CODES = np.array([ord(c) for c in RAMP], dtype=np.int32)
GLITCH_CODES = np.array([ord(c) for c in GLITCH], dtype=np.int32)
MSG_CODES = np.array(
    [[ord(MESSAGE[(r * COLS + c) % len(MESSAGE)]) for c in range(COLS)] for r in range(ROWS)],
    dtype=np.int32,
)
RNG = np.random.default_rng(11)
SETTLE = 0.14 + RNG.random((ROWS, COLS), dtype=np.float32) * 0.38
LIGHT_DIR = norm3(np.array([-0.42, 0.58, -0.70], dtype=np.float32))

# Subtle dark-crimson lower backdrop matching the uploaded Red Spider Lily photo
Y_NORM = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
X_NORM = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
BG_GLOW = np.zeros((H, W, 3), dtype=np.float32)
HORIZON = np.exp(-((Y_NORM - 0.76) ** 2) / 0.09) * (1.0 - 0.25 * (X_NORM**2))
BG_GLOW[:, :, 0] = 38.0 * HORIZON
BG_GLOW[:, :, 1] = 3.0 * HORIZON
BG_GLOW[:, :, 2] = 6.0 * HORIZON


def make_cluster(seed, center, stem_base, scale, tilt_z, bloom_start, n_petals, n_fils, u_n, v_n, f_n):
    rng = np.random.default_rng(seed)
    center = np.array(center, dtype=np.float32)
    stem_base = np.array(stem_base, dtype=np.float32)
    cz, sz = math.cos(tilt_z), math.sin(tilt_z)
    rot_z = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    up_axis = np.array([0.0, 1.0, 0.0], dtype=np.float32) @ rot_z.T

    # Distinct S-curved, wavy crimson Higanbana flame ribbons with dark gaps between petals
    p_orig, p_rad, p_lat, p_curl_dir, p_sweep, p_len, p_wid, p_wave_ph = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    for i in range(n_petals):
        layer = i % 3  # 0: front star, 1: wide side/lower curls, 2: tall upper flame crown
        base_ang = (i / n_petals) * math.tau + rng.uniform(-0.10, 0.10)
        if layer == 2:
            base_ang = math.pi * 0.5 + math.sin(base_ang) * 1.08
        z_comp = (-0.54 if layer == 0 else (-0.12 if layer == 1 else 0.34)) + rng.uniform(-0.10, 0.10)
        r_dir = norm3(np.array([math.cos(base_ang), math.sin(base_ang), z_comp], dtype=np.float32))
        r_dir = r_dir @ rot_z.T

        twist = rng.uniform(-0.32, 0.32)
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        l_dir = norm3(np.cross(r_dir, ref) + twist * up_axis)
        c_dir = norm3(np.cross(l_dir, r_dir))
        if c_dir[2] < 0.0:
            c_dir = -c_dir

        # In-plane S-hook direction (curves side petals downward & upper petals like dancing flames)
        s_sign = -1.0 if math.cos(base_ang) >= 0.0 else 1.0
        sweep_dir = norm3(np.array([0.25 * s_sign, -0.85, 0.25], dtype=np.float32) @ rot_z.T)

        off = r_dir * (0.14 * scale) + np.array([0.0, 0.06 * scale * (layer - 0.5), 0.0], dtype=np.float32)
        p_orig.append(center + off)
        p_rad.append(r_dir)
        p_lat.append(l_dir)
        p_curl_dir.append(c_dir)
        p_sweep.append(sweep_dir * rng.uniform(0.28, 0.52))
        p_len.append(scale * rng.uniform(1.62, 2.15))
        p_wid.append(scale * rng.uniform(0.145, 0.195))
        p_wave_ph.append(rng.uniform(0.0, math.tau))

    # Extra-long, graceful J-curved Higanbana stamens fanning symmetrically left, top & right
    f_orig, f_phi, f_dz, f_len, f_rise, f_phase = [], [], [], [], [], []
    for k in range(n_fils):
        frac = (k + 0.5) / n_fils
        phi = math.radians(-22.0 + 224.0 * frac) + rng.uniform(-0.05, 0.05) + 0.45 * tilt_z
        f_orig.append(center + rng.uniform(-0.09, 0.09, size=3).astype(np.float32) * scale)
        f_phi.append(phi)
        f_dz.append(rng.uniform(-0.40, 0.36))
        side_boost = 1.0 + 0.28 * abs(math.cos(phi))
        f_len.append(scale * rng.uniform(2.35, 3.05) * side_boost)
        f_rise.append(scale * rng.uniform(1.35, 1.92))
        f_phase.append(rng.uniform(0.0, math.tau))

    # Smooth curved olive-green stem grounded below bottom of screen
    s_u = np.linspace(0.0, 1.0, max(38, int(96 * scale)), dtype=np.float32)
    s_ring = np.linspace(0.0, math.tau, 7, endpoint=False, dtype=np.float32)
    mid = 0.5 * (stem_base + center) + np.array([-0.16 * scale, 0.15 * scale, 0.0], dtype=np.float32)
    spine = (
        ((1.0 - s_u) ** 2)[:, None] * stem_base[None, :]
        + (2.0 * (1.0 - s_u) * s_u)[:, None] * mid[None, :]
        + (s_u**2)[:, None] * center[None, :]
    )
    stem_rad = scale * (0.085 * (1.0 - 0.32 * s_u))

    return {
        "center": center,
        "up_axis": up_axis.astype(np.float32),
        "scale": scale,
        "bloom_start": bloom_start,
        "p_orig": np.stack(p_orig, dtype=np.float32),
        "p_rad": np.stack(p_rad, dtype=np.float32),
        "p_lat": np.stack(p_lat, dtype=np.float32),
        "p_curl": np.stack(p_curl_dir, dtype=np.float32),
        "p_sweep": np.stack(p_sweep, dtype=np.float32),
        "p_len": np.array(p_len, dtype=np.float32),
        "p_wid": np.array(p_wid, dtype=np.float32),
        "p_wave_ph": np.array(p_wave_ph, dtype=np.float32),
        "u": np.linspace(0.0, 1.0, u_n, dtype=np.float32),
        "v": np.linspace(-1.0, 1.0, v_n, dtype=np.float32),
        "f_orig": np.stack(f_orig, dtype=np.float32),
        "f_phi": np.array(f_phi, dtype=np.float32),
        "f_dz": np.array(f_dz, dtype=np.float32),
        "f_len": np.array(f_len, dtype=np.float32),
        "f_rise": np.array(f_rise, dtype=np.float32),
        "f_phase": np.array(f_phase, dtype=np.float32),
        "f_s": np.linspace(0.0, 1.0, f_n, dtype=np.float32),
        "stem_u": s_u,
        "stem_ring": s_ring,
        "stem_spine": spine.astype(np.float32),
        "stem_rad": stem_rad.astype(np.float32),
    }


CLUSTERS = [
    # 1. Main Hero Spider Lily (dense sampling so close-up zoom stays lush & solid)
    make_cluster(
        seed=101,
        center=(-0.20, 0.26, 0.0),
        stem_base=(0.95, -5.80, 0.12),
        scale=1.16,
        tilt_z=0.16,
        bloom_start=1.25,
        n_petals=16,
        n_fils=28,
        u_n=48,
        v_n=10,
        f_n=72,
    ),
    # 2. Foreground-Right Large Spider Lily
    make_cluster(
        seed=202,
        center=(3.35, -1.42, -0.36),
        stem_base=(2.32, -5.60, -0.28),
        scale=0.82,
        tilt_z=-0.15,
        bloom_start=2.45,
        n_petals=14,
        n_fils=19,
        u_n=28,
        v_n=7,
        f_n=50,
    ),
    # 3. Left Midground Spider Lily
    make_cluster(
        seed=303,
        center=(-4.35, -1.88, 0.65),
        stem_base=(-4.68, -6.20, 0.65),
        scale=0.52,
        tilt_z=0.07,
        bloom_start=2.95,
        n_petals=12,
        n_fils=13,
        u_n=20,
        v_n=5,
        f_n=36,
    ),
    # 4a. Bottom-Center Spider Lily (left twin)
    make_cluster(
        seed=404,
        center=(-0.62, -2.74, 0.85),
        stem_base=(-0.10, -6.30, 0.85),
        scale=0.45,
        tilt_z=0.12,
        bloom_start=3.25,
        n_petals=11,
        n_fils=12,
        u_n=18,
        v_n=5,
        f_n=32,
    ),
    # 4b. Bottom-Center Spider Lily (right twin)
    make_cluster(
        seed=505,
        center=(0.68, -3.02, 1.12),
        stem_base=(0.56, -6.50, 1.12),
        scale=0.35,
        tilt_z=-0.10,
        bloom_start=3.50,
        n_petals=10,
        n_fils=10,
        u_n=16,
        v_n=4,
        f_n=28,
    ),
    # 5. Bottom-Left Small Spider Lily
    make_cluster(
        seed=606,
        center=(-2.82, -3.48, 0.92),
        stem_base=(-2.88, -6.40, 0.92),
        scale=0.33,
        tilt_z=0.04,
        bloom_start=3.70,
        n_petals=10,
        n_fils=10,
        u_n=16,
        v_n=4,
        f_n=28,
    ),
]


def sample_cluster(cl, t):
    bs = cl["bloom_start"]
    stem_start = 0.05 if bs < 1.5 else bs - 0.85
    stem_prog = float(ss(stem_start, stem_start + 1.0, t))
    if stem_prog <= 0.001:
        return None

    bloom = float(ss(bs, bs + 2.25, t))
    bud_vis = float(ss(stem_start + 0.42, stem_start + 0.98, t))
    sc = cl["scale"]
    wind = math.sin(t * 1.6 + cl["center"][0] * 0.45) * 0.065 * sc * (0.25 + 0.75 * bloom)

    pts_l, col_l, lum_l, kind_l, aux_l = [], [], [], [], []

    # 1. Shaded olive-green stem
    su = cl["stem_u"]
    mask_s = su <= stem_prog
    if np.any(mask_s):
        spine = cl["stem_spine"][mask_s].copy()
        spine[:, 0] += wind * (su[mask_s] ** 1.6)
        rad = cl["stem_rad"][mask_s]
        ring = cl["stem_ring"]
        ca, sa = np.cos(ring)[None, :], np.sin(ring)[None, :]
        sx = spine[:, 0:1] + rad[:, None] * ca
        sy = np.broadcast_to(spine[:, 1:2], sx.shape)
        sz = spine[:, 2:3] + rad[:, None] * sa
        s_pts = np.stack([sx, sy, sz], axis=-1).reshape(-1, 3)

        lit = np.broadcast_to(np.clip(0.52 - 0.48 * ca - 0.22 * sa, 0.08, 1.0), sx.shape).reshape(-1)
        s_col = np.stack(
            [24.0 + 135.0 * (lit**1.3), 42.0 + 145.0 * (lit**1.1), 10.0 + 42.0 * (lit**1.5)],
            axis=-1,
        )
        pts_l.append(s_pts)
        col_l.append(s_col.astype(np.float32))
        lum_l.append((0.18 + 0.70 * lit).astype(np.float32))
        kind_l.append(np.full(len(s_pts), KIND_STEM, dtype=np.int32))
        aux_l.append(np.full(len(s_pts), ord("|"), dtype=np.int32))

    if bud_vis <= 0.01:
        return pts_l, col_l, lum_l, kind_l, aux_l

    sway = np.array([wind, 0.0, 0.0], dtype=np.float32)

    # 2. S-curved wavy crimson Higanbana ribbon petals
    u = cl["u"][None, :]
    v = cl["v"]
    plen = cl["p_len"][:, None] * (0.42 + 0.58 * bud_vis)

    bud_up = plen * (0.85 * u)
    bud_out = plen * (0.22 * np.sin(math.pi * u))

    open_out = plen * (0.95 * np.sin(0.76 * math.pi * u))
    open_curl = plen * (-0.24 * np.sin(math.pi * u) + 0.58 * (u**2.15))
    s_hook = plen * (bloom * (u**1.95))

    flutter = 0.045 * sc * bloom * np.sin(t * 2.1 + cl["p_wave_ph"][:, None]) * (u**1.5)
    wave = 0.085 * sc * bloom * np.sin(4.4 * math.pi * u + cl["p_wave_ph"][:, None]) + flutter

    center_line = (
        cl["p_orig"][:, None, :]
        + sway[None, None, :]
        + ((1.0 - bloom) * bud_up)[:, :, None] * cl["up_axis"][None, None, :]
        + ((1.0 - bloom) * bud_out + bloom * open_out)[:, :, None] * cl["p_rad"][:, None, :]
        + (bloom * open_curl + wave)[:, :, None] * cl["p_curl"][:, None, :]
        + s_hook[:, :, None] * cl["p_sweep"][:, None, :]
    )

    wid_prof = np.sin(math.pi * (cl["u"] ** 0.78)) * (0.44 + 0.56 * bloom)
    half_w = cl["p_wid"][:, None] * wid_prof[None, :]
    lat_wiggle = (0.045 * sc * bloom * np.cos(3.6 * math.pi * u + cl["p_wave_ph"][:, None]))[:, :, None]

    cup = (0.042 * sc * (v**2))[None, None, :, None] * cl["p_curl"][:, None, None, :]
    p_pts = (
        center_line[:, :, None, :]
        + ((half_w[:, :, None] * v[None, None, :])[:, :, :, None] + lat_wiggle[:, :, None, :])
        * cl["p_lat"][:, None, None, :]
        + cup
    )

    tang = np.empty_like(center_line)
    tang[:, :-1, :] = center_line[:, 1:, :] - center_line[:, :-1, :]
    tang[:, -1, :] = tang[:, -2, :]
    base_nrm = norm3(np.cross(tang, cl["p_lat"][:, None, :]))
    base_nrm = base_nrm * np.where(base_nrm[:, :, 2:3] > 0.0, -1.0, 1.0).astype(np.float32)

    nrm = norm3(base_nrm[:, :, None, :] + 0.68 * v[None, None, :, None] * cl["p_lat"][:, None, None, :])
    ndotl = np.sum(nrm * LIGHT_DIR[None, None, None, :], axis=-1)
    diff = 0.36 + 0.64 * np.clip(ndotl * 0.5 + 0.5, 0.0, 1.0)

    edge_f = np.abs(v)[None, None, :]
    rim = (edge_f**2.3) * (0.35 + 0.65 * diff) * (0.25 + 0.75 * bloom)
    vein = np.exp(-((edge_f / 0.20) ** 2)) * 0.34
    tip_shade = 1.0 - 0.16 * (u[:, :, None] ** 2.2)

    pr = np.clip((118.0 + 134.0 * diff - 50.0 * vein) * tip_shade + 92.0 * rim, 32.0, 255.0)
    pg = np.clip((5.0 + 18.0 * (diff**1.8) - 4.0 * vein) + 154.0 * (rim**1.35), 2.0, 224.0)
    pb = np.clip((12.0 + 22.0 * (diff**1.6) - 5.0 * vein) + 142.0 * (rim**1.40), 4.0, 210.0)
    plum = np.clip(0.22 + 0.60 * diff + 0.35 * rim - 0.14 * vein, 0.08, 1.0)

    p_pts_f = p_pts.reshape(-1, 3)
    pts_l.append(p_pts_f)
    col_l.append((np.stack([pr, pg, pb], axis=-1).reshape(-1, 3) * bud_vis).astype(np.float32))
    lum_l.append((plum.reshape(-1) * bud_vis).astype(np.float32))
    kind_l.append(np.full(len(p_pts_f), KIND_PETAL, dtype=np.int32))
    aux_l.append(np.zeros(len(p_pts_f), dtype=np.int32))

    # 3. Long sweeping parabolic J-stamens + golden pollen anthers
    fil_grow = float(ss(0.12, 0.96, bloom))
    if fil_grow > 0.02:
        fs = cl["f_s"][None, :]
        flen = cl["f_len"][:, None] * fil_grow
        phi = cl["f_phi"][:, None]
        cphi, sphi = np.cos(phi), np.sin(phi)

        f_sway = 0.05 * sc * np.sin(t * 2.1 + cl["f_phase"][:, None] - fs * 2.4) * (fs**1.8)

        fx = cl["f_orig"][:, 0:1] + sway[0] + flen * (fs - 0.18 * (fs**3.0)) * cphi + f_sway
        fy = (
            cl["f_orig"][:, 1:2]
            + sway[1]
            + flen * fs * (0.34 * sphi - 0.15)
            + cl["f_rise"][:, None] * (fil_grow**1.15) * (fs**2.30)
        )
        fz = cl["f_orig"][:, 2:3] + sway[2] + flen * (fs * cl["f_dz"][:, None] - 0.12 * (fs**2.0))
        f_pts = np.stack([fx, fy, fz], axis=-1)

        dx = np.empty_like(fx)
        dy = np.empty_like(fy)
        dx[:, :-1] = fx[:, 1:] - fx[:, :-1]
        dx[:, -1] = dx[:, -2]
        dy[:, :-1] = fy[:, 1:] - fy[:, :-1]
        dy[:, -1] = dy[:, -2]

        ang = np.abs(np.arctan2(dy, dx))
        same = (dx * dy) >= 0.0
        f_ch = np.full(fx.shape, ord("-"), dtype=np.int32)
        vert = (ang > 1.20) & (ang < 1.94)
        diag = ((ang >= 0.34) & (ang <= 1.20)) | ((ang >= 1.94) & (ang <= 2.80))
        f_ch[vert] = ord("|")
        f_ch[diag & same] = ord("/")
        f_ch[diag & (~same)] = ord("\\")

        s_val = np.broadcast_to(fs, fx.shape)
        fr = 155.0 + 96.0 * (s_val**0.85)
        fg = 14.0 + 68.0 * (s_val**2.3)
        fb = 22.0 + 26.0 * (s_val**1.9)
        flum = 0.48 + 0.46 * s_val

        shaft_pts = f_pts[:, :-1, :].reshape(-1, 3)
        pts_l.append(shaft_pts)
        col_l.append(np.stack([fr[:, :-1], fg[:, :-1], fb[:, :-1]], axis=-1).reshape(-1, 3).astype(np.float32))
        lum_l.append(flum[:, :-1].reshape(-1).astype(np.float32))
        kind_l.append(np.full(len(shaft_pts), KIND_FILAMENT, dtype=np.int32))
        aux_l.append(f_ch[:, :-1].reshape(-1))

        tip = f_pts[:, -1, :]
        tip_dir = norm3(f_pts[:, -1, :] - f_pts[:, -2, :])
        offs = (-0.032 * sc, 0.032 * sc) if sc > 0.7 else (0.0,)
        for oi, off in enumerate(offs):
            a_pts = tip + off * tip_dir
            na = len(a_pts)
            a_col = np.tile(np.array([[255.0, 218.0, 84.0]], dtype=np.float32), (na, 1))
            pts_l.append(a_pts.astype(np.float32))
            col_l.append(a_col)
            lum_l.append(np.ones(na, dtype=np.float32))
            kind_l.append(np.full(na, KIND_ANTHER, dtype=np.int32))
            aux_l.append(np.full(na, ord("*") if oi == 0 else ord("o"), dtype=np.int32))

    return pts_l, col_l, lum_l, kind_l, aux_l


def compute_edges(depth_g, filled, kind_g):
    d = np.where(filled, depth_g, 50.0)
    gx = np.zeros_like(d)
    gy = np.zeros_like(d)
    gx[:, 1:-1] = d[:, 2:] - d[:, :-2]
    gy[1:-1, :] = d[2:, :] - d[:-2, :]
    mag = np.hypot(gx, gy)

    edge = filled & (kind_g == KIND_PETAL) & (mag > 0.38)
    tang = (np.arctan2(gy, gx) + math.pi * 0.5) % math.pi
    ech = np.full(d.shape, ord("-"), dtype=np.int32)
    ech[(tang >= 1.18) & (tang <= 1.96)] = ord("|")
    ech[(tang >= 0.38) & (tang < 1.18)] = ord("/")
    ech[(tang > 1.96) & (tang <= 2.76)] = ord("\\")
    return edge, ech


class HiganbanaRenderer:
    def __init__(self):
        self.first_on = np.full((ROWS, COLS), np.nan, dtype=np.float32)
        self.fg_buf = np.zeros((ROWS, CH, COLS, CW, 3), dtype=np.uint8)
        self.prev_t = -1.0

    def render_frame(self, t):
        t = float(t % DURATION)
        if t < self.prev_t:
            self.first_on.fill(np.nan)
        self.prev_t = t

        pts_all, col_all, lum_all, kind_all, aux_all = [], [], [], [], []
        for cl in CLUSTERS:
            out = sample_cluster(cl, t)
            if out is not None and out[0]:
                pts_all.extend(out[0])
                col_all.extend(out[1])
                lum_all.extend(out[2])
                kind_all.extend(out[3])
                aux_all.extend(out[4])

        fade = float(ss(0.0, 0.50, t)) * (1.0 - float(ss(DURATION - 0.70, DURATION, t)))
        bg_amt = fade * float(ss(2.0, 4.5, t)) * (1.0 - 0.75 * float(ss(8.2, 10.2, t)))
        bg_u16 = (BG_GLOW * bg_amt).astype(np.uint16)

        if not pts_all:
            return np.minimum(bg_u16, 255).astype(np.uint8)

        pts = np.concatenate(pts_all, axis=0)
        cols = np.concatenate(col_all, axis=0)
        lums = np.concatenate(lum_all, axis=0)
        kinds = np.concatenate(kind_all, axis=0)
        aux = np.concatenate(aux_all, axis=0)

        fly = float(ss(8.0, 10.6, t))
        calm = 1.0 - fly
        yaw = (1.0 - float(ss(0.0, 3.6, t))) * 0.82 + math.sin(t * 0.85) * 0.08 * calm
        pitch = 0.05 * math.cos(t * 0.70) * calm

        cam_z = 5.45 - 4.35 * (fly**1.18)
        cam_x = -0.20 * fly
        cam_y = 0.28 * fly

        piv = np.array([-0.20, 0.24, 0.0], dtype=np.float32)
        rel = pts - piv[None, :]
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)

        rx = rel[:, 0] * cy + rel[:, 2] * sy
        rz = -rel[:, 0] * sy + rel[:, 2] * cy
        ry = rel[:, 1] * cp - rz * sp
        rz2 = rel[:, 1] * sp + rz * cp

        wx = rx + piv[0] - cam_x
        wy = ry + piv[1] - cam_y
        wz = rz2 + piv[2] + cam_z

        valid = wz > 0.22
        if not np.any(valid):
            return np.minimum(bg_u16, 255).astype(np.uint8)

        wx, wy, wz = wx[valid], wy[valid], wz[valid]
        cols, lums, kinds, aux = cols[valid], lums[valid], kinds[valid], aux[valid]

        inv_z = SCALE / wz
        cc = ((W * 0.50 + wx * inv_z) // CW).astype(np.int32)
        rr = ((H * 0.49 - wy * inv_z) // CH).astype(np.int32)

        in_b = (cc >= 0) & (cc < COLS) & (rr >= 0) & (rr < ROWS)
        if not np.any(in_b):
            return np.minimum(bg_u16, 255).astype(np.uint8)

        cc, rr, wz = cc[in_b], rr[in_b], wz[in_b]
        cols, lums, kinds, aux = cols[in_b], lums[in_b], kinds[in_b], aux[in_b]

        z_sort = wz - np.where(kinds == KIND_ANTHER, 0.12, 0.0)
        flat = rr * COLS + cc
        key = flat.astype(np.int64) * 1_000_000 + np.clip((z_sort * 40_000.0).astype(np.int64), 0, 999_999)
        order = np.argsort(key, kind="quicksort")
        flat_s = flat[order]
        first = np.empty(len(order), dtype=bool)
        first[0] = True
        first[1:] = flat_s[1:] != flat_s[:-1]
        win = order[first]

        lum_g = np.zeros((ROWS, COLS), dtype=np.float32)
        col_g = np.zeros((ROWS, COLS, 3), dtype=np.float32)
        dep_g = np.full((ROWS, COLS), 50.0, dtype=np.float32)
        kind_g = np.zeros((ROWS, COLS), dtype=np.int32)
        aux_g = np.zeros((ROWS, COLS), dtype=np.int32)

        wr, wc = rr[win], cc[win]
        lum_g[wr, wc] = lums[win]
        col_g[wr, wc] = cols[win]
        dep_g[wr, wc] = wz[win]
        kind_g[wr, wc] = kinds[win]
        aux_g[wr, wc] = aux[win]

        filled = lum_g > 0.03
        char_g = RAMP_CODES[np.clip((lum_g * (len(RAMP) - 1)).astype(np.int32), 0, len(RAMP) - 1)]

        petal_msg = (kind_g == KIND_PETAL) & (lum_g > 0.30) & (MSG_CODES != ord(" "))
        char_g = np.where(petal_msg, MSG_CODES, char_g)

        edge, ech = compute_edges(dep_g, filled, kind_g)
        char_g = np.where(edge, ech, char_g)
        col_g[edge] = np.clip(col_g[edge] * 1.16 + np.array([38.0, 32.0, 30.0]), 0.0, 255.0)

        char_g = np.where((kind_g == KIND_FILAMENT) | (kind_g == KIND_ANTHER), aux_g, char_g)

        if t < 5.4:
            newly_on = filled & np.isnan(self.first_on)
            self.first_on[newly_on] = t
            self.first_on[~filled] = np.nan
            age = t - self.first_on
            glitching = filled & (age >= 0.0) & (age < SETTLE)
            if np.any(glitching):
                g_pick = GLITCH_CODES[RNG.integers(0, len(GLITCH_CODES), size=(ROWS, COLS))]
                char_g = np.where(glitching, g_pick, char_g)
                col_g[glitching] = np.clip(
                    col_g[glitching] * 0.75 + np.array([95.0, 48.0, 35.0]), 0.0, 255.0
                )

        # Zero-copy sparse glyph write (only active cells are rasterized)
        self.fg_buf.fill(0)
        nz_r, nz_c = np.nonzero(filled)
        if len(nz_r) > 0:
            c_codes = np.clip(char_g[nz_r, nz_c], 0, 127)
            c_rgb = np.clip(col_g[nz_r, nz_c] * fade, 0.0, 255.0).astype(np.uint16)
            tiles = ((ATLAS_U16[c_codes, :, :, None] * c_rgb[:, None, None, :]) >> 8).astype(np.uint8)
            self.fg_buf[nz_r, :, nz_c, :, :] = tiles

        fg_img = self.fg_buf.reshape(H, W, 3)

        # Multi-pass additive smoothscale neon bloom in fast uint16 math
        pil_base = Image.fromarray(fg_img)
        g1 = np.asarray(
            pil_base.resize((W // 5, H // 5), Image.Resampling.BILINEAR).resize(
                (W, H), Image.Resampling.BILINEAR
            ),
            dtype=np.uint16,
        )
        g2 = np.asarray(
            pil_base.resize((W // 11, H // 11), Image.Resampling.BILINEAR).resize(
                (W, H), Image.Resampling.BILINEAR
            ),
            dtype=np.uint16,
        )
        acc = fg_img.astype(np.uint16) + bg_u16 + ((g1 * 165 + g2 * 128) >> 8)
        return np.minimum(acc, 255).astype(np.uint8)


def main():
    root = tk.Tk()
    root.title("higanbana.py")
    root.configure(bg="black")
    root.resizable(False, False)

    canvas = tk.Canvas(root, width=W, height=H, bg="black", highlightthickness=0)
    canvas.pack()

    renderer = HiganbanaRenderer()
    t0 = time.perf_counter()
    state = {"photo": None}

    def tick():
        t = time.perf_counter() - t0
        rgb = renderer.render_frame(t)
        state["photo"] = ImageTk.PhotoImage(Image.fromarray(rgb))
        canvas.delete("all")
        canvas.create_image(0, 0, image=state["photo"], anchor="nw")
        root.after(15, tick)

    root.bind("<Escape>", lambda _e: root.destroy())
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()
