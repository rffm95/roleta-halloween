import __main__ as S
from __main__ import *
from PIL import Image

def full(face='dark', rel=True, flap=True):
    reset(); room_all(); base(); p = wheel_root(); static_wheel(p, face)
    if rel: relief(p)
    bracket(p)
    if flap: flapper(p)
    return p

def preview(spp, scale):
    """Tudo junto, com a roda completa (só para ver a composição)."""
    p = full(None if os.path.exists(TEX + 'face.png') else 'dark')
    if os.path.exists(TEX + 'face.png'): face_disc(p)
    camera(); bpy.context.scene.render.resolution_percentage = int(100 * scale)
    render(OUT + 'preview.exr', spp); save_png(tonemap(load_exr(OUT + 'preview.exr')[..., :3]), OUT + 'preview.png')

def face_disc(p, rough=.28):
    m = m_image('faceimg', TEX + 'face.png', rough, None, 0, .7)
    n = 128; v = [(0, 0, 0)] + [(R_FACE * math.sin(i * 2 * math.pi / n), R_FACE * math.cos(i * 2 * math.pi / n), 0) for i in range(n)]
    f = [(0, i + 1, (i + 1) % n + 1) for i in range(n)]
    o = mesh_obj('face', v, f, m, p, False); uv = o.data.uv_layers.new()
    for l in o.data.loops:
        c = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (.5 + c.x / R_FACE / 2, .5 + c.y / R_FACE / 2)
    return o

def studio(size, target, dist=3., elev=8, ortho=True, w=800, h=800, az=0):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o
    a, z = math.radians(elev), math.radians(az); t = Vector(target)
    o.location = t + Vector((math.sin(z) * math.cos(a), -math.cos(z) * math.cos(a), math.sin(a))) * dist
    o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler()
    if ortho: c.type = 'ORTHO'; c.ortho_scale = size
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    return o

def icon_lights():
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1., .64, .26, 1); bg.inputs[1].default_value = .62
    t = (0, 0, .08)
    area('k', (-.6, -.9, .9), t, .4, 9, (1, .95, .88)); area('b', (.1, .9, .4), t, .9, 12, (1, .85, .6)); area('r', (.8, -.4, .4), t, .3, 5)

def icons(spp, scale):
    """Copos com fundo transparente, para pintar nas fatias da roda."""
    bpy_scene = lambda: bpy.context.scene
    for name, build, size, tgt in [
        ('i1', lambda: fino((0, 0, 0), seed=1), .176, (0, 0, .080)),
        ('i3', lambda: (fino((-.050, .02, 0), seed=1), fino((.050, .02, 0), seed=2), fino((0, -.045, 0), seed=3)), .196, (0, 0, .076)),
        ('iR', lambda: regua((0, 0, 0)), .43, (0, 0, .088))]:
        reset(); build(); icon_lights(); studio(size, tgt, elev=7)
        render(OUT + name + '.exr', spp, True)
        a = load_exr(OUT + name + '.exr'); al = np.clip(a[..., 3:], 0, 1)
        rgb = np.clip(tonemap(a[..., :3] / np.maximum(al, 1e-3), .62), 0, 1); save_png(np.concatenate([rgb, al], -1), TEX + name + '.png')

def facebase(spp, scale):
    """Madeira pintada das 12 fatias: só a cor (passe DiffCol)."""
    reset(); p = link(bpy.data.objects.new('p', None))
    for i, k in enumerate(SLICES):
        c = COL[k]; hi = tuple(min(1, x * 1.35 + .004) for x in c); lo = tuple(x * .55 for x in c)
        a0, a1 = math.radians(i * 30), math.radians(i * 30 + 30)
        pts = [(0, 0, 0)] + [(1.02 * R_FACE * math.sin(a), 1.02 * R_FACE * math.cos(a), 0) for a in np.linspace(a0, a1, 24)]
        o = mesh_obj('s', pts, [tuple(range(len(pts)))[::-1]], m_wood('p' + k, lo, hi, .4, (22, 2.2, 1), 0, 4.), p, False)
        # veio de cada tábua na direcção do raio
        am = math.radians(i * 30 + 15); o.data.transform(Matrix.Rotation(am, 4, 'Z')); o.data.transform(Matrix.Translation((i * .37, i * .21, 0)))
        o.matrix_world = Matrix.Rotation(-am, 4, 'Z') @ Matrix.Translation((-i * .37, -i * .21, 0))
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; o.location = (0, 0, 2); c.type = 'ORTHO'; c.ortho_scale = 2 * R_FACE
    sc.render.resolution_x = sc.render.resolution_y = 1536; sc.render.resolution_percentage = 100
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    for m in bpy.data.materials:       # difuso puro: a imagem final = cor
        b = bsdf(m); b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Coat Weight'].default_value = 0; b.inputs['Roughness'].default_value = 1
        for l in list(b.inputs['Normal'].links): m.node_tree.links.remove(l)
        for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
    render(OUT + 'facebase.exr', 24)
    a = load_exr(OUT + 'facebase.exr')[..., :3]; print('facebase', a.min(), a.max(), a.mean((0, 1)))
    save_png(np.clip(a, 0, 1) ** (1 / 2.2), TEX + 'facebase.png')

