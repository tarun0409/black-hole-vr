"""SCIENCE-01/01: is the renderer's delayed evaluation right? (RTX 3050)

shader   the GLSL lookback and gradient (disk_delay.glsl, float32) against the float64 tracer: 60,000 rays at each film state, orders 1-3,
         half of them crowded round the critical curve
marker   the whole chain (slices, pivot, mapped lookup, domain blends, opacity) with analytic material written into the response maps: a
         stationary axisymmetric pattern, spots moving on Keplerian circles, and spots with a finite life. Truth: float64 rays evaluated at T_em,
         64 per pixel weighted by the light each receives (one ray per pixel misjudges second-order and interior pixels)
history  the procedural generator before the opening event (negative time): records, births, continuity, statistics, random access, restart
Output: renders/refinements/SCIENCE-01/01/validate/. Run: python tools/science01_validate.py shader|marker|history"""
import json
import math
import sys

import numpy as np

from science01_delay import AX, AY, CLOCK, NORMAL, OUT, ROOT, critical_angle, directions, generator_time, omega, trace, visible

PATH = OUT / "validate"


def save(name, data):
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / name).write_bytes(json.dumps(data, indent=1).encode())


def shader(side=300):
    import moderngl
    G = ROOT / "cosmic_engine/shaders"
    ctx = moderngl.create_standalone_context(require=330)
    assert "RTX 3050" in ctx.info["GL_RENDERER"], ctx.info["GL_RENDERER"]
    prog = ctx.program(vertex_shader="#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }",
                       fragment_shader="#version 330\nvec2 lens_disk_x = vec2(0.0);\nvec2 lens_disk_y = vec2(0.0);\n" + (G / "schwarzschild.glsl").read_text() + (G / "disk_delay.glsl").read_text() + """
uniform sampler2D rays;       // direction, true crossing radius
uniform float r0;
uniform int order;
uniform vec3 disk_normal;
out vec4 color;
void main() {
    vec4 ray = texelFetch(rays, ivec2(gl_FragCoord.xy), 0);
    vec3 radial = vec3(0.0, 0.0, 1.0);
    vec3 d = normalize(ray.xyz);
    vec3 transverse = cross(cross(radial, d), radial);
    float sine = length(transverse);
    vec3 tangent = transverse / sine;
    vec2 plane = vec2(dot(disk_normal, radial), dot(disk_normal, tangent));
    float crossing = mod(atan(-plane.x, plane.y), orbit_pi);
    if (crossing < 1e-5) crossing += orbit_pi;
    vec3 disk_x = normalize(cross(disk_normal, vec3(0.0, 1.0, 0.0)));
    disk_delay_set(r0, d.z, sine, infall_energy(r0, d.z), radial, tangent, crossing + float(order) * orbit_pi, ray.w, disk_x, cross(disk_normal, disk_x));
    color = vec4(disk_delay_d, disk_delay_grad, 1.0);
}
""")
    quad = ctx.vertex_array(prog, [])
    tex, target = ctx.texture((side, side), 4, dtype="f4"), ctx.texture((side, side), 4, dtype="f4")
    tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
    fbo = ctx.framebuffer(color_attachments=[target])
    rng, out = np.random.default_rng(2), {}
    for r0 in (300.0, 190.0, 60.0, 30.0, 14.0, 5.0, 3.0, 2.0, 1.25, 0.75):
        n = side * side
        d = rng.normal(size=(n, 3))
        ac = critical_angle(r0)
        al, be = ac + np.sign(rng.normal(size=n // 2)) * 10 ** rng.uniform(-5, -0.3, n // 2), rng.uniform(0, 2 * np.pi, n // 2)
        d[:n // 2] = np.stack([np.sin(al) * np.cos(be), np.sin(al) * np.sin(be), np.cos(al)], -1)
        d = (d / np.linalg.norm(d, axis=1, keepdims=True)).astype(np.float32)
        ref = trace(r0, d.astype(np.float64), kmax=3, step=0.02)
        gap = np.abs(np.arctan2(np.hypot(d[:, 0], d[:, 1]).astype(float), d[:, 2].astype(float)) - ac)
        row = {}
        for k in range(3):
            on = np.isfinite(ref["rho"][:, k])
            if on.sum() < 20:
                continue
            tex.write(np.concatenate([d, np.nan_to_num(ref["rho"][:, k], nan=10.0)[:, None]], 1).astype(np.float32).tobytes())
            tex.use(0)
            fbo.use()
            for name, v in (("rays", 0), ("r0", r0), ("order", k), ("disk_normal", tuple(NORMAL))):
                prog[name].value = v
            quad.render(moderngl.TRIANGLES, vertices=3)
            got = np.frombuffer(target.read(), np.float32).reshape(-1, 4)
            err = np.abs(got[:, 0] - ref["D"][:, k])[on]
            gerr = np.hypot(got[:, 1] - ref["gx"][:, k], got[:, 2] - ref["gy"][:, k])[on]
            phase = err * omega(ref["rho"][on, k])
            wide = gap[on] > 3e-4
            row[f"order {k + 1}"] = {"rays": int(on.sum()), "abs_D_error_M_p50_p99_max": [float(v) for v in np.percentile(err, (50, 99, 100))], "max_away_from_critical_3e-4": float(err[wide].max()) if wide.any() else None,
                                     "phase_error_rad_p99_max": [float(v) for v in np.percentile(phase, (99, 100))], "gradient_error_p99_max": [float(v) for v in np.percentile(gerr, (99, 100))]}
        out[f"{r0:g}"] = row
        print(r0, {k: (v["rays"], *(f"{x:.1e}" for x in v["abs_D_error_M_p50_p99_max"]), "phase", f"{v['phase_error_rad_p99_max'][1]:.1e}", "grad", f"{v['gradient_error_p99_max'][0]:.1e}") for k, v in row.items()}, flush=True)
    save("shader.json", out)


# ------------------------------------------------------------------ analytic material through the renderer
SPOTS = [(8.0, 0.3), (8.0, 2.4), (8.0, 4.5), (12.0, 1.0), (12.0, 3.1), (12.0, 5.2), (17.0, 0.0), (17.0, 2.0), (17.0, 4.0), (30.0, 1.5), (30.0, 3.6), (30.0, 5.7), (50.0, 0.5), (50.0, 2.6), (50.0, 4.7),
         (90.0, 1.0), (90.0, 3.1), (90.0, 5.2), (152.0, 0.2), (152.0, 2.3), (152.0, 4.4)]


def pattern(kind, r, phi, T, smooth=0.12):
    """Response (the same in all four channels) at disk radius, azimuth and PG time. Spots sit on circular orbits: centre angle p + omega T."""
    if kind == "axisymmetric":
        return 1 + 0.6 * np.cos(9 * np.log(r))
    out = np.ones(np.broadcast(r, phi, T).shape)
    for k, (R, p) in enumerate(SPOTS):
        q = (phi - p - omega(R) * T + np.pi) % (2 * np.pi) - np.pi
        a = 4.0 * np.exp(-0.5 * ((r / R - 1) / (0.45 * smooth)) ** 2 - 0.5 * (q / smooth) ** 2)
        if kind == "finite life":
            # brightness sin^2 over a life of 0.3 orbits, each generation anew
            x = (T / (0.3 * 2 * np.pi * R ** 1.5) + 0.37 * k) % 1.0
            a = a * np.sin(np.pi * x) ** 2
        out += a
    return out


def paint(flow, kind, pg_times):
    """Overwrite the four response maps with the pattern at each domain's own slice time."""
    owners = [(flow, flow.radiance)] + list(zip(flow.extra.fields, flow.extra.materials))
    for (field, material), T in zip(owners, pg_times):
        n = material.map.size[0]
        x = (((np.arange(n) + 0.5) / n - 0.5) * field.extent).astype(np.float32)
        rows = []
        for y in np.array_split(x, 16):
            r, phi = np.hypot(x[None], y[:, None]), np.arctan2(y[:, None], x[None])
            rows.append(pattern(kind, np.maximum(r, 1.0), phi, T).astype(np.float16))
        f = np.concatenate(rows)
        material.map.write(np.repeat(f[..., None], 4, -1).tobytes())
        material.map.build_mipmaps()


def pixel_truth(R, W, n=2500, sub=8):
    """Up to n pixels of each visible order: indices, orders and sub x sub rays (rho, psi, D, weight)."""
    from science01_survey import luminance_of
    H = W // 2
    order, v = visible(trace(R, directions(W, H)[0], kmax=3, step=0.02))
    rng, pick = np.random.default_rng(3), []
    for k in (0, 1):
        i = np.nonzero((order == k) & (v["rho"] > 6.5) & (v["rho"] < 195))[0]
        pick.append(rng.choice(i, min(n, len(i)), replace=False))
    pick = np.concatenate(pick)
    o = (np.arange(sub) + 0.5) / sub
    ox, oy = (q.ravel() for q in np.meshgrid(o, o))
    la, lo = (0.5 - (pick[:, None] // W + oy) / H) * np.pi, ((pick[:, None] % W + ox) / W - 0.5) * 2 * np.pi
    d = np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1).reshape(-1, 3)
    _, q = visible(trace(R, d, kmax=3, step=0.02))
    on = np.isfinite(q["rho"])
    w = np.zeros(len(on))
    w[on] = luminance_of(q["rho"][on], q["g"][on])
    shape = (len(pick), sub * sub)
    return pick, order[pick], *(np.nan_to_num(a, nan=10.0).reshape(shape) for a in (q["rho"], q["psi"], q["D"])), w.reshape(shape)


def marker():
    from journey04_state import Study
    out, W, rays = {}, 1024, {}
    L = np.array([0.2126, 0.7152, 0.0722])
    for mode in ("", "phase", "pivot"):
        with Study("crop", width=W, disk_delay=mode, shutter_degrees=0.0, spatial_samples=1, boundary_total=0, field_size=1024, disk_domain_sizes="1024,1024,1024", disk_domain_crop="", sky_gain_scale=1e-12) as s:
            r, shot = s.r, s.shot
            real = r._field
            for name, R in (("190rg", 190.0), ("30rg", 30.0), ("14rg", 14.0), ("5rg", 5.0), ("2rg", 2.0), ("1.25rg", 1.25)):
                t = s.at_radius(R)["t"]
                T = r.state(t)["proper_time"]
                if R not in rays:
                    rays[R] = pixel_truth(R, W)
                pick, o, rho, psi, D, w = rays[R]
                flat = None
                for kind in ("flat", "axisymmetric", "moving", "finite life"):
                    # the fields update as usual; the painted maps then stand in for the material at the same slice times
                    def field(disk_time, kind=kind):
                        real(disk_time)
                        r.flow.extra.update(r.flow.time)
                        r.flow.radiance.update(r.flow)
                        held = (r.flow.time, *(r.flow.extra.times or (r.flow.time,) * 3))
                        if kind == "flat":
                            for m in (r.flow.radiance, *r.flow.extra.materials):
                                m.map.write(np.ones((*m.map.size, 4), np.float16).tobytes())
                                m.map.build_mipmaps()
                        else:
                            paint(r.flow, kind, [4 * h / CLOCK for h in held])
                    r._field = field
                    r.flow.time = r.flow.extra.time = None
                    r.render(t, shot)
                    y = (r.scene_linear(0, None) @ L).ravel()
                    if kind == "flat":
                        flat = y
                        continue
                    truth = (pattern(kind, rho, psi, T - D) * w).sum(1) / w.sum(1)
                    got = y[pick] / flat[pick]
                    sd = truth.std()
                    row = {"rms_error": float(np.sqrt(((got - truth) ** 2).mean())), "pattern_sd": float(sd), "rms_over_sd": float(np.sqrt(((got - truth) ** 2).mean()) / sd),
                           "rms_over_sd_order1": float(np.sqrt(((got - truth)[o == 0] ** 2).mean()) / truth[o == 0].std()),
                           "rms_over_sd_order2": float(np.sqrt(((got - truth)[o == 1] ** 2).mean()) / truth[o == 1].std()) if (o == 1).sum() > 30 else None, "order2_pixels": int((o == 1).sum())}
                    out[f"{mode or 'global'} | {name} | {kind}"] = row
                    print(f"{mode or 'global':7} {name:7} {kind:13} rms/sd {row['rms_over_sd']:.4f}  order 1 {row['rms_over_sd_order1']:.4f}  order 2 {row['rms_over_sd_order2']} ({row['order2_pixels']})", flush=True)
            r._field = real
    save("marker.json", out)


# ------------------------------------------------------------------ the generator before the opening
def history():
    from journey04_state import Study
    out = {}
    with Study("crop", width=256, disk_delay="pivot") as s:
        f = s.r.flow
        read = lambda t: (f.update(t), f.read_split(0).copy())[1]
        x = ((np.arange(f.settings.size) + 0.5) / f.settings.size - 0.5) * f.extent
        rr = np.hypot(x[None], x[:, None])
        on = (rr > 6) & (rr < 18)
        gen = [generator_time(t) for t in (-480.0, -339.632, -120.0, -1e-3, 0.0, 1e-3, 400.0, 2449.0)]
        fields = {g: read(g) for g in gen}
        stats = {}
        for g, a in fields.items():
            m = np.maximum(a[..., 1][on], 0)
            stats[f"{g:.4f}"] = {"pg_time_M": 4 * g / CLOCK, "broad_mean_sd": [float(a[..., 0][on].mean()), float(a[..., 0][on].std())], "fine_mean_sd": [float(m.mean()), float(m.std())], "finite": bool(np.isfinite(a).all())}
            print(stats[f"{g:.4f}"], flush=True)
        out["statistics"] = stats
        a, b, c = (fields[generator_time(t)] for t in (-1e-3, 0.0, 1e-3))
        d1, d2 = b - a, c - b
        out["through_zero"] = {"max_change_before": float(np.abs(d1[on]).max()), "max_change_after": float(np.abs(d2[on]).max()), "rms_before": float(np.sqrt((d1[on] ** 2).mean())), "rms_after": float(np.sqrt((d2[on] ** 2).mean()))}
        # births and deaths continue: filament generations recorded at negative times
        gens = {}
        for t in (-339.632, -330.0, 0.0):
            f.prepare(generator_time(t))
            rec = np.frombuffer(f.records[3].read(), np.float32).reshape(-1, 4)
            live = rec[:, 0] >= 0
            gens[t] = (live, rec[:, 1].copy())
        out["generations"] = {str(t): {"live_filaments": int(v[0].sum()), "generation_range": [float(v[1][v[0]].min()), float(v[1][v[0]].max())]} for t, v in gens.items()}
        out["generations"]["slots_renewed_between_-339.6_and_-330_M"] = int((gens[-339.632][1] != gens[-330.0][1]).sum())
        # random access: the same time after other times, and with every cache dropped
        g = generator_time(-339.632)
        read(generator_time(1000.0))
        out["random_access_identical"] = bool((read(g) == fields[g]).all())
        # the pattern turns at the Keplerian rate there too (correlation of one ring between two negative times)
        def ring(a, R, n=16384):
            p = np.arange(n) / n * 2 * np.pi
            i, j = np.floor(R * np.sin(p) / f.texel + f.settings.size / 2).astype(int), np.floor(R * np.cos(p) / f.texel + f.settings.size / 2).astype(int)
            return a[i, j, 0] - a[i, j, 0].mean()
        turn = {}
        for R in (8.0, 12.0, 16.0):
            t0, dt = -339.632, 0.04 * 2 * math.pi * R ** 1.5
            u, w = ring(read(generator_time(t0)), R), ring(read(generator_time(t0 + dt)), R)
            c_ = np.fft.irfft(np.fft.rfft(w) * np.conj(np.fft.rfft(u)), len(u))
            k = int(np.argmax(c_))
            k = k - len(u) if k > len(u) / 2 else k
            turn[f"{R:g}"] = {"measured_rad": k / len(u) * 2 * math.pi, "kepler_rad": float(omega(R) * dt)}
        out["rotation_at_negative_time"] = turn
        first = fields[g]
        # opening frame: which times the four domains hold
        s.r.render(0.0, s.shot)
        linear = s.linear()
        out["opening_frame_slices"] = {"inner_generator_time": f.time, "outer_generator_times": list(f.extra.times), "pg_times": [4 * v / CLOCK for v in (f.time, *f.extra.times)]}
        s.render(s.at_radius(14.0)["t"])
        s.r.render(0.0, s.shot)
        out["opening_frame_random_access_identical"] = bool((s.linear() == linear).all())
    with Study("crop", width=256, disk_delay="pivot") as s:
        s.r.flow.update(g)
        out["restart_field_identical"] = bool((s.r.flow.read_split(0) == first).all())
        s.r.render(0.0, s.shot)
        out["restart_frame_identical"] = bool((s.linear() == linear).all())
    print({k: v for k, v in out.items() if k != "statistics"})
    save("history.json", out)


if __name__ == "__main__":
    {"shader": shader, "marker": marker, "history": history}[sys.argv[1]]()
