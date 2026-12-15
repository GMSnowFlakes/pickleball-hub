"""Pickleball Hub hall renders (Blender bpy, Cycles). Everything procedural, made for this project.

Units: metres. Court 1 (the rally court) is centred on the origin, net along x at y=0.
Usage:
  python court.py seq START END OUTDIR [W H SAMPLES]    story frames 0-299 (PNG), shots 0-199, tour 200-299
  python court.py intro OUTDIR [W H SAMPLES]            12 frames: frame 0 with the floodlight banks coming on
  python court.py still NAME OUTDIR [W H SAMPLES]        community/fallback stills (see STILLS)
  python court.py meta OUT.json                          camera projections of the ball and the tour pins
Env: PHONE=1 renders the portrait framing (sensor fits the height). PREVIEW=1 cuts samples.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, Euler

PHONE = os.environ.get('PHONE') == '1'
R = 0.037                      # ball radius (74 mm)
CW, CL = 6.096, 13.411         # court 20 x 44 ft
KIT = 2.134                    # kitchen depth (7 ft)
GAPX, GAPY = 3.3, 4.6          # space between courts
COURTS = [((i - 1) * (CW + GAPX), j * (CL + GAPY)) for j in (0, 1) for i in range(4)]
CEIL = 10.0

# ------------------------------------------------------------------ colours (linear)
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)

COURT_BLUE = srgb('#1f4f9a'); SURROUND = srgb('#1d5e4a'); LINE = srgb('#f2f1ea')
BALL = srgb('#dcf23c'); CORAL = srgb('#ff5b3a'); NIGHT = srgb('#0b0f14')

# ------------------------------------------------------------------ easing and the rally path
def clamp(v, a=0.0, b=1.0): return min(b, max(a, v))
def seg(f, a, b): return clamp((f - a) / (b - a))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def eio(t): t = clamp(t); return 4 * t * t * t if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def lerp(a, b, t): return a + (b - a) * t
def vlerp(a, b, t): return Vector(a).lerp(Vector(b), t)

B0 = (0.76, -6.95, 0.80)
H2 = (-2.0, 6.8, 0.78)
H4 = (1.4, -5.4, 0.70)
H6 = (-0.7, 6.2, 0.45)
L1 = (-1.55, 4.7, R); L3 = (1.3, -4.4, R); L5 = (-0.6, 5.0, R); L7 = (0.4, -1.1, R)
REST = (0.5, -0.55, R)
# (frame from, frame to, start, end, extra height at the middle of the arc)
ARCS = [(12, 58, B0, L1, 2.4), (58, 82, L1, H2, 0.9), (82, 112, H2, L3, 1.6), (112, 124, L3, H4, 0.35),
        (124, 140, H4, L5, 0.65), (140, 152, L5, H6, 0.3), (152, 185, H6, L7, 2.0),
        (185, 193, L7, (0.45, -0.78, R), 0.18), (193, 199, (0.45, -0.78, R), REST, 0.025)]
BOUNCES = [58, 112, 140, 185]
DRIVE = (124, 140)


def ball_at(f):
    if f <= ARCS[0][0]:
        return Vector(B0) + Vector((0, 0, 0.012 * math.sin(f * 0.5)))
    for a, b, p, q, h in ARCS:
        if f <= b:
            t = (f - a) / (b - a)
            v = vlerp(p, q, t); v.z += h * 4 * t * (1 - t)
            return v
    return Vector(REST)


def smooth_ball(f, k=7):
    acc = Vector((0, 0, 0)); ws = 0
    for i in range(-k, k + 1):
        w = 1 - abs(i) / (k + 1); acc += ball_at(clamp(f + i + 2, 0, 199)) * w; ws += w
    return acc / ws

# camera ---------------------------------------------------------------
HERO_C = Vector((1.72, -7.92, 0.98)); HERO_T = Vector((0.86, -6.98, 0.76))
TOUR = [  # frame, position, look-at
    (200, None, None),
    (232, Vector((4.7, -15.0, 21.0)), Vector((4.7, 7.5, 0.0))),
    (252, Vector((-10.5, -14.0, 9.5)), Vector((-19.5, -4.5, 0.5))),
    (266, Vector((-10.5, 1.0, 9.0)), Vector((-19.5, 9.0, 0.5))),
    (280, Vector((-10.0, 12.5, 7.0)), Vector((-20.0, 21.5, 1.0))),
    (299, Vector((-6.0, 17.5, 4.2)), Vector((-9.0, 40.0, 1.2))),
]


def follow_cam(f):
    sm = smooth_ball(f, 4); b = ball_at(f); sy = (ball_at(f - 0.6) + b + ball_at(f + 0.6)) / 3
    t = b * 0.85 + sm * 0.15
    c = Vector((0.8 * sm.x + 0.24, sy.y - 1.38, sm.z + 0.3))
    if f > 186:   # the dink lands in the kitchen: start drifting up and back for the tour
        u = ease(seg(f, 186, 200)); c = c.lerp(Vector((c.x + 0.5, c.y - 1.6, c.z + 1.4)), u)
    return c, t


def cam_at(f):
    if f < 200:
        c, t = follow_cam(max(f, 12))
        if f < 26:
            c = HERO_C.lerp(c, eio(seg(f, 6, 26)))
            t = HERO_T.lerp(ball_at(f), eio(seg(f, 8, 15))) if f < 15 else ball_at(f).lerp(t, ease(seg(f, 15, 26)))
        return c, t
    pts = [(fr, p, q) for fr, p, q in TOUR]
    c0, t0 = follow_cam(199.9)
    pts[0] = (200, c0, t0)
    for i in range(len(pts) - 1):
        fa, pa, ta = pts[i]; fb, pb, tb = pts[i + 1]
        if f <= fb:
            u = eio(seg(f, fa, fb))
            # catmull-rom through neighbours, so the glide doesn't stop at every keyframe
            p0 = pts[max(0, i - 1)][1]; p3 = pts[min(len(pts) - 1, i + 2)][1]
            q0 = pts[max(0, i - 1)][2]; q3 = pts[min(len(pts) - 1, i + 2)][2]
            return cr(p0, pa, pb, p3, u), cr(q0, ta, tb, q3, u)
    return pts[-1][1], pts[-1][2]


def cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)

# paddles -----------------------------------------------------------------
FACE_UP = 0.27   # grip pivot to face centre


def near_paddle(f):
    """grip position, swing angle (deg, about x), visibility"""
    g0 = Vector((0.93, -7.04, 0.70 - FACE_UP))
    g4 = Vector((H4[0], H4[1] - 0.055, H4[2] - FACE_UP))
    if f < 22:
        ang = -14 + (-58 + 14) * ease(seg(f, 1, 8))
        ang = lerp(ang, 0, eio(seg(f, 8, 12))) if f >= 8 else ang
        if f >= 12: ang = 0 + 55 * math.sin(math.pi / 2 * seg(f, 12, 22))
        return g0, ang
    if f < 116:
        u = eio(seg(f, 30, 110)); return g0.lerp(g4 + Vector((0.15, -0.25, 0)), u), 55 * (1 - ease(seg(f, 22, 40))) - 10 * ease(seg(f, 30, 60))
    if f < 132:
        g = (g4 + Vector((0.15, -0.25, 0))).lerp(g4, ease(seg(f, 112, 118)))
        a = -10 - 55 * ease(seg(f, 114, 121))
        if f >= 121: a = lerp(-65, 0, eio(seg(f, 121, 124)))
        if f >= 124: a = 60 * math.sin(math.pi / 2 * seg(f, 124, 132))
        return g, a
    return g4, 60 * (1 - ease(seg(f, 132, 150))) - 10 * ease(seg(f, 140, 160))


def far_paddle(f):
    g2 = Vector((H2[0], H2[1] + 0.055, H2[2] - FACE_UP))
    g6 = Vector((H6[0], H6[1] + 0.055, H6[2] - FACE_UP))
    if f < 90:
        a = -8
        a = a - 50 * ease(seg(f, 70, 79))
        if f >= 79: a = lerp(-58, 0, eio(seg(f, 79, 82)))
        if f >= 82: a = 50 * math.sin(math.pi / 2 * seg(f, 82, 90))
        return g2, a
    g = g2.lerp(g6 + Vector((-0.2, 0.3, 0)), eio(seg(f, 92, 140)))
    if f < 146: return g, 50 * (1 - ease(seg(f, 90, 105))) - 8
    g = (g6 + Vector((-0.2, 0.3, 0))).lerp(g6, ease(seg(f, 140, 148)))
    a = -8 - 30 * ease(seg(f, 145, 150))
    if f >= 150: a = lerp(-38, 0, eio(seg(f, 150, 152)))
    if f >= 152: a = 35 * math.sin(math.pi / 2 * seg(f, 152, 162))
    if f >= 162: a = 35 * (1 - ease(seg(f, 162, 185)))
    return g, a

# ------------------------------------------------------------------ scene building
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = spec
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = estr
    return m


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m


def box(name, size, loc, m=None, bevel=0.0, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    if m: me.materials.append(m)
    if bevel:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 4; md.harden_normals = True
        for p in me.polygons: p.use_smooth = True
    return ob


def cyl(name, r, h, loc, m=None, verts=32, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return ob


def sphere(name, r, loc, m=None, seg_=32):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg_, v_segments=seg_ // 2, radius=r)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc
    if m: me.materials.append(m)
    return ob


def court_mat(name, color, scale=60.0):
    """acrylic court paint: a fine sand texture as a bump, so the light rakes across it,
    a sheen that varies where feet have polished it, and faint scuffs and ball marks"""
    m = mat(name, color, rough=0.5, spec=0.45)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale * 12; n.inputs['Detail'].default_value = 4
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # very slight tonal variation, like a resurfaced court
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 0.6
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = 0.0
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Color'].default_value = color
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.9; mr.inputs['To Max'].default_value = 1.08
    nt.links.new(n2.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], hsv.inputs['Value'])
    # scuffs: sparse dark smudges from shoes and balls
    n3 = nt.nodes.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 7.0; n3.inputs['Detail'].default_value = 8; n3.inputs['Roughness'].default_value = 0.65
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.62; cr.color_ramp.elements[1].position = 0.75
    nt.links.new(n3.outputs['Fac'], cr.inputs['Fac'])
    dk = nt.nodes.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'
    dk.inputs[7].default_value = (0.62, 0.62, 0.64, 1)
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 0.55
    nt.links.new(cr.outputs['Color'], fm.inputs[0]); nt.links.new(fm.outputs[0], dk.inputs['Factor'])
    nt.links.new(hsv.outputs['Color'], dk.inputs[6]); nt.links.new(dk.outputs[2], b.inputs['Base Color'])
    # sheen: glossier where play polishes it, duller at the scuffs
    n4 = nt.nodes.new('ShaderNodeTexNoise'); n4.inputs['Scale'].default_value = 1.6; n4.inputs['Detail'].default_value = 3
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.34; rr.inputs['To Max'].default_value = 0.62
    nt.links.new(n4.outputs['Fac'], rr.inputs['Value'])
    ra = nt.nodes.new('ShaderNodeMath'); ra.operation = 'ADD'; nt.links.new(rr.outputs['Result'], ra.inputs[0])
    rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = 0.25
    nt.links.new(cr.outputs['Color'], rs.inputs[0]); nt.links.new(rs.outputs[0], ra.inputs[1])
    nt.links.new(ra.outputs[0], b.inputs['Roughness'])
    return m


def line_mat():
    """line paint: slightly glossier than the court, worn thin in places"""
    m = mat('line', LINE, 0.42, spec=0.4)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18; n.inputs['Detail'].default_value = 6
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.55; cr.color_ramp.elements[1].position = 0.8
    cr.color_ramp.elements[0].color = LINE; cr.color_ramp.elements[1].color = (0.42, 0.45, 0.5, 1)
    nt.links.new(n.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    return m


def fabric_mat(name, color, rough=0.9):
    """upholstery: a fine woven bump and a soft sheen at grazing angles"""
    m = mat(name, color, rough, spec=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = 0.6; b.inputs['Sheen Roughness'].default_value = 0.4
    tc = nt.nodes.new('ShaderNodeTexCoord'); ck = nt.nodes.new('ShaderNodeTexWave'); ck.wave_type = 'BANDS'
    ck.inputs['Scale'].default_value = 260; ck.inputs['Distortion'].default_value = 2
    nt.links.new(tc.outputs['Object'], ck.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12
    nt.links.new(ck.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5
    hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Color'].default_value = color
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.88; mr.inputs['To Max'].default_value = 1.1
    nt.links.new(n.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], hsv.inputs['Value'])
    nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    return m


def wood_mat(name, color, rough=0.45, scale=6.0):
    """timber: long stretched grain as colour, a clear-coat sheen"""
    m = mat(name, color, rough, spec=0.5, coat=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 22)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 7
    wv.inputs['Detail'].default_value = 4; nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = tuple(c * 0.55 for c in color[:3]) + (1,); cr.color_ramp.elements[1].color = color
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    return m


def deck_mat(name, color):
    """ribbed steel roof deck"""
    m = mat(name, color, 0.55, 0.6)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = 2.2; nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def led_mat(name, color, strength):
    """an LED scoreboard digit: lit dots on a dark ground"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 34
    vo.voronoi_dimensions = '2D'; vo.inputs['Randomness'].default_value = 0.0
    sxz = nt.nodes.new('ShaderNodeSeparateXYZ'); cxy = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(tc.outputs['Object'], sxz.inputs[0]); nt.links.new(sxz.outputs['X'], cxy.inputs['X']); nt.links.new(sxz.outputs['Y'], cxy.inputs['Y'])
    nt.links.new(cxy.outputs[0], vo.inputs['Vector'])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.36
    nt.links.new(vo.outputs['Distance'], lt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMapRange'); mx.inputs['To Min'].default_value = strength * 0.08; mx.inputs['To Max'].default_value = strength
    nt.links.new(lt.outputs[0], mx.inputs['Value'])
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color
    nt.links.new(mx.outputs['Result'], e.inputs['Strength'])
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m


def build_court(cx, cy, mats, idx):
    blue, line = mats['blue'], mats['line']
    box(f'court{idx}', (CW + 0.0, CL, 0.004), (cx, cy, 0.002), blue)
    w = 0.05; z = 0.0045
    L = []
    for sy in (-1, 1):
        L.append(((CW, w), (cx, cy + sy * (CL / 2 - w / 2))))               # baselines
        L.append(((CW, w), (cx, cy + sy * KIT)))                             # kitchen lines
        L.append(((w, CL / 2 - KIT), (cx, cy + sy * (KIT + (CL / 2 - KIT) / 2))))   # centre lines
    for sx in (-1, 1):
        L.append(((w, CL), (cx + sx * (CW / 2 - w / 2), cy)))                # sidelines
    for k, ((sx_, sy_), (x, y)) in enumerate(L):
        box(f'line{idx}_{k}', (sx_, sy_, 0.001), (x, y, z), line)
    # net
    mats_net = mats['net']
    nw = CW + 0.61
    me = bpy.data.meshes.new('net'); bm = bmesh.new()
    nx, nz = 60, 8
    uvl = bm.loops.layers.uv.new()
    grid = []
    for i in range(nx + 1):
        row = []
        for j in range(nz + 1):
            x = -nw / 2 + nw * i / nx
            top = 0.864 + 0.05 * (x / (nw / 2)) ** 2
            zz = 0.06 + (top - 0.06) * j / nz
            yy = 0.012 * math.sin(math.pi * i / nx) * (1 - j / nz)   # a little belly at the bottom
            row.append(bm.verts.new((cx + x, cy + yy, zz)))
        grid.append(row)
    for i in range(nx):
        for j in range(nz):
            fc = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (a, b) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (a / nx * nw / 0.045, b / nz * 0.82 / 0.045)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f'net{idx}', me); bpy.context.collection.objects.link(ob); me.materials.append(mats_net)
    # tape along the top, posts
    pts = [Vector((cx - nw / 2 + nw * i / 40, cy, 0.864 + 0.05 * ((-nw / 2 + nw * i / 40) / (nw / 2)) ** 2 + 0.02)) for i in range(41)]
    cu = bpy.data.curves.new('tape', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.022; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (v.x, v.y, v.z, 1)
    t = bpy.data.objects.new(f'tape{idx}', cu); bpy.context.collection.objects.link(t); cu.materials.append(mats['tape'])
    for sx in (-1, 1):
        cyl(f'post{idx}{sx}', 0.03, 0.95, (cx + sx * nw / 2, cy, 0.475), mats['post'], 16)
        cyl(f'postb{idx}{sx}', 0.13, 0.05, (cx + sx * nw / 2, cy, 0.025), mats['post'], 24)


def net_mat():
    m = bpy.data.materials.new('net'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.012, 0.014, 0.018, 1); b.inputs['Roughness'].default_value = 0.8
    uv = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    def cell(o):
        fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(sep.outputs[o], fr.inputs[0])
        lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.16
        nt.links.new(fr.outputs[0], lt.inputs[0]); return lt
    a, c = cell('X'), cell('Y')
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; nt.links.new(a.outputs[0], mx.inputs[0]); nt.links.new(c.outputs[0], mx.inputs[1])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ms = nt.nodes.new('ShaderNodeMixShader')
    out = nt.nodes['Material Output']
    nt.links.new(mx.outputs[0], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    return m


def ball_obj(m):
    """an indoor ball: a hollow shell with 26 round holes"""
    ob = sphere('ball', R, (0, 0, 0), m, 64)
    sol = ob.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.0024; sol.offset = -1
    n = 26; cutters = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n; r = math.sqrt(1 - y * y); th = ga * i
        d = Vector((math.cos(th) * r, y, math.sin(th) * r))
        c = cyl(f'hole{i}', 0.0052, 0.02, d * R, None, 20)
        c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); cutters.append(c)
    # join the cutters into one mesh and subtract it
    me = bpy.data.meshes.new('holes'); bm = bmesh.new()
    for c in cutters:
        bpy.context.view_layer.update()
        tmp = c.data.copy(); tmp.transform(c.matrix_world); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        bpy.data.objects.remove(c)
    bm.to_mesh(me); bm.free()
    cut = bpy.data.objects.new('holes', me); bpy.context.collection.objects.link(cut)
    bo = ob.modifiers.new('holes', 'BOOLEAN'); bo.object = cut; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'
    bpy.context.view_layer.objects.active = ob
    for md in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(cut)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def rounded_outline(w, h, rt, rb, n=10):
    """paddle face outline in the xz plane, centred; rounder corners on top"""
    pts = []
    def arc(cx, cz, r, a0, a1):
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n; pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    arc(w / 2 - rb, -h / 2 + rb, rb, -math.pi / 2, 0)
    arc(w / 2 - rt, h / 2 - rt, rt, 0, math.pi / 2)
    arc(-w / 2 + rt, h / 2 - rt, rt, math.pi / 2, math.pi)
    arc(-w / 2 + rb, -h / 2 + rb, rb, math.pi, 1.5 * math.pi)
    return pts


def face_mat(name, base, stripe, accent):
    """carbon-fibre face (a fine weave as colour and bump) with a diagonal stripe and a thin accent line"""
    m = mat(name, base, rough=0.38, spec=0.5, coat=0.25)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, math.radians(-38), 0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(mp.outputs[0], sep.inputs[0])
    def band(c, half):
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = c; nt.links.new(sep.outputs['X'], s.inputs[0])
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'; nt.links.new(s.outputs[0], a.inputs[0])
        l = nt.nodes.new('ShaderNodeMath'); l.operation = 'LESS_THAN'; l.inputs[1].default_value = half; nt.links.new(a.outputs[0], l.inputs[0])
        return l
    s1 = band(0.03, 0.017); s2 = band(-0.004, 0.0035)
    chk = nt.nodes.new('ShaderNodeTexChecker'); chk.inputs['Scale'].default_value = 900
    chk.inputs['Color1'].default_value = base
    chk.inputs['Color2'].default_value = tuple(min(1, c * 1.9 + 0.004) for c in base[:3]) + (1,)
    nt.links.new(tc.outputs['Object'], chk.inputs['Vector'])
    m1 = nt.nodes.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.inputs[7].default_value = stripe
    nt.links.new(s1.outputs[0], m1.inputs['Factor']); nt.links.new(chk.outputs['Color'], m1.inputs[6])
    m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[7].default_value = accent
    nt.links.new(s2.outputs[0], m2.inputs['Factor']); nt.links.new(m1.outputs[2], m2.inputs[6])
    nt.links.new(m2.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08
    nt.links.new(chk.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def grip_mat(name, color):
    m = mat(name, color, rough=0.75, spec=0.3)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.inputs['Scale'].default_value = 28
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def paddle(name, face, edge, grip):
    """paddle with its pivot at the grip: face 20 x 27 cm, 16 mm thick, 13 cm handle (local +z up, face normal +y)"""
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    W, Hf, T = 0.200, 0.275, 0.016
    outline = rounded_outline(W, Hf, 0.07, 0.035)
    zc = FACE_UP
    me = bpy.data.meshes.new(name + 'face'); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in outline]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    fo = bpy.data.objects.new(name + 'face', me); bpy.context.collection.objects.link(fo); fo.parent = root; fo.location = (0, 0, zc)
    sol = fo.modifiers.new('s', 'SOLIDIFY'); sol.thickness = T; sol.offset = 0
    bv = fo.modifiers.new('b', 'BEVEL'); bv.width = 0.003; bv.segments = 2
    me.materials.append(face)
    # edge guard: a tube following the outline
    cu = bpy.data.curves.new(name + 'edge', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = T * 0.62; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(outline) - 1); sp.use_cyclic_u = True
    for p, (x, z) in zip(sp.points, outline): p.co = (x, 0, z + zc, 1)
    eo = bpy.data.objects.new(name + 'edge', cu); bpy.context.collection.objects.link(eo); eo.parent = root
    cu.materials.append(edge)
    # handle (throat into the face) and grip with an end cap
    hb = box(name + 'throat', (0.036, 0.02, 0.05), (0, 0, zc - Hf / 2 + 0.01), edge, 0.006); hb.parent = root
    g = box(name + 'grip', (0.033, 0.028, 0.125), (0, 0, zc - Hf / 2 - 0.068), grip, 0.009); g.parent = root
    cap = box(name + 'cap', (0.037, 0.032, 0.012), (0, 0, zc - Hf / 2 - 0.134), edge, 0.005); cap.parent = root
    return root


def place_paddle(root, grip, ang, facing=1):
    root.location = grip
    root.rotation_euler = Euler((math.radians(ang * facing), 0, 0 if facing > 0 else math.pi), 'XYZ')


def ring_obj(m):
    me = bpy.data.meshes.new('ring'); bm = bmesh.new()
    n = 96
    outer = [bm.verts.new((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
    inner = [bm.verts.new((0.86 * math.cos(2 * math.pi * i / n), 0.86 * math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
    for i in range(n):
        bm.faces.new((outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('ring', me); bpy.context.collection.objects.link(ob); me.materials.append(m)
    ob.visible_shadow = False
    return ob


def build_scene():
    clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 12
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    sc.cycles.light_sampling_threshold = 0.01
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.006, 0.012, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

    M = {
        'blue': court_mat('blue', COURT_BLUE), 'green': court_mat('green', SURROUND, 40),
        'line': line_mat(), 'net': net_mat(), 'tape': mat('tape', (0.85, 0.85, 0.83, 1), 0.6),
        'post': mat('post', (0.02, 0.022, 0.025, 1), 0.35, 0.6),
        'wall': mat('wall', (0.045, 0.05, 0.058, 1), 0.85), 'panel': fabric_mat('panel', (0.055, 0.06, 0.072, 1), 0.95),
        'ceil': deck_mat('ceil', (0.16, 0.165, 0.175, 1)), 'truss': mat('truss', (0.05, 0.052, 0.058, 1), 0.4, 0.8),
        'led': emit_mat('led', (1.0, 0.97, 0.92, 1), 30.0),
        'ball': mat('ballm', BALL, 0.38, spec=0.5, coat=0.15),
        'ring': emit_mat('ringm', (1, 1, 1, 1), 6.0), 'streak': emit_mat('streak', CORAL, 9.0),
        'wood': wood_mat('wood', srgb('#6b4428')), 'sofa': fabric_mat('sofa', srgb('#2f3a46')), 'sofa2': fabric_mat('sofa2', srgb('#b4492f'), 0.85),
        'oak': wood_mat('oak', srgb('#a8784a'), 0.5, 9.0), 'metal': mat('metal', srgb('#1a1c20'), 0.35, 0.9),
        'leaf': mat('leaf', srgb('#2f6b3a'), 0.55), 'pot': mat('pot', srgb('#d8d2c4'), 0.35, coat=0.4),
        'rugm': fabric_mat('rugm', srgb('#3b3f45'), 1.0), 'bulb': emit_mat('bulb', (1.0, 0.72, 0.42, 1), 60.0),
        'warm': emit_mat('warm', (1.0, 0.62, 0.3, 1), 25.0), 'glass': None,
        'chair': mat('chair', srgb('#22262c'), 0.6), 'stage': mat('stage', srgb('#151a21'), 0.5),
        'screen': emit_mat('screen', srgb('#16386e'), 0.8),
        'shelf': mat('shelf', srgb('#d9d6cc'), 0.5), 'asphalt': mat('asph', (0.012, 0.012, 0.014, 1), 0.7),
        'paint': mat('paint', (0.6, 0.6, 0.58, 1), 0.7), 'car': mat('car', (0.03, 0.04, 0.06, 1), 0.25, 0.6, coat=1.0),
        'car2': mat('car2', srgb('#8a8f98'), 0.3, 0.7, coat=1.0), 'tail': emit_mat('tail', (1, 0.05, 0.02, 1), 8), 'head': emit_mat('head', (1, 0.95, 0.85, 1), 12),
        'lamp': emit_mat('lamp', (1, 0.8, 0.55, 1), 40), 'board': mat('board', (0.01, 0.011, 0.013, 1), 0.4),
        'digit': led_mat('digit', BALL, 11.0), 'digitw': led_mat('digitw', (1, 1, 1, 1), 5.0), 'digitc': led_mat('digitc', CORAL, 9.0),
        'duct': mat('duct', (0.32, 0.33, 0.35, 1), 0.35, 0.9),
    }
    gl = bpy.data.materials.new('glass'); gl.use_nodes = True
    gb = gl.node_tree.nodes['Principled BSDF']; gb.inputs['Transmission Weight'].default_value = 1.0
    gb.inputs['Roughness'].default_value = 0.02; gb.inputs['Base Color'].default_value = (0.85, 0.92, 0.95, 1); M['glass'] = gl

    # floor (surround green across the hall), courts
    box('floor', (52, 44, 0.02), (4.7, 9.0, -0.01), M['green'])
    box('ground', (160, 160, 0.02), (4.7, 9.0, -0.06), M['wall'])   # outside the hall, seen when the tour passes the front wall
    for i, (cx, cy) in enumerate(COURTS):
        build_court(cx, cy, M, i)
    # walls with acoustic panels; the end wall at y=29.5 is glass onto the car park
    X0, X1, Y0, Y1 = -26.0, 26.0, -13.0, 29.5
    box('wallL', (0.3, Y1 - Y0, CEIL), (X0, (Y0 + Y1) / 2, CEIL / 2), M['wall'])
    box('wallR', (0.3, Y1 - Y0, CEIL), (X1, (Y0 + Y1) / 2, CEIL / 2), M['wall'])
    box('wallF', (X1 - X0, 0.3, CEIL), ((X0 + X1) / 2, Y0, CEIL / 2), M['wall'])
    for k in range(16):
        box(f'panR{k}', (0.06, 2.2, 3.2), (X1 - 0.2, Y0 + 2 + k * 2.6, 4.2), M['panel'], 0.02)
        if k < 12: box(f'panF{k}', (3.4, 0.06, 3.2), (X0 + 9 + k * 3.8, Y0 + 0.2, 4.2), M['panel'], 0.02)
    # glass end wall with mullions and a low wall
    box('glassend', (X1 - X0, 0.04, CEIL - 1.0), ((X0 + X1) / 2, Y1, 0.5 + (CEIL - 1.0) / 2), M['glass'])
    box('lowwall', (X1 - X0, 0.3, 0.5), ((X0 + X1) / 2, Y1, 0.25), M['wall'])
    for k in range(14):
        box(f'mull{k}', (0.08, 0.12, CEIL), (X0 + k * 4.0, Y1, CEIL / 2), M['truss'])
    # ceiling, trusses and LED floodlight banks (one bank per court), plus the real lights
    ceil_objs = [box('ceiling', (X1 - X0, Y1 - Y0, 0.2), ((X0 + X1) / 2, (Y0 + Y1) / 2, CEIL + 0.1), M['ceil'])]
    for k in range(9):
        ceil_objs.append(box(f'truss{k}', (X1 - X0, 0.25, 0.6), ((X0 + X1) / 2, Y0 + 2 + k * 5.0, CEIL - 0.35), M['truss']))
    banks = []
    for i, (cx, cy) in enumerate(COURTS):
        leds = []
        for sx in (-1, 1):
            for sy in (-1, 0, 1):
                fx, fy, fz = cx + sx * 2.2, cy + sy * 4.6, CEIL - 0.75
                hs = box(f'ledh{i}{sx}{sy}', (0.56, 1.66, 0.1), (fx, fy, fz + 0.03), M['truss'], 0.012)
                hs.visible_shadow = False; ceil_objs.append(hs)
                for k in range(5):
                    fn = box(f'ledf{i}{sx}{sy}{k}', (0.5, 0.012, 0.06), (fx, fy - 0.7 + k * 0.35, fz + 0.11), M['truss'])
                    fn.visible_shadow = False; ceil_objs.append(fn)
                for ey in (-0.7, 0.7):
                    cb = cyl(f'ledc{i}{sx}{sy}{ey}', 0.004, 0.75, (fx, fy + ey, fz + 0.45), M['truss'], 6)
                    cb.visible_shadow = False; ceil_objs.append(cb)
                o = box(f'led{i}{sx}{sy}', (0.48, 1.58, 0.008), (fx, fy, fz - 0.025), None)
                lm = emit_mat(f'ledm{i}{sx}{sy}', (1.0, 0.97, 0.92, 1), 30.0); o.data.materials.append(lm)
                o.visible_shadow = False; leds.append((o, lm)); ceil_objs.append(o)
        ld = bpy.data.lights.new(f'flood{i}', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 5.0; ld.size_y = 12.0
        ld.energy = 1800; ld.color = (1.0, 0.97, 0.92)
        lo = bpy.data.objects.new(f'flood{i}', ld); bpy.context.collection.objects.link(lo); lo.location = (cx, cy, CEIL - 0.9)
        banks.append({'light': ld, 'e': 1800, 'leds': leds})
    # climate: big round ducts along the right wall
    for k in range(3):
        d = cyl(f'duct{k}', 0.55, 12, (X1 - 1.4, Y0 + 6 + k * 13, 7.6), M['duct'], 32, (math.pi / 2, 0, 0))
        for j in range(4):
            cyl(f'vent{k}{j}', 0.18, 0.4, (X1 - 2.0, Y0 + 2 + k * 13 + j * 3, 7.6), M['truss'], 16, (0, math.pi / 2, 0))

    amenities(M, X0)
    parking(M, X0, X1, Y1)
    scoreboard(M)

    ball = ball_obj(M['ball'])
    p1 = paddle('p1', face_mat('p1face', srgb('#14181d'), BALL, CORAL), mat('p1edge', srgb('#0b0e12'), 0.45), grip_mat('p1grip', srgb('#e9e7df')))
    p2 = paddle('p2', face_mat('p2face', srgb('#f2f1ea'), CORAL, srgb('#1f4f9a')), mat('p2edge', CORAL, 0.45), grip_mat('p2grip', srgb('#14181d')))
    ring = ring_obj(M['ring'])
    cu = bpy.data.curves.new('streak', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.02; cu.bevel_resolution = 3
    streak = bpy.data.objects.new('streak', cu); bpy.context.collection.objects.link(streak); cu.materials.append(M['streak'])
    streak.visible_shadow = False

    cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); bpy.context.collection.objects.link(cam)
    sc.camera = cam; cam_d.lens = 35; cam_d.sensor_width = 36
    cam_d.sensor_fit = 'VERTICAL' if PHONE else 'HORIZONTAL'
    if PHONE: cam_d.sensor_height = 36; cam_d.lens = 30
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8
    cam_d.clip_start = 0.02; cam_d.clip_end = 200
    return {'ball': ball, 'p1': p1, 'p2': p2, 'ring': ring, 'streak': streak, 'cam': cam, 'banks': banks,
            'ceil': ceil_objs, 'M': M}


def amenities(M, X0):
    """the strip beside the courts: lounge, event space and pro shop, behind a low glass rail"""
    xr = X0 + 11.0
    box('rail', (0.06, 40, 1.0), (xr, 8.0, 0.5), M['glass'])
    box('railtop', (0.08, 40, 0.05), (xr, 8.0, 1.02), M['truss'])
    # lounge: y -12..2, warm timber floor, sofas around a rug, low tables, plants, pendant lights, a slatted oak wall
    box('lfloor', (10.4, 14, 0.03), (X0 + 5.5, -5.0, 0.015), M['wood'])
    for k, (x, y, r) in enumerate([(-22.5, -8.75, math.pi), (-18.5, -8.75, math.pi), (-22.5, -2.85, 0), (-18.5, -2.85, 0)]):
        sofa(f'sofa{k}', (x, y), r, M['sofa2'] if k in (0, 3) else M['sofa'], M)
    for k, x in enumerate((-22.5, -18.5)):
        table(f'table{k}', (x, -5.8), M)
    box('rug', (7.5, 4.0, 0.012), (-20.5, -5.8, 0.036), M['rugm'], 0.004)
    for k, (x, y, sc_) in enumerate([(-25.2, -11.3, 1.0), (-25.2, -0.6, 0.85), (-15.9, -11.4, 0.9)]):
        plant(f'plant{k}', (x, y), sc_, M)
    box('slatwall', (0.04, 13.6, 3.4), (X0 + 0.19, -5.0, 1.7), slat_mat(), 0.004)
    box('slatled', (0.03, 13.4, 0.03), (X0 + 0.24, -5.0, 3.42), M['bulb'])
    wl = bpy.data.lights.new('wl', 'AREA'); wl.shape = 'RECTANGLE'; wl.size = 0.2; wl.size_y = 13; wl.energy = 260; wl.color = (1, 0.72, 0.45)
    wo = bpy.data.objects.new('wl', wl); bpy.context.collection.objects.link(wo); wo.location = (X0 + 0.5, -5.0, 3.35)
    wo.rotation_euler = (0, math.radians(-70), 0)
    for k in range(4):
        x = -23.3 + k * 1.9
        pendant(f'pend{k}', (x, -5.8, 2.45), M)
        pl = bpy.data.lights.new(f'pl{k}', 'POINT'); pl.energy = 180; pl.color = (1, 0.7, 0.42); pl.shadow_soft_size = 0.06
        po = bpy.data.objects.new(f'pl{k}', pl); bpy.context.collection.objects.link(po); po.location = (x, -5.8, 2.33)
    # event space: y 2..16, a low stage, rows of chairs, a big screen
    box('stage', (9.0, 3.0, 0.4), (X0 + 5.5, 14.2, 0.2), M['stage'], 0.02)
    box('screen', (6.0, 0.08, 3.2), (X0 + 5.5, 15.6, 2.6), M['screen'])
    text_obj('scrt', 'HUB NIGHTS', (X0 + 5.5, 15.5, 2.9), 0.62, M['digit'], (math.pi / 2, 0, 0))
    text_obj('scrs', 'FRIDAY SOCIAL PLAY', (X0 + 5.5, 15.5, 2.15), 0.26, M['digitw'], (math.pi / 2, 0, 0))
    box('evfloor', (10.4, 13.5, 0.03), (X0 + 5.5, 9.0, 0.015), M['stage'])
    for r_ in range(5):
        for c in range(7):
            x = X0 + 2.0 + c * 1.15; y = 4.5 + r_ * 1.4
            box(f'ch{r_}{c}', (0.5, 0.5, 0.06), (x, y, 0.46), M['chair'], 0.02)
            box(f'chb{r_}{c}', (0.5, 0.06, 0.5), (x, y - 0.23, 0.72), M['chair'], 0.02)
            for lx in (-0.21, 0.21):
                for ly in (-0.21, 0.21):
                    cyl(f'chl{r_}{c}{lx}{ly}', 0.012, 0.44, (x + lx, y + ly, 0.22), M['metal'], 8)
    el = bpy.data.lights.new('evl', 'AREA'); el.size = 6; el.energy = 900; el.color = (0.75, 0.85, 1.0)
    eo = bpy.data.objects.new('evl', el); bpy.context.collection.objects.link(eo); eo.location = (X0 + 5.5, 9, 6)
    # pro shop: y 17..28, shelves of paddles and ball tubes, a counter
    cols = [BALL, CORAL, srgb('#1f4f9a'), srgb('#f2f1ea'), srgb('#1d5e4a'), srgb('#14181d')]
    for s in range(3):
        y = 19.0 + s * 3.0
        box(f'shelf{s}', (6.5, 0.5, 2.0), (X0 + 4.5, y, 1.0), M['shelf'])
        for k in range(10):
            pm = mat(f'shp{s}{k}', cols[(k + s) % len(cols)], 0.4)
            box(f'sp{s}{k}', (0.2, 0.04, 0.38), (X0 + 1.7 + k * 0.62, y - 0.28, 1.45), pm, 0.02)
            cyl(f'tube{s}{k}', 0.045, 0.3, (X0 + 1.7 + k * 0.62, y - 0.3, 0.72), mat(f'tb{s}{k}', BALL if k % 2 else (0.9, 0.9, 0.9, 1), 0.3), 16)
    box('counter', (3.0, 0.8, 1.05), (X0 + 8.5, 25.5, 0.53), M['wood'], 0.02)
    sl = bpy.data.lights.new('shl', 'AREA'); sl.size = 5; sl.energy = 700; sl.color = (1, 0.92, 0.82)
    so = bpy.data.objects.new('shl', sl); bpy.context.collection.objects.link(so); so.location = (X0 + 5.0, 22.5, 4.5)


def _group(name, loc, rot):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    root.location = (loc[0], loc[1], 0); root.rotation_euler = (0, 0, rot)
    return root


def sofa(name, loc, rot, m, M, w=2.4):
    """a three-seat sofa facing -y in its own frame: plinth on short legs, seat and back cushions, rounded arms"""
    root = _group(name, loc, rot); parts = []
    parts.append(box(name + 'base', (w, 0.92, 0.2), (0, 0, 0.2), m, 0.03))
    for sx in (-1, 1):
        parts.append(box(name + f'arm{sx}', (0.18, 0.92, 0.36), (sx * (w / 2 + 0.07), 0, 0.42), m, 0.07))
        for sy in (-1, 1):
            parts.append(cyl(name + f'leg{sx}{sy}', 0.022, 0.1, (sx * (w / 2 - 0.05), sy * 0.38, 0.05), M['metal'], 12))
    cw = (w - 0.04) / 3
    for i in range(3):
        x = -w / 2 + 0.02 + cw * (i + 0.5)
        parts.append(box(name + f'seat{i}', (cw - 0.02, 0.66, 0.15), (x, -0.08, 0.37), m, 0.06))
        bk = box(name + f'back{i}', (cw - 0.03, 0.2, 0.44), (x, 0.31, 0.62), m, 0.08, (math.radians(-8), 0, 0)); parts.append(bk)
    parts.append(box(name + 'cush', (0.42, 0.12, 0.4), (-w / 2 + 0.38, 0.1, 0.6), fabric_mat(name + 'pc', srgb('#d9cdb4')), 0.06, (math.radians(-14), 0, math.radians(12))))
    for o in parts: o.parent = root
    return root


def table(name, loc, M):
    root = _group(name, loc, 0)
    top = box(name + 'top', (1.2, 0.7, 0.04), (0, 0, 0.38), M['oak'], 0.008); top.parent = root
    for sx in (-1, 1):
        for sy in (-1, 1):
            lg = cyl(name + f'l{sx}{sy}', 0.018, 0.36, (sx * 0.52, sy * 0.27, 0.18), M['metal'], 12); lg.parent = root
    return root


def plant(name, loc, sc_, M):
    root = _group(name, loc, random.uniform(0, 6.28))
    pt = cyl(name + 'pot', 0.22 * sc_, 0.5 * sc_, (0, 0, 0.25 * sc_), M['pot'], 32); pt.parent = root
    soil = cyl(name + 'soil', 0.2 * sc_, 0.01, (0, 0, 0.48 * sc_), M['wall'], 24); soil.parent = root
    random.seed(hash(name) % 1000)
    for k in range(22):
        a = k * 2.4; h = random.uniform(0.55, 1.25) * sc_; tilt = random.uniform(0.25, 0.9)
        lf = sphere(name + f'lf{k}', 1.0, (0, 0, 0), M['leaf'], 12); lf.parent = root
        lf.scale = (0.07 * sc_, 0.3 * sc_, 0.012)
        d = Vector((math.cos(a), math.sin(a), 0))
        lf.location = Vector((0, 0, 0.48 * sc_)) + d * 0.22 * sc_ * tilt + Vector((0, 0, h * 0.55))
        lf.rotation_euler = (tilt, 0, a - math.pi / 2)
        stem = cyl(name + f'st{k}', 0.006, h * 0.6, Vector((0, 0, 0.48 * sc_)) + d * 0.1 * sc_ * tilt + Vector((0, 0, h * 0.3)), M['leaf'], 6, (0, 0, 0))
        stem.rotation_euler = (tilt * 0.6, 0, a - math.pi / 2); stem.parent = root
    return root


def pendant(name, loc, M):
    """a spun-metal shade on a cord, with a warm bulb inside"""
    x, y, z = loc
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.24, radius2=0.05, depth=0.26)
    bm.to_mesh(me); bm.free()
    sh = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(sh); sh.location = (x, y, z + 0.13)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(M['metal'])
    so = sh.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.006
    sphere(name + 'b', 0.045, (x, y, z + 0.06), M['bulb'], 20)
    cyl(name + 'cord', 0.003, CEIL - z - 0.26, (x, y, (CEIL + z + 0.26) / 2), M['metal'], 6)


def duffel(name, loc, length, r, m, M):
    """a sports duffel lying along x: a soft tube with rounded ends, a zip and two handles"""
    x, y, z = loc
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    for v in bm.verts:
        c = v.co.copy(); ext = (length / 2 - r) * (1 if c.x > 0 else -1)
        v.co = Vector((c.x * r + ext, c.y * r * 1.1, c.z * r * (0.85 if c.z < 0 else 1.0)))
        if v.co.z < -r * 0.7: v.co.z = -r * 0.7      # flattened where it rests
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.location = (x, y, z + r * 0.7); me.materials.append(m)
    box(name + 'zip', (length - 2 * r * 0.6, 0.012, 0.01), (x, y, z + r * 1.68), M['metal'])
    for sx in (-1, 1):
        cu = bpy.data.curves.new(name + f'h{sx}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008
        sp = cu.splines.new('POLY'); pts = [(x + sx * 0.12 + 0.07 * math.cos(math.pi * i / 8) * sx, y + (i - 4) * 0.012, z + r * 1.62 + 0.06 * math.sin(math.pi * i / 8)) for i in range(9)]
        sp.points.add(len(pts) - 1)
        for pp, v in zip(sp.points, pts): pp.co = (v[0], v[1], v[2], 1)
        h = bpy.data.objects.new(name + f'h{sx}', cu); bpy.context.collection.objects.link(h); cu.materials.append(M['metal'])
    return ob


def slat_mat():
    """vertical oak slats on a dark felt backing"""
    m = wood_mat('slat', srgb('#a8784a'), 0.5, 9.0)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 1 / 0.11
    nt.links.new(sep.outputs['Y'], ml.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(ml.outputs[0], fr.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.6
    nt.links.new(fr.outputs[0], gt.inputs[0])
    base = b.inputs['Base Color'].links[0].from_socket
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.01, 0.01, 0.012, 1)
    nt.links.new(gt.outputs[0], mx.inputs['Factor']); nt.links.new(base, mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; bp.invert = True
    nt.links.new(gt.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def parking(M, X0, X1, Y1):
    box('asphalt', (80, 30, 0.02), ((X0 + X1) / 2, Y1 + 15.5, -0.01), M['asphalt'])
    for k in range(16):
        box(f'bay{k}', (0.1, 5.0, 0.002), (X0 + k * 3.2, Y1 + 6.5, 0.003), M['paint'])
    random.seed(7)
    for k in range(9):
        if k in (2, 6): continue
        x = X0 + 1.6 + k * 3.2 * 1.6
        m = M['car'] if k % 2 else M['car2']
        box(f'carb{k}', (1.8, 4.4, 0.7), (x, Y1 + 6.5, 0.55), m, 0.18)
        box(f'cart{k}', (1.6, 2.4, 0.5), (x, Y1 + 6.7, 1.1), m, 0.2)
        for sx in (-1, 1):
            box(f'tl{k}{sx}', (0.3, 0.04, 0.08), (x + sx * 0.6, Y1 + 4.28, 0.75), M['tail'])
    for k in range(5):
        cyl(f'lp{k}', 0.06, 6, (X0 + 6 + k * 10, Y1 + 12, 3), M['truss'], 12)
        box(f'lph{k}', (0.6, 0.25, 0.1), (X0 + 6 + k * 10, Y1 + 12, 6.0), M['lamp'])
        pl = bpy.data.lights.new(f'lpl{k}', 'SPOT'); pl.energy = 3000; pl.spot_size = math.radians(110); pl.color = (1, 0.78, 0.5)
        po = bpy.data.objects.new(f'lpl{k}', pl); bpy.context.collection.objects.link(po); po.location = (X0 + 6 + k * 10, Y1 + 12, 5.9)


def text_obj(name, s, loc, size, m, rot=(math.pi / 2, 0, 0), align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'
    cu.extrude = 0.004
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(m)
    return ob


SB = {}


def scoreboard(M):
    """hangs over the far baseline of court 1 facing the near side; the score ticks during the drive"""
    y = 8.9; z = 5.4
    box('sbframe', (3.2, 0.25, 1.4), (0, y, z), M['board'], 0.03)
    for sx in (-1, 1):
        cyl(f'sbw{sx}', 0.008, CEIL - z - 0.7, (sx * 1.3, y, (CEIL + z + 0.7) / 2 - 0.35), M['truss'], 8)
    # the face toward the near court is -y; text there reads left to right along +x
    text_obj('sbl', 'COURT 1', (0, y - 0.13, z + 0.45), 0.2, M['digitw'], (math.pi / 2, 0, 0))
    SB['a4'] = text_obj('sba4', '4', (-0.75, y - 0.13, z - 0.12), 0.75, M['digit'], (math.pi / 2, 0, 0))
    SB['a5'] = text_obj('sba5', '5', (-0.75, y - 0.13, z - 0.12), 0.75, M['digit'], (math.pi / 2, 0, 0))
    text_obj('sbd', '-', (0, y - 0.13, z - 0.12), 0.6, M['digitw'], (math.pi / 2, 0, 0))
    text_obj('sbb', '2', (0.75, y - 0.13, z - 0.12), 0.75, M['digitc'], (math.pi / 2, 0, 0))


# ------------------------------------------------------------------ per-frame state
NFR = 240   # rendered frames: shots 0-159 (32 each), tour 160-239


def anim_t(k):
    return k * 200 / 160 if k < 160 else 200 + (k - 160) * 100 / 79

def look_at(cam, c, t):
    cam.location = c
    d = (Vector(t) - Vector(c)); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def apply_frame(S, f, light=1.0):
    b = ball_at(f)
    S['ball'].location = b
    S['ball'].rotation_euler = (f * 0.21, f * 0.13, 0)
    # squash a little on the frame of a bounce
    sq = 1.0
    for bf in BOUNCES:
        if abs(f - bf) < 0.65: sq = 0.86
    S['ball'].scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
    g, a = near_paddle(f); place_paddle(S['p1'], g, a, 1)
    g, a = far_paddle(f); place_paddle(S['p2'], g, a, -1)
    # landing ring: grows and fades after each bounce
    ring = S['ring']; ring.hide_render = True
    for bf in BOUNCES:
        if bf <= f < bf + 22:
            u = (f - bf) / 22; p = ball_at(bf)
            ring.hide_render = False; ring.location = (p.x, p.y, 0.006)
            s = 0.05 + 0.5 * (1 - (1 - u) ** 3); ring.scale = (s, s, 1)
            S['M']['ring'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 7.0 * (1 - u) ** 1.5
    # coral speed streak behind the drive
    st = S['streak']; cu = st.data; cu.splines.clear(); st.hide_render = True
    if DRIVE[0] + 1 <= f <= DRIVE[1] + 3:
        n = 10; sp = cu.splines.new('POLY'); sp.points.add(n - 1)
        for i in range(n):
            ff = max(DRIVE[0], f - (n - 1 - i) * 0.25); v = ball_at(min(ff, DRIVE[1]))
            sp.points[i].co = (v.x, v.y, v.z, 1); sp.points[i].radius = (i / (n - 1)) ** 1.6 * 0.45
        st.hide_render = False
        fade = 1 - seg(f, DRIVE[1], DRIVE[1] + 3)
        S['M']['streak'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 9.0 * fade
    # scoreboard
    up = f >= 143
    SB['a4'].hide_render = up; SB['a5'].hide_render = not up
    # camera
    c, t = cam_at(f); look_at(S['cam'], c, t)
    S['cam'].data.dof.focus_distance = max(0.3, (Vector(t) - Vector(c)).length)
    tour = seg(f, 200, 232)
    S['cam'].data.dof.aperture_fstop = 5.6 + 12 * tour
    S['cam'].data.lens = (30 if PHONE else 35) - (8 if PHONE else 9) * ease(seg(f, 205, 232)) + (8 if PHONE else 9) * ease(seg(f, 245, 262))
    # hide the ceiling once the camera is up in it, so the tour sees the hall from above
    high = c.z > 8.0
    for o in S['ceil']: o.visible_camera = not high
    # the tour glides outside the front wall on its way to the lounge: cut that wall away while it does
    out_front = c.y < -12.7
    for o in bpy.data.objects:
        if o.name == 'wallF' or o.name.startswith('panF'): o.visible_camera = not out_front
    # floodlight banks (intro)
    for i, bk in enumerate(S['banks']):
        k = light if isinstance(light, float) else light[i]
        bk['light'].energy = bk['e'] * k
        for o, lm in bk['leds']:
            lm.node_tree.nodes['Emission'].inputs['Strength'].default_value = 30.0 * k + 0.05


def setup_render(W, H, samples, out):
    sc = bpy.context.scene
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
    sc.cycles.samples = samples; sc.cycles.adaptive_threshold = 0.03
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    os.makedirs(out, exist_ok=True)


def setup_post():
    """photographic finish: bloom around the fixtures, a hint of lens fringing, a soft vignette (Blender 5 compositor)"""
    sc = bpy.context.scene
    try: sc.render.compositor_device = 'CPU'
    except Exception: pass
    nt = bpy.data.node_groups.new('post', 'CompositorNodeTree')
    nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = nt.nodes.new; L = nt.links.new
    def put(node, name, val):
        if name in node.inputs:
            try: node.inputs[name].default_value = val
            except Exception as e: print('POST input', name, e)
    rl = N('CompositorNodeRLayers')
    gl = N('CompositorNodeGlare')
    for v in ('Fog Glow', 'FOG_GLOW', 'Bloom', 'BLOOM'):
        try: gl.inputs['Type'].default_value = v; break
        except Exception: pass
    put(gl, 'Threshold', 1.0); put(gl, 'Strength', 0.3); put(gl, 'Size', 0.55)
    ld = N('CompositorNodeLensdist'); put(ld, 'Dispersion', 0.012); put(ld, 'Distortion', 0.0)
    em = N('CompositorNodeEllipseMask'); put(em, 'Size', (1.25, 1.25)); put(em, 'Position', (0.5, 0.5))
    bl = N('CompositorNodeBlur'); put(bl, 'Size', (180, 180))
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.74; mr.inputs['To Max'].default_value = 1.0
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    out = N('NodeGroupOutput')
    L(rl.outputs['Image'], gl.inputs['Image']); L(gl.outputs['Image'], ld.inputs['Image'])
    L(em.outputs['Mask'], bl.inputs['Image']); L(bl.outputs['Image'], mr.inputs['Value'])
    L(ld.outputs['Image'], mx.inputs[6]); L(mr.outputs['Result'], mx.inputs[7]); L(mx.outputs[2], out.inputs[0])
    sc.compositing_node_group = nt


BLUR_OBS = ('ball', 'p1', 'p2')


def apply_blurred(S, f, dt=0.6):
    """motion blur for the ball and the paddles: key their state a moment earlier and now, render at 'now'"""
    sc = bpy.context.scene
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45 if PHONE else 0.2
    try: sc.cycles.motion_blur_position = 'END'
    except Exception: sc.render.motion_blur_position = 'END'
    obs = [S[k] for k in BLUR_OBS]
    for o in obs: o.animation_data_clear()
    apply_frame(S, max(0.0, f - dt))
    for o in obs: o.keyframe_insert('location', frame=0); o.keyframe_insert('rotation_euler', frame=0)
    apply_frame(S, f)
    for o in obs:
        o.keyframe_insert('location', frame=1); o.keyframe_insert('rotation_euler', frame=1)
        for fc in o.animation_data.action.fcurves if hasattr(o.animation_data.action, 'fcurves') else []:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sc.frame_set(1)


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


STILLS = {
    # name: (frame state, camera position, look-at, lens)
    'bench': None, 'kitchen': None, 'board': None, 'lounge': None, 'hero': None,
}


def stills(S, name):
    M = S['M']
    if name == 'bench':
        # paddles and bags on a courtside bench
        for k in range(3):
            box(f'bench{k}', (2.4, 0.13, 0.04), (-4.6, -3.15 + k * 0.15, 0.47), M['oak'], 0.008)
        for sx in (-1, 1):
            box(f'bl{sx}', (0.05, 0.42, 0.05), (-4.6 + sx * 1.0, -3.0, 0.43), M['metal'], 0.01)
            for sy in (-1, 1): box(f'blg{sx}{sy}', (0.05, 0.05, 0.42), (-4.6 + sx * 1.0, -3.0 + sy * 0.17, 0.21), M['metal'], 0.01)
        duffel('bag1', (-5.15, -3.0, 0.49), 0.86, 0.16, fabric_mat('bag1', srgb('#ff5b3a'), 0.75), M)
        duffel('bag2', (-4.0, -2.62, 0.0), 0.7, 0.14, fabric_mat('bag2', srgb('#14181d'), 0.8), M)
        cyl('bottle', 0.035, 0.22, (-4.35, -3.05, 0.6), mat('bot', srgb('#1f4f9a'), 0.2, 0.5), 32)
        cyl('bcap', 0.028, 0.04, (-4.35, -3.05, 0.73), M['metal'], 24)
        box('towel', (0.36, 0.3, 0.025), (-3.25, -2.98, 0.505), fabric_mat('towel', (0.85, 0.84, 0.8, 1), 1.0), 0.012, (0, 0, 0.2))
        place_paddle(S['p1'], Vector((-4.3, -2.95, 0.52)), -86, 1); S['p1'].rotation_euler = Euler((math.radians(-82), 0, math.radians(-14)))
        place_paddle(S['p2'], Vector((-3.75, -3.1, 0.52)), 0, 1); S['p2'].rotation_euler = Euler((math.radians(-84), 0, math.radians(36)))
        S['ball'].location = (-4.75, -3.15, 0.49 + R)
        return Vector((-3.2, -4.6, 1.05)), Vector((-4.6, -3.0, 0.5)), 40, 4.0
    if name == 'kitchen':
        S['ball'].location = (0.3, -KIT, R)
        place_paddle(S['p1'], Vector((40, 40, -5)), 0); place_paddle(S['p2'], Vector((40, 41, -5)), 0)
        return Vector((0.62, -2.62, 0.14)), Vector((0.3, -KIT + 0.02, R)), 50, 2.0
    if name == 'board':
        place_paddle(S['p1'], Vector((40, 40, -5)), 0); place_paddle(S['p2'], Vector((40, 41, -5)), 0)
        SB['a4'].hide_render = True; SB['a5'].hide_render = False
        S['ball'].location = (40, 40, -5)
        return Vector((0.9, 3.0, 2.2)), Vector((0, 8.9, 5.2)), 50, 2.8
    if name == 'lounge':
        place_paddle(S['p1'], Vector((40, 40, -5)), 0); place_paddle(S['p2'], Vector((40, 41, -5)), 0)
        S['ball'].location = (-18.3, -5.7, 0.4 + R)
        place_paddle(S['p1'], Vector((-18.75, -5.9, 0.42)), 0, 1); S['p1'].rotation_euler = Euler((math.radians(-88), 0, math.radians(28)))
        return Vector((-16.0, -8.9, 1.05)), Vector((-19.4, -5.5, 0.5)), 30, 3.2
    if name == 'hero':
        return HERO_C, HERO_T, 35, 2.8


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    mode = argv[0]
    prev = os.environ.get('PREVIEW') == '1'
    S = build_scene()
    if mode != 'meta':
        try: setup_post()
        except Exception as e: print('POST FAILED', e)
    if mode == 'seq':
        a, b, out = int(argv[1]), int(argv[2]), argv[3]
        W, H, sm = (int(argv[4]), int(argv[5]), int(argv[6])) if len(argv) > 6 else (1280, 720, 64)
        setup_render(W, H, 8 if prev else sm, out)
        STEP = int(os.environ.get('STEP', '1'))
        for k in range(a, b + 1):
            if k % STEP and k not in (159, NFR - 1): continue
            # HALF=1: the in-between frame halfway to the next one (rally only), saved as hNNN.png
            half = os.environ.get('HALF') == '1'
            if half and k >= 159: continue
            p = os.path.join(out, f'h{k:03d}.png' if half else f'{k:03d}.png')
            if os.path.exists(p) and os.environ.get('FORCE') != '1': continue
            apply_blurred(S, anim_t(k + 0.5) if half else anim_t(k)); render_to(p)
    elif mode == 'test':
        out = argv[1]; W, H, sm = int(argv[2]), int(argv[3]), int(argv[4])
        setup_render(W, H, sm, out)
        import time
        for k in [int(x) for x in argv[5].split(',')]:
            t0 = time.time(); apply_blurred(S, anim_t(k)); render_to(os.path.join(out, f't{k:03d}.png')); print('TIME', k, round(time.time() - t0, 1))
    elif mode == 'intro':
        out = argv[1]
        W, H, sm = (int(argv[2]), int(argv[3]), int(argv[4])) if len(argv) > 4 else (1280, 720, 64)
        setup_render(W, H, 8 if prev else sm, out)
        order = [7, 6, 5, 4, 3, 2, 1, 0]   # far row first, the rally court last
        for k in range(12):
            lv = []
            for i in range(8):
                start = order.index(i) * 1.1
                lv.append(clamp((k - start) / 2.0))
            apply_frame(S, 0, lv); render_to(os.path.join(out, f'i{k:02d}.png'))
    elif mode == 'still':
        name, out = argv[1], argv[2]
        W, H, sm = (int(argv[3]), int(argv[4]), int(argv[5])) if len(argv) > 5 else (1200, 900, 96)
        setup_render(W, H, 8 if prev else sm, out)
        apply_frame(S, 0)
        c, t, lens, fs = stills(S, name)
        look_at(S['cam'], c, t); S['cam'].data.lens = lens; S['cam'].data.dof.aperture_fstop = fs
        S['cam'].data.dof.focus_distance = (t - c).length
        for o in S['ceil']: o.visible_camera = True
        render_to(os.path.join(out, f'{name}.png'))
    elif mode == 'meta':
        from bpy_extras.object_utils import world_to_camera_view
        sc = bpy.context.scene
        W, H = (540, 960) if PHONE else (1280, 720)
        sc.render.resolution_x = W; sc.render.resolution_y = H
        PINS = {'courts': (4.7, 9.0, 0.3), 'climate': (24.6, 6.5, 7.6), 'lounge': (-20.5, -5.8, 0.8),
                'event': (-20.5, 9.0, 0.8), 'shop': (-21.5, 22.0, 1.4), 'parking': (-6.0, 36.0, 1.0)}
        out = {'w': W, 'h': H, 'ball': [], 'pins': {k: [] for k in PINS}}
        for k in range(NFR):
            f = anim_t(k)
            apply_frame(S, f); bpy.context.view_layer.update()
            v = world_to_camera_view(sc, S['cam'], S['ball'].location)
            out['ball'].append([round(v.x, 4), round(1 - v.y, 4), round(v.z, 2)])
            if f >= 200:
                for k, p in PINS.items():
                    v = world_to_camera_view(sc, S['cam'], Vector(p))
                    out['pins'][k].append([round(v.x, 4), round(1 - v.y, 4), 1 if v.z > 0 else 0])
        with open(argv[1], 'w') as fh: json.dump(out, fh, separators=(',', ':'))


if __name__ == '__main__':
    main()
