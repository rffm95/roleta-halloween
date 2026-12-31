"""
Cenário 3D da Roleta do Cheers (Blender/Cycles, pip install bpy).
Tudo é traçado UMA vez aqui; a TV só recebe imagens e uma malha leve do relevo da roda.

    python scripts/cheers3d/scene.py <passo> [amostras]

Unidades: metros. X direita, Y para o fundo, Z para cima. Balcão em z=0.
Roda: eixos locais x direita, y cima, z para o cliente. Fatia i entre i*30 e (i+1)*30 graus (sentido horário).
"""
import bpy, bmesh, math, os, sys, random, json
import numpy as np
from mathutils import Vector, Matrix, Euler

CACHE = os.environ.get('CHEERS_CACHE', os.path.join(os.path.dirname(__file__), '../../.render-cache'))
FONTS = CACHE + '/fonts/'
TEX = CACHE + '/tex/'
OUT = CACHE + '/out/'
W, H = 2400, 1350                 # placa (o palco 1920x1080 é o centro)
D = 9.0                           # distância da câmara
PXM = 1048.0                      # px por metro no plano da roda
YAW, ELEV = math.radians(18), math.radians(7)
CZ = 0.468                        # altura do centro da roda
R_FACE, R_RIM, R_RING = 0.350, 0.368, 0.420
R_PEG, N_PEG = 0.3435, 36
N_BULB = 36
R_BULB = 0.3945

rnd = random.Random(7)

# ---------------------------------------------------------------- util
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); FONT_CACHE.clear()

MATS, FONT_CACHE = {}, {}

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def mat(name, base=(.8, .8, .8), metal=0., rough=.5, **k):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    for key, v in k.items():
        b.inputs[key.replace('_', ' ')].default_value = v
    MATS[name] = m
    return m

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def nodes(m):
    nt = m.node_tree
    def add(t, **inp):
        n = nt.nodes.new(t)
        for k, v in inp.items():
            if k.startswith('_'): setattr(n, k[1:], v)
            else: n.inputs[k.replace('_', ' ')].default_value = v
        return n
    return nt, add

def emit(name, color, strength):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); MATS[name] = m
    return m

def mesh_obj(name, verts, faces, material=None, parent=None, smooth=True, angle=35):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        try: me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception: pass
    if material: me.materials.append(material)
    return link(bpy.data.objects.new(name, me), parent)

def lathe(name, profile, seg=64, material=None, parent=None, angle=35, closed=False):
    """profile: lista (r, z); roda em torno de z."""
    v, f = [], []
    n = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in profile: v.append((r * math.sin(a), r * math.cos(a), z))
    m = n if closed else n - 1
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(m):
            l = (k + 1) % n
            f.append((i * n + k, i * n + l, j * n + l, j * n + k))
    o = mesh_obj(name, v, f, material, parent, True, angle)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    return o

def box(name, size, loc, material=None, bevel=0.004, parent=None, rot=(0, 0, 0), seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .49), segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40))
    if material: me.materials.append(material)
    o = link(bpy.data.objects.new(name, me), parent); o.location = loc; o.rotation_euler = rot
    return o

def text(name, s, size, font, extrude, bevel, material=None, parent=None, res=3, spacing=1.0, bres=1, fill='BOTH', as_mesh=True):
    c = bpy.data.curves.new(name, 'FONT'); c.body = s; c.size = size
    if font not in FONT_CACHE: FONT_CACHE[font] = bpy.data.fonts.load(FONTS + font + '.ttf')
    c.font = FONT_CACHE[font]; c.align_x = 'CENTER'; c.align_y = 'CENTER'
    c.extrude = extrude; c.bevel_depth = bevel; c.bevel_resolution = bres; c.resolution_u = res
    c.space_character = spacing; c.fill_mode = fill
    if material: c.materials.append(material)
    o = link(bpy.data.objects.new(name, c), parent)
    if as_mesh:
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        # centra pela caixa real
        co = np.array([v.co for v in me.vertices]); mid = (co.min(0) + co.max(0)) / 2
        me.transform(Matrix.Translation((-mid[0], -mid[1], 0)))
        bpy.data.objects.remove(o)
        o = link(bpy.data.objects.new(name, me), parent)
    return o

def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None, spec=True):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = color; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = link(bpy.data.objects.new(name, l)); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    if not spec: l.specular_factor = 0
    return o