def ao(spp, scale):
    """Sombra de contacto do relevo sobre a face (roda com a roda)."""
    reset(); p = link(bpy.data.objects.new('p', None)); relief(p)
    w = mat('w', (.8, .8, .8), 0, 1., Specular_IOR_Level=0.)
    for o in bpy.data.objects:
        if o.type == 'MESH': o.visible_camera = False; o.data.materials.clear(); o.data.materials.append(w)
    lathe('f', [(0, 0), (R_FACE * 1.05, 0)], 64, w, p)
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; o.location = (0, 0, 2); c.type = 'ORTHO'; c.ortho_scale = 2 * R_FACE
    sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.resolution_percentage = 100
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    render(OUT + 'ao.exr', 96); a = load_exr(OUT + 'ao.exr')[..., 1] / .8; print('ao', a.min(), a.max()); save_png(np.repeat(np.clip(a, 0, 1)[..., None], 3, -1), TEX + 'ao.png')

CROP = (700, 150, 1700, 1150)     # zona da placa coberta pelo canvas da roda (1000x1000)

def enc(a, k): return np.sqrt(np.clip(a / k, 0, 1))      # o shader faz v*v*k

def plate(spp, scale):
    """Fotografia do bar com a roda sem face, sem relevo e sem ponteiro."""
    full('dark', False, False); camera(); bpy.context.scene.render.resolution_percentage = int(100 * scale)
    render(OUT + 'plate.exr', spp); save_png(tonemap(load_exr(OUT + 'plate.exr')[..., :3]), OUT + 'plate.png')

def light(spp, scale):
    """Luz que chega à face (sombras do aro e do suporte incluídas)."""
    full('white', False, False); camera(crop=CROP); bpy.context.scene.render.resolution_percentage = 50
    render(OUT + 'light.exr', spp); a = load_exr(OUT + 'light.exr')[..., :3] / .8; print('light', a.shape, a[120:380, 130:370].mean((0, 1)), a[120:380, 130:370].max()); np.save(OUT + 'light.npy', a)

def gloss(spp, scale):
    """Reflexos do verniz: não rodam com a roda."""
    full('gloss', False, False); r = Vector((-.583, -.803, -.122)); side = Vector((0, 0, 1)).cross(r).normalized(); up = r.cross(side)
    for k, (off, w, e) in enumerate(((-.17, .13, 2.6), (.00, .035, 1.8))):       # dois painéis de luz que só o verniz vê
        c = Vector((0, 0, CZ)) + r * 3 + side * off * -1; q = [c + side * a * w / 2 + (up + side * -.35) * b * .9 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        o = mesh_obj('card', q, [(0, 1, 2, 3)], emit(f'card{k}', (1., .86, .66), e), None, False); o.visible_camera = False; o.visible_diffuse = False
    camera(crop=CROP); bpy.context.scene.render.resolution_percentage = 50
    render(OUT + 'gloss.exr', spp); a = load_exr(OUT + 'gloss.exr')[..., :3]; print('gloss', a[120:380, 130:370].mean((0, 1)), a[120:380, 130:370].max()); np.save(OUT + 'gloss.npy', a)

def matcaps(spp, scale):
    """Duas esferas no lugar da roda: metal polido (S) e difusa (D). São o ambiente do relevo em tempo real."""
    for n, m in (('S', dict(metal=1., rough=.17, base=(1, 1, 1))), ('D', dict(metal=0., rough=1., base=(.8, .8, .8), Specular_IOR_Level=0.))):
        full('dark', False, False); mt = mat('ball', **m)
        for o in bpy.data.objects: o.visible_camera = False
        c = Vector((-.06, -.20, CZ)); me = bpy.data.meshes.new('b'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=.05); bm.to_mesh(me); bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mt); o = link(bpy.data.objects.new('ball', me)); o.location = c
        studio(.1, c, D, math.degrees(ELEV), True, 256, 256)
        render(OUT + f'mat{n}.exr', spp, True); a = load_exr(OUT + f'mat{n}.exr'); a = a[..., :3] / np.maximum(a[..., 3:], .02); print(n, a.mean((0, 1)), a.max()); np.save(OUT + f'mat{n}.npy', a)

def flap(spp, scale):
    p = full('dark', False, False); others = list(bpy.data.objects); flapper(p)
    for o in others: o.visible_camera = False
    camera(crop=CROP); bpy.context.scene.camera.data.dof.use_dof = False
    render(OUT + 'flap.exr', spp, True); a = load_exr(OUT + 'flap.exr'); al = a[..., 3:]
    save_png(np.concatenate([tonemap(a[..., :3] / np.maximum(al, 1e-3)), al], -1), OUT + 'flap.png')

