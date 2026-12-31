"""Ecrãs de resultado: fotografias (Cycles) dos prémios em cima do balcão, com espaço livre em cima para o texto.
    python scripts/cheers3d/scene.py result_3|result_1|result_R|result_T [amostras] [escala]"""
from __main__ import *

def shot(name, build, spp, scale):
    reset(); bar_room()
    w = bpy.data.worlds.new('w'); sc = bpy.context.scene; sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.05, .035, .03, 1); bg.inputs[1].default_value = .25
    t = (0, -.1, .08)
    area('key', (-.7, -1.2, 1.1), t, .35, 11, (1., .88, .7)); area('rim', (.7, .5, .7), t, .3, 9, (1., .74, .42)); area('rim2', (-.7, .5, .6), t, .3, 7, (1., .74, .42)); area('fill', (1.2, -1.4, .4), t, .6, 2.2, (.7, .8, 1.))
    area('cima', (0, -.25, .9), t, .5, 5, (1., .9, .75))
    build()
    c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); sc.camera = o
    tgt = Vector((0, -.1, .150)); o.location = tgt + Vector((0, -2.2 * math.cos(.14), 2.2 * math.sin(.14))); o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
    c.sensor_width = 36; c.lens = 36 * 2.2 / .72; c.dof.use_dof = True; c.dof.focus_distance = 2.2; c.dof.aperture_fstop = c.lens / 1000 / .075
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.render.resolution_percentage = int(100 * scale)
    render(OUT + name + '.exr', spp); a = load_exr(OUT + name + '.exr')[..., :3]
    save_png(tonemap(a), OUT + name + '.png')

def cap(loc, rot):
    p = link(bpy.data.objects.new('capp', None)); keep = relief(p)
    for o in keep:
        if o.name.startswith('cap') or (o.name.startswith('t') and o.location.xy.length < .03): continue
        bpy.data.objects.remove(o)
    p.location = loc; p.rotation_euler = rot; p.scale = (.42,) * 3

def result_1(spp, s): shot('win1', lambda: (fino((0, -.10, 0), seed=9), cap((.10, -.17, .0), (0, 0, .3))), spp, s)
def result_3(spp, s): shot('win3', lambda: (fino((-.088, -.085, 0), seed=1), fino((.088, -.085, 0), seed=2), fino((0, -.125, 0), seed=3)), spp, s)
def result_R(spp, s): shot('winR', lambda: regua((0, -.10, 0), rotz=math.radians(-5)), spp, s)
def result_T(spp, s): shot('lose', lambda: (fino((.012, -.10, 0), seed=4, empty=True), cap((-.085, -.16, .0), (0, 0, -.4))), spp, s)