# ---------------------------------------------------------------- materiais
BRASS = (.86, .56, .19)
def m_brass(r=.2, name='brass'): 
    m = mat(name, BRASS, 1., r)
    nt, add = nodes(m)
    if 'Noise' not in [n.label for n in nt.nodes]:
        n = add('ShaderNodeTexNoise', Scale=38., Detail=5.); n.label = 'Noise'
        r2 = add('ShaderNodeMapRange'); r2.inputs[3].default_value = r * .7; r2.inputs[4].default_value = r * 1.5
        c = add('ShaderNodeTexCoord')
        nt.links.new(c.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], r2.inputs[0]); nt.links.new(r2.outputs[0], bsdf(m).inputs['Roughness'])
    return m

def m_wood(name, dark, light, rough=.32, scale=(1, 14, 14), coat=.5, grain=6.):
    if name in MATS: return MATS[name]
    m = mat(name, dark, 0, rough, Coat_Weight=coat, Coat_Roughness=.12)
    nt, add = nodes(m); b = bsdf(m)
    c = add('ShaderNodeTexCoord'); mp = add('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    n1 = add('ShaderNodeTexNoise', Scale=grain, Detail=8., Roughness=.62, Distortion=1.1)
    n2 = add('ShaderNodeTexNoise', Scale=grain * 9, Detail=4., Roughness=.7)
    rp = add('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .36; rp.color_ramp.elements[1].position = .66
    rp.color_ramp.elements[0].color = (*dark, 1); rp.color_ramp.elements[1].color = (*light, 1)
    mx = add('ShaderNodeMix', _data_type='RGBA', _blend_type='MULTIPLY'); mx.inputs[0].default_value = .45
    bp = add('ShaderNodeBump', Strength=.12, Distance=.002)
    L = nt.links.new
    L(c.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n1.inputs['Vector']); L(mp.outputs[0], n2.inputs['Vector'])
    L(n1.outputs[0], rp.inputs[0]); L(rp.outputs[0], mx.inputs[6]); L(n2.outputs[1], mx.inputs[7]); L(mx.outputs[2], b.inputs['Base Color'])
    L(n2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m

def walnut(): return m_wood('walnut', (.030, .011, .005), (.165, .062, .024), .3, (3, 3, 3), .6, 5.)
def counter_wood(): return m_wood('counter', (.022, .009, .005), (.12, .046, .02), .22, (.8, 7, 7), .8, 5.)

def m_image(name, png, rough=.45, gold=None, emission=.0, coat=.3):
    if name in MATS: return MATS[name]
    m = mat(name, (.5, .5, .5), 0, rough, Coat_Weight=coat, Coat_Roughness=.2)
    nt, add = nodes(m); b = bsdf(m); L = nt.links.new
    t = add('ShaderNodeTexImage'); t.image = bpy.data.images.load(png); t.interpolation = 'Cubic'
    L(t.outputs[0], b.inputs['Base Color'])
    if emission:
        L(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emission
    if gold:
        g = add('ShaderNodeTexImage'); g.image = bpy.data.images.load(gold); g.image.colorspace_settings.name = 'Non-Color'
        L(g.outputs[0], b.inputs['Metallic'])
        bp = add('ShaderNodeBump', Strength=.5, Distance=.002); L(g.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m

def shadowless(m, tint=(1, 1, 1)):
    """Raios de sombra atravessam o material (senão a cerveja e a espuma ficam às escuras dentro do vidro)."""
    nt, add = nodes(m); b = bsdf(m); o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    lp = add('ShaderNodeLightPath'); tr = add('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1); mx = add('ShaderNodeMixShader')
    L = nt.links.new; L(lp.outputs['Is Shadow Ray'], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    return m

# ---------------------------------------------------------------- fino (copo de cerveja)
def fino(loc, parent=None, level=1.0, seed=0, empty=False, seg=72):
    """Copo de fino: 15,5 cm. level = nível de cerveja (0..1)."""
    e = link(bpy.data.objects.new('fino', None), parent); e.location = loc; e.rotation_euler = (0, 0, seed * 1.7)
    g = MATS.get('glass') or shadowless(mat('glass', (1, 1, 1), 0, .0, Transmission_Weight=1., IOR=1.48))
    h = .155
    def ro(z): t = z / h; return .0215 + .0105 * t ** .85 + .0012 * math.sin(t * math.pi)
    outer = [(0, 0), (.0195, 0), (.0212, .0012)] + [(ro(z), z) for z in np.linspace(.004, h - .001, 26)]
    inner = [(ro(z) - .0016, z) for z in np.linspace(h - .001, .017, 26)] + [(.016, .0125), (.009, .0112), (0, .011)]
    lathe('glass', outer + [(ro(h) - .0008, h)] + inner, seg, g, e, 50)
    if empty: return e
    top = .017 + (h - .017) * .80 * level
    foam_top = h + .004 if level > .9 else top + .012
    beer = MATS.get('beer')
    if not beer:
        beer = mat('beer', (1., .56, .085), 0, .0, Transmission_Weight=1., IOR=1.34)
        b = bsdf(beer); b.inputs['Emission Color'].default_value = (1., .42, .03, 1); b.inputs['Emission Strength'].default_value = .16
        shadowless(beer, (1., .72, .3))
    eps = .0004
    lathe('beer', [(0, .0112), (.009, .0114), (.016, .0128)] + [(ro(z) - .0016 + eps, z) for z in np.linspace(.0172, top, 24)] + [(0, top)], seg, beer, e, 50)
    foam = MATS.get('foam')
    if not foam:
        foam = mat('foam', (.93, .86, .70), 0, .75, Subsurface_Weight=.4, Subsurface_Scale=.004, Emission_Color=(1., .86, .62, 1), Emission_Strength=.14)
        nt, add = nodes(foam)
        v = add('ShaderNodeTexVoronoi', Scale=520.); n = add('ShaderNodeTexNoise', Scale=90., Detail=5.)
        a = add('ShaderNodeMath', _operation='ADD'); bp = add('ShaderNodeBump', Strength=.35, Distance=.0012); c = add('ShaderNodeTexCoord')
        L = nt.links.new
        L(c.outputs['Object'], v.inputs['Vector']); L(c.outputs['Object'], n.inputs['Vector']); L(v.outputs[0], a.inputs[0]); L(n.outputs[0], a.inputs[1]); L(a.outputs[0], bp.inputs['Height']); L(bp.outputs[0], bsdf(foam).inputs['Normal'])
    zz = np.linspace(top - .0005, min(h - .002, foam_top), 10)
    prof = [(0, top - .0005)] + [(ro(z) - .0016 + eps, z) for z in zz]
    if foam_top > h:
        r = ro(h) - .0016
        prof += [(r * .985, h + .001), (r * .93, h + .004), (r * .75, h + .0068), (r * .4, h + .0084), (0, h + .0088)]
    else: prof += [(0, foam_top)]
    fo = lathe('foam', prof, seg, foam, e, 60)
    r2 = random.Random(seed)
    for v in fo.data.vertices:
        if v.co.z > h: v.co.z += r2.uniform(-.0007, .0007)
    bub = mat('bubble', (1, .9, .6), 0, 0, Transmission_Weight=1., IOR=.75)
    # bolhas a subir
    bm = bmesh.new()
    for _ in range(46):
        z = r2.uniform(.02, top - .003); a = r2.uniform(0, 6.283); rr = (ro(z) - .003) * math.sqrt(r2.random())
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r2.uniform(.0002, .00055), matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), z)))
    me = bpy.data.meshes.new('bub'); bm.to_mesh(me); bm.free(); me.materials.append(mat('bubw', (1, .85, .5), 0, .3)); link(bpy.data.objects.new('bub', me), e)
    return e

def regua(loc, parent=None, rotz=0, n=5):
    e = link(bpy.data.objects.new('regua', None), parent); e.location = loc; e.rotation_euler = (0, 0, rotz)
    L = .074 * n + .02
    w = m_wood('oak', (.16, .066, .022), (.42, .2, .078), .42, (1.2, 9, 9), .25, 6.)
    box('paddle', (L, .088, .018), (0, 0, .013), w, .005, e)
    for x in (-L / 2 + .02, L / 2 - .02): box('foot', (.022, .08, .006), (x, 0, .003), m_brass(.25), .0015, e)
    for i in range(n):
        x = (i - (n - 1) / 2) * .074
        lathe('ringb', [(.0235, .0218), (.0235, .0236), (.0262, .0236), (.0262, .0218)], 48, m_brass(.25), e).location = (x, 0, 0)
        fino((x, 0, .0222), e, seed=i + 3)
    return e

# ---------------------------------------------------------------- roda
SLICES = ['3', 'T', '3', 'T', '1', 'T', 'R', 'T', '3', 'T', '1', 'T']
COL = {'3': (.42, .012, .016), 'T': (.020, .017, .016), '1': (.010, .125, .052), 'R': (.80, .47, .11)}

def polar(r, deg): a = math.radians(deg); return r * math.sin(a), r * math.cos(a)

def wheel_root():
    e = link(bpy.data.objects.new('wheel', None)); e.location = (0, 0, CZ)
    e.matrix_world = Matrix.Translation((0, 0, CZ)) @ Matrix.Rotation(-YAW, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    return e

def relief(p):
    """Tudo o que tem relevo e roda: pinos, divisórias, letras e a carica do centro. É também a malha exportada."""
    br = m_brass(.2); cream = mat('cream', (.90, .82, .66), 0, .3, Coat_Weight=.6, Coat_Roughness=.08)
    grey = mat('pewter', (.50, .43, .35), 0, .34, Coat_Weight=.5, Coat_Roughness=.12)
    black = mat('ink', (.025, .012, .006), 0, .3, Coat_Weight=.6, Coat_Roughness=.08)
    red = mat('capred', (.47, .010, .016), 0, .28, Coat_Weight=.8, Coat_Roughness=.06)
    out = []
    peg = [(.0046, 0), (.0046, .0012), (.0031, .0022), (.0029, .0215), (.0041, .0235), (.0047, .0262), (.0041, .0291), (.0024, .0308), (0, .0313)]
    for i in range(N_PEG):
        o = lathe('peg', peg, 10, br, p, 50); x, y = polar(R_PEG, i * 360 / N_PEG); o.location = (x, y, 0); out.append(o)
    # divisórias: barra de meia-cana
    prof = [(-.0030, 0), (-.0028, .0022), (-.0016, .0036), (0, .0041), (.0016, .0036), (.0028, .0022), (.0030, 0)]
    r0, r1 = .070, R_PEG - .004
    for i in range(12):
        v = [(x, r0, z) for x, z in prof] + [(x * 1.15, r1, z) for x, z in prof]; n = len(prof)
        o = mesh_obj('bar', v, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)] + [tuple(range(n, 2 * n))], br, p, True, 60)
        o.rotation_euler = (0, 0, -math.radians(i * 30)); out.append(o)
    for i, k in enumerate(SLICES):
        a = i * 30 + 15
        rows = {'3': [('3', .2925, .105, cream), ('FINOS', .2215, .0545, cream)], '1': [('1', .2925, .105, cream), ('FINO', .2215, .0545, cream)],
                'R': [('RÉGUA', .3005, .0625, black)],
                'T': [('TENTA', .3065, .0600, grey), ('OUTRA', .2580, .0505, grey), ('VEZ', .2130, .0505, grey)]}[k]
        for s, r, size, m in rows:
            o = text('t', s, size, 'bebas-neue-latin-400-normal', .0016, .0009, m, p, 2 if k == 'T' else 3, 1.03, 1)
            x, y = polar(r, a); o.location = (x, y, .0014); o.rotation_euler = (0, 0, -math.radians(a)); out.append(o)
    # centro: carica (tampa de garrafa) em esmalte vermelho
    seg, teeth, R = 21 * 8, 21, .0695
    rows = [(1.0, .002, .055), (1.005, .0065, .05), (.975, .0125, .032), (.93, .0175, .012), (.88, .0205, .003), (.80, .0222, 0), (.62, .0232, 0), (.60, .0242, 0), (.585, .0242, 0), (.57, .0234, 0), (.3, .0238, 0), (0, .0240, 0)]
    v, f = [], []
    for s in range(seg):
        a = 2 * math.pi * s / seg
        for rr, z, amp in rows:
            w = math.cos(a * teeth); w = math.copysign(abs(w) ** .8, w)
            q = R * rr * (1 + amp * w); v.append((q * math.sin(a), q * math.cos(a), z))
    n = len(rows)
    for s in range(seg):
        t = (s + 1) % seg
        for k in range(n - 1): f.append((s * n + k, t * n + k, t * n + k + 1, s * n + k + 1))
    cap = mesh_obj('cap', v, f, red, p, True, 80)
    cap.data.materials.append(br)
    bm = bmesh.new(); bm.from_mesh(cap.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        r = sum((vv.co.xy.length for vv in fc.verts)) / len(fc.verts) / R
        fc.material_index = 1 if (.565 < r < .625) or r > .885 else 0
        fc.smooth = True
    bm.to_mesh(cap.data); bm.free(); out.append(cap)
    o = text('t', 'CHEERS', .036, 'bebas-neue-latin-400-normal', .0012, .0007, cream, p, 3, 1.04, 1); o.location = (0, .0062, .0245); out.append(o)
    o = text('t', 'O BAR', .0225, 'bebas-neue-latin-400-normal', .0010, .0005, cream, p, 3, 1.15, 1); o.location = (0, -.0172, .0243); out.append(o)
    return out

PIVOT_Y, PIVOT_Z = .4150, .030
TIP_Y = .3270

def slab(name, pts, z0, z1, m, bev, parent):
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z0)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); up = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in up: v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    top = [ed for ed in bm.edges if all(abs(v.co.z - z1) < 1e-6 for v in ed.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=bev, segments=3, profile=.6, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(45))
    return link(bpy.data.objects.new(name, me), parent)

def bracket(p):
    """Suporte fixo do ponteiro, no topo do aro."""
    br = m_brass(.18)
    hexa = [(-.050, .398), (-.040, .384), (.040, .384), (.050, .398), (.050, .438), (.036, .452), (-.036, .452), (-.050, .438)]
    slab('plate', hexa, .008, .0215, br, .003, p)
    slab('plate2', [(x * .84, .418 + (y - .418) * .80) for x, y in hexa], .0214, .0232, walnut(), .0008, p)
    for x in (-.0335, .0335): lathe('scr', [(.0046, 0), (.0044, .0016), (.0028, .0025), (0, .0028)], 24, br, p).location = (x, .418, .0230)
    lathe('axle', [(.0062, .02), (.0062, .0275)], 32, br, p).location = (0, PIVOT_Y, 0)

def flapper(p, rot=0.):
    """Ponteiro de latão com esmalte marfim. Fica à altura dos pinos (z entre .024 e .034)."""
    e = link(bpy.data.objects.new('flap', None), p); e.location = (0, PIVOT_Y, 0); e.rotation_euler = (0, 0, rot)
    L = PIVOT_Y - TIP_Y; w = .0225
    pts = [(w * math.cos(s), w * math.sin(s)) for s in np.linspace(0, math.pi, 17)]
    left = [(-w, -.006), (-.0205, -.026), (-.0140, -.054), (-.0050, -L + .005)]
    pts += left + [(-.0030, -L + .0010), (0, -L), (.0030, -L + .0010)] + [(-x, y) for x, y in reversed(left)]
    slab('body', pts, .0250, .0330, m_brass(.16), .0026, e)
    slab('inlay', [(x * .68, y * .70 if y > 0 else y * .83) for x, y in pts], .0326, .0346, mat('ivory', (.93, .85, .68), 0, .18, Coat_Weight=1., Coat_Roughness=.04), .0010, e)
    lathe('pin', [(.0082, .0330), (.0082, .0372), (.0070, .0396), (.0036, .0410), (0, .0412)], 32, m_brass(.14), e)
    return e

def static_wheel(p, face='dark'):
    """Parte fixa/simétrica: aro de nogueira com lâmpadas, aro de latão, base. O aro da roda é um sólido de
    revolução, por isso a imagem dele não muda quando roda."""
    wd, br = walnut(), m_brass(.17)
    # caixa exterior
    lathe('house', [(.372, -.045), (.372, .012), (.3745, .0145), (.4135, .0145), (.4165, .012), (.4165, -.045)], 256, wd, p, 40)
    lathe('trimo', [(.4135, .010), (.4135, .0165), (.4155, .0190), (.4185, .0190), (R_RING, .0165), (R_RING, -.012), (.4165, -.014)], 256, br, p, 50)
    lathe('trimi', [(.3705, .004), (.3705, .0160), (.3722, .0180), (.3752, .0180), (.3768, .0160), (.3768, .010)], 256, br, p, 50)
    # aro da roda
    lathe('rim', [(R_FACE - .0005, -.004), (R_FACE - .0005, .0030), (.3515, .0056), (.3545, .0074), (.3585, .0082), (.3630, .0070), (.3665, .0042), (.3685, -.002)], 256, m_brass(.15, 'brass_rim'), p, 60)
    lathe('back', [(0, -.045), (.41, -.045)], 128, wd, p)
    # lâmpadas
    for i in range(N_BULB):
        x, y = polar(R_BULB, (i + .5) * 360 / N_BULB)
        if abs(x) < .056 and y > 0: continue
        lathe('sock', [(.0098, .0140), (.0098, .0165), (.0088, .0178), (.0074, .0172)], 24, br, p).location = (x, y, 0)
        s = lathe('bulb', [(.0072, .015), (.0076, .0185), (.0070, .0222), (.0048, .0252), (.0022, .0264), (0, .0267)], 20, emit('bulbm', (1., .60, .26), 5.5), p, 80)
        s.location = (x, y, 0)
    # disco da face
    if face == 'dark': m = mat('facedark', (.02, .02, .02), 0, .5)
    elif face == 'white': m = mat('facewhite', (.8, .8, .8), 0, 1., Specular_IOR_Level=0.)
    elif face == 'gloss': m = mat('facegloss', (0, 0, 0), 0, .10)
    if face: lathe('face', [(0, 0), (R_FACE, 0)], 256, m, p)

def base():
    wd, br = walnut(), m_brass(.18)
    r = Matrix.Rotation(-YAW, 4, 'Z')
    e = link(bpy.data.objects.new('base', None)); e.rotation_euler = (0, 0, -YAW)
    box('foot', (.36, .17, .028), (0, .01, .014), wd, .008, e)
    box('foottrim', (.372, .182, .006), (0, .01, .003), br, .002, e)
    for s in (-1, 1):
        box('post', (.05, .035, .40), (s * .135, .072, .20), wd, .008, e, (0, -s * .10, 0))
    box('cradle', (.21, .075, .05), (0, .018, .052), wd, .010, e)

# ---------------------------------------------------------------- bar
def bottle(kind, loc, tint, parent=None):
    prof = {
        0: [(0, 0), (.036, 0), (.038, .004), (.038, .19), (.034, .215), (.016, .245), (.0135, .26), (.0135, .30), (.016, .302), (.016, .312), (0, .312)],
        1: [(0, 0), (.044, 0), (.046, .005), (.045, .14), (.040, .165), (.018, .185), (.015, .2), (.015, .25), (.019, .252), (.019, .275), (0, .275)],
        2: [(0, 0), (.030, 0), (.031, .003), (.031, .12), (.026, .15), (.0135, .19), (.0125, .225), (.0145, .227), (.0145, .236), (0, .236)],
        3: [(0, 0), (.05, 0), (.052, .006), (.05, .1), (.052, .165), (.035, .19), (.016, .2), (.015, .24), (.021, .243), (.021, .27), (0, .27)],
    }[kind]
    o = lathe('bot', prof, 32, mat(f'bot{tint}', tint, 0, .04, Transmission_Weight=.92, IOR=1.3), parent, 50); o.location = loc
    r = prof[2][0] + .0008; z1 = prof[3][1]
    lc = rnd.choice([(.75, .66, .48), (.05, .04, .04), (.45, .04, .03), (.75, .70, .62), (.03, .10, .06), (.6, .38, .1)])
    lathe('lab', [(r, z1 * .25), (r, z1 * .8)], 32, mat(f'lab{lc}', lc, 0, .6), parent).location = loc
    return o

def bar_room():
    wall = MATS.get('wall')
    if not wall:
        wall = mat('wall', (.05, .02, .013), 0, .6, Coat_Weight=.15)
        nt, add = nodes(wall); L = nt.links.new
        c = add('ShaderNodeTexCoord'); mp = add('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
        t = add('ShaderNodeTexBrick', Scale=1., Mortar_Size=.006, Mortar_Smooth=.3, Bias=0., Brick_Width=.21, Row_Height=.07)
        t.inputs['Color1'].default_value = (.105, .036, .022, 1); t.inputs['Color2'].default_value = (.055, .02, .014, 1); t.inputs['Mortar'].default_value = (.02, .016, .014, 1)
        n = add('ShaderNodeTexNoise', Scale=26., Detail=6.); mx = add('ShaderNodeMix', _data_type='RGBA', _blend_type='MULTIPLY'); mx.inputs[0].default_value = .7
        bp = add('ShaderNodeBump', Strength=.8, Distance=.008)
        L(c.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], t.inputs['Vector']); L(c.outputs['Object'], n.inputs['Vector'])
        L(t.outputs[0], mx.inputs[6]); L(n.outputs[1], mx.inputs[7]); L(mx.outputs[2], bsdf(wall).inputs['Base Color'])
        inv = add('ShaderNodeMath', _operation='SUBTRACT'); inv.inputs[0].default_value = 1; L(t.outputs[1], inv.inputs[1]); L(inv.outputs[0], bp.inputs['Height']); L(bp.outputs[0], bsdf(wall).inputs['Normal'])
    wy = 1.25
    box('wall', (6, .1, 4), (0, wy + .05, .8), wall, 0)
    # balcão
    box('counter', (6, .80, .05), (0, .02, -.025), counter_wood(), .012)
    box('cfront', (6, .05, 1.), (0, -.33, -.56), walnut(), .005)
    box('crail', (6, .02, .014), (0, -.385, -.03), m_brass(.2), .005)
    box('floor', (8, 6, .02), (0, 1, -1.1), mat('floor', (.02, .015, .012), 0, .3), 0)
    # garrafeira
    shelf = m_wood('shelf', (.03, .012, .006), (.12, .045, .018), .35, (.8, 8, 8), .3)
    tints = [(.95, .55, .16), (.75, .23, .04), (.10, .42, .16), (.92, .86, .74), (.55, .09, .03), (.25, .55, .5), (.85, .4, .07)]
    for zi, z in enumerate((-.10, .28, .66, 1.04)):
        box('sh', (3.4, .20, .022), (0, wy - .12, z), shelf, .003)
        box('led', (3.3, .008, .006), (0, wy - .035, z + .018), emit('led', (1., .47, .15), 15.), 0)
        x = -1.6
        while x < 1.6:
            bottle(rnd.randrange(4), (x, wy - .13 + rnd.uniform(-.012, .012), z + .011), rnd.choice(tints)); x += rnd.uniform(.088, .125)
    for x in (-1.72, -.58, .58, 1.72): box('up', (.035, .21, 2.4), (x, wy - .12, .5), shelf, .004)

def neon(s, size, loc, color, strength, name, spacing=1.10, fillet=.0075):
    """Tubo de néon: contorno das letras com os cantos arredondados, como vidro dobrado."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f = TTFont(FONTS + 'bebas-neue-latin-400-normal.ttf'); gs = f.getGlyphSet(); cm = f.getBestCmap(); k = size / f['head'].unitsPerEm
    loops, x = [], 0
    for ch in s:
        g = gs[cm[ord(ch)]]; p = DecomposingRecordingPen(gs); g.draw(p); cur = []
        for op, a in p.value:
            if op == 'moveTo': cur = [a[0]]
            elif op == 'lineTo': cur.append(a[0])
            elif op == 'qCurveTo':
                pts = list(a); p0 = cur[-1]
                for i in range(len(pts) - 1):
                    c = pts[i]; e = pts[i + 1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                    for t in (.2, .4, .6, .8, 1.): cur.append(tuple((1 - t) ** 2 * p0[j] + 2 * t * (1 - t) * c[j] + t * t * e[j] for j in (0, 1)))
                    p0 = e
            elif op == 'curveTo':
                p0 = cur[-1]
                for t in (.125, .25, .375, .5, .625, .75, .875, 1.): cur.append(tuple((1 - t) ** 3 * p0[j] + 3 * t * (1 - t) ** 2 * a[0][j] + 3 * t * t * (1 - t) * a[1][j] + t ** 3 * a[2][j] for j in (0, 1)))
            elif op in ('closePath', 'endPath'):
                q = [Vector((x + u * k, v * k)) for u, v in cur]
                if (q[0] - q[-1]).length < 1e-6: q.pop()
                loops.append(q)
        x += g.width * k * spacing
    allp = [p for l in loops for p in l]; mx = (min(p.x for p in allp) + max(p.x for p in allp)) / 2; my = (min(p.y for p in allp) + max(p.y for p in allp)) / 2
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .0036; c.bevel_resolution = 3
    for q in loops:
        n = len(q); out = []
        for i in range(n):
            a, b, d = q[i - 1], q[i], q[(i + 1) % n]; u, v = a - b, d - b
            if u.length < 1e-7 or v.length < 1e-7: continue
            if u.normalized().dot(v.normalized()) < -.93: out.append(b); continue
            r1, r2 = min(fillet, u.length * .45), min(fillet, v.length * .45); s0, s1 = b + u.normalized() * r1, b + v.normalized() * r2
            for t in (0, .2, .4, .6, .8, 1.): out.append(s0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + s1 * t * t)
        sp = c.splines.new('POLY'); sp.points.add(len(out) - 1); sp.use_cyclic_u = True
        for i, p in enumerate(out): sp.points[i].co = (p.x - mx, p.y - my, 0, 1)
    c.materials.append(emit(name, color, strength)); o = link(bpy.data.objects.new(name, c)); o.rotation_euler = (math.pi / 2, 0, 0); o.location = loc
    return o

def sign(name, w, h, loc, gold=True, emission=.10, frame=None, rough=.45):
    fr = frame or m_brass(.22); x, y, z = loc
    e = link(bpy.data.objects.new(name, None)); e.location = loc
    m = m_image('img' + name, TEX + name + '.png', rough, TEX + name + '_gold.png' if gold else None, emission)
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); 
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = c
    me.materials.append(m); link(bpy.data.objects.new(name, me), e)
    box('bk', (w + .01, .014, h + .01), (0, .009, 0), walnut(), .002, e)
    t = .011
    for s in (-1, 1):
        box('fv', (t, .022, h + 2 * t), (s * (w / 2 + t / 2), .002, 0), fr, .003, e)
        box('fh', (w + 2 * t, .022, t), (0, .002, s * (h / 2 + t / 2)), fr, .003, e)
    return e

def chain(x, y, z0, z1):
    box('rod', (.004, .004, z1 - z0), (x, y, (z0 + z1) / 2), m_brass(.25), .0015)

def lights(plate=True):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.05, .035, .03, 1); bg.inputs[1].default_value = .35
    t = (0, 0, CZ)
    area('key', (-1.5, -2.3, 2.5), t, .9, 80, (1., .84, .66), .7)
    area('fill', (2.4, -2.6, 1.1), t, 1.4, 18, (.62, .74, 1.), 1.6)
    area('front', (0.3, -4.5, 1.6), t, 1.2, 30, (1., .9, .78))
    area('top', (0, -.25, 2.2), (0, 0, 0), 1.8, 16, (1., .78, .52), .3)
    # faixas altas só para reflexos no latão
    for x in (-1.9, -.7, .5, 1.7):
        area('strip', (x, -3.2, 2.9), t, .16, 5, (1., .86, .7), 1.8)

def beers():
    for i, (x, y) in enumerate([(-.835, -.10), (-.765, -.145), (-.690, -.10)]): fino((x, y, 0), seed=i)
    fino((-.545, -.12, 0), seed=9)
    regua((.675, -.12, 0), rotz=math.radians(-4))

def room_all():
    bar_room(); beers(); lights()
    neon('CHEERS', .186, (-.675, .03, .872), (1., .115, .03), 5.5, 'neonA')
    neon('O BAR', .146, (-.675, .03, .735), (1., .50, .09), 3.6, 'neonB')
    sign('prizes', .400, .424, (-.675, .04, .415))
    sign('rules', .400, .400, (.675, .04, .735))
    sign('sponsors', .400, .200, (.675, .04, .395), gold=False, emission=.20)
    for x in (-.52, -.83): chain(x, .05, .63, .66)
    for x in (.52, .83): chain(x, .05, .94, 1.6); chain(x, .05, .505, .53)
    # painel escuro atrás do néon
    box('npanel', (.42, .012, .30), (-.675, .055, .805), mat('npan', (.012, .010, .010), 0, .35, Coat_Weight=.5), .006)
    for x in (-.52, -.83): chain(x, .055, .955, 1.6)

# ---------------------------------------------------------------- câmara e render
def camera(w=W, h=H, crop=None):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); sc.camera = o
    tgt = Vector((0, 0, CZ)); o.location = tgt + Vector((0, -D * math.cos(ELEV), D * math.sin(ELEV)))
    o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
    c.sensor_width = 36; c.sensor_fit = 'HORIZONTAL'; c.lens = 36 * D * PXM / W
    c.shift_y = -(655 - 675) / W * -1       # centro da roda em y=655 da placa
    c.dof.use_dof = True; c.dof.focus_distance = D - .03; c.dof.aperture_fstop = c.lens / 1000 / .15
    c.clip_end = 100
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    if crop:
        x0, y0, x1, y1 = crop; sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = x0 / w, x1 / w
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / h, 1 - y0 / h
    return o

def render(path, spp=128, transparent=False, exposure=0.):
    sc = bpy.context.scene; r = sc.render
    r.engine = 'CYCLES'; cy = sc.cycles
    cy.device = 'CPU'; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .012
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cy.max_bounces = 14; cy.transmission_bounces = 12; cy.transparent_max_bounces = 12; cy.diffuse_bounces = 3; cy.glossy_bounces = 5
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 6.; cy.blur_glossy = .5
    r.film_transparent = transparent; r.use_persistent_data = True
    sc.view_settings.view_transform = 'Raw'; sc.view_settings.exposure = exposure
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'
    r.filepath = path; bpy.ops.render.render(write_still=True)

def load_exr(path):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)[::-1]

def tonemap(x, ex=1.0):
    """A mesma curva existe no shader da TV (src/wheel3d.ts)."""
    x = np.maximum(x * ex, 0)
    return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)

def save_png(a, path):
    from PIL import Image
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path)

if __name__ == '__main__':
    step = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 48; scale = float(sys.argv[3]) if len(sys.argv) > 3 else 1
    import steps, results
    getattr(steps if hasattr(steps, step) else results, step)(spp, scale)