def beauty(spp, scale):
    """Roda vista de frente, luz uniforme: serve para o rasto em velocidade e para a versão 2D de reserva."""
    reset(); p = link(bpy.data.objects.new('p', None)); face_disc(p); relief(p)
    lathe('rim', [(R_FACE - .0005, -.004), (R_FACE - .0005, .0030), (.3515, .0056), (.3545, .0074), (.3585, .0082), (.3630, .0070), (.3665, .0042), (.3685, -.002)], 256, m_brass(.15), p, 60)
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; o.location = (0, 0, 3); c.type = 'ORTHO'; c.ortho_scale = 2 * R_FACE
    sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.resolution_percentage = 100
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, .86, .7, 1); bg.inputs[1].default_value = .22
    for i in range(8):
        a = i * math.pi / 4; area('l', (1.5 * math.sin(a), 1.5 * math.cos(a), 1.2), (0, 0, 0), .5, 5.5, (1, .9, .76))
    render(OUT + 'beauty.exr', spp, True); a = load_exr(OUT + 'beauty.exr'); print('beauty', a[300:400, 300:700].mean((0, 1))); np.save(OUT + 'beauty.npy', a)

def export(spp, scale):
    """Malha do relevo + matrizes da câmara para o WebGL da TV."""
    from bpy_extras.object_utils import world_to_camera_view
    reset(); p = wheel_root(); objs = relief(p); cam = camera(); bpy.context.view_layer.update()
    inv = p.matrix_world.inverted(); pos, nor, col = [], [], []; count = {}
    for o in objs:
        me = o.data; me.calc_loop_triangles(); M = inv @ o.matrix_world; N = M.to_3x3()
        for t in me.loop_triangles:
            mt = me.materials[t.material_index if t.material_index < len(me.materials) else 0]; nm = mt.name
            if o.name.startswith('t') and (N @ t.normal).z < -.5: continue      # costas das letras
            if o.name.startswith('bar') and (N @ t.normal).z < -.5: continue
            count[o.name.split('.')[0]] = count.get(o.name.split('.')[0], 0) + 1
            base = tuple(bsdf(mt).inputs['Base Color'].default_value)[:3]; metal = bsdf(mt).inputs['Metallic'].default_value
            for li, vi in zip(t.loops, t.vertices):
                c = M @ me.vertices[vi].co; n = (N @ Vector(me.corner_normals[li].vector)).normalized()
                h = {'peg': .010, 'bar': .0035, 't': .0022, 'cap': .012}[o.name.split('.')[0]]; z = c.z - (.0238 if o.name.startswith('t') and c.xy.length < .05 else 0)
                occ = .35 + .65 * min(1, max(0, z / h))
                pos.append(tuple(c)); nor.append(tuple(n)); col.append((*[math.sqrt(x * 1.0) for x in base], metal, occ))
    pos, nor, col = np.array(pos), np.array(nor), np.array(col); print('tris', len(pos) // 3, count)
    P = np.round(pos / .5 * 32767).astype('<i2'); Nn = np.round(nor * 127).astype('i1'); C = np.round(np.clip(col[:, :3], 0, 1) * 255).astype('u1')
    F = np.round(np.stack([col[:, 3], col[:, 4]], 1) * 127).astype('i1')
    rec = np.zeros(len(P), dtype=[('p', '<i2', 3), ('n', 'i1', 3), ('f', 'i1', 1), ('c', 'u1', 3), ('m', 'u1', 1)])   # 14 -> 14 bytes
    rec['p'] = P; rec['n'] = Nn; rec['f'] = F[:, 1:2].reshape(-1, *rec['f'].shape[1:]); rec['c'] = C; rec['m'] = (col[:, 3:4] * 255).astype('u1').reshape(-1, *rec['m'].shape[1:])
    u, idx = np.unique(rec, return_inverse=True); print('verts', len(u), rec.dtype.itemsize)
    np.save(OUT + 'mesh_v.npy', u); np.save(OUT + 'mesh_i.npy', idx.astype('<u2') if len(u) < 65536 else idx.astype('<u4'))
    # projecção: coordenadas locais da roda -> pixels da placa
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    PM = cam.calc_matrix_camera(dg, x=W, y=H) @ cam.matrix_world.inverted() @ p.matrix_world
    NM = cam.matrix_world.inverted().to_3x3() @ p.matrix_world.to_3x3()
    q = PM @ Vector((0, 0, 0, 1)); print('centro px', (q.x / q.w * .5 + .5) * W, (.5 - q.y / q.w * .5) * H)
    key = inv @ Vector((-1.5, -2.3, 2.5)); json.dump({'mvp': [list(r) for r in PM], 'nm': [list(r) for r in NM], 'key': list(key), 'W': W, 'H': H, 'crop': CROP,
        'pivot': [0, PIVOT_Y], 'tip': TIP_Y, 'bulbs': [polar(R_BULB, (i + .5) * 10) for i in range(N_BULB) if not (abs(polar(R_BULB, (i + .5) * 10)[0]) < .056 and polar(R_BULB, (i + .5) * 10)[1] > 0)]}, open(OUT + 'cam.json', 'w'))
