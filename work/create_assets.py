import bpy
import math
import os
from mathutils import Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'assets', 'models'))
os.makedirs(OUT, exist_ok=True)

PALETTE = {
    'skin': '#F2C69F', 'hair': '#57473E', 'cream': '#FFF3D7', 'white': '#FFF9EA',
    'ink': '#4B4139', 'blush': '#E99B91', 'green': '#789576', 'green_light': '#A7BD8E',
    'coral': '#D98570', 'gold': '#D8B260', 'wood': '#A67852', 'glass': '#A7D8D7',
    'blue': '#8DB2B0', 'sand': '#D9C18C', 'wall': '#F5D9AD', 'shadow': '#76846A',
}

def hex_color(value):
    value = value.lstrip('#')
    rgb = tuple(int(value[i:i+2], 16) / 255 for i in (0, 2, 4))
    return (*rgb, 1)

def material(name, color, roughness=.82):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = hex_color(PALETTE.get(color, color))
    mat.use_nodes = True
    principled = mat.node_tree.nodes.get('Principled BSDF')
    principled.inputs['Base Color'].default_value = mat.diffuse_color
    principled.inputs['Roughness'].default_value = roughness
    return mat

M = {key: material(key, value) for key, value in PALETTE.items()}

def finish(obj, name, mat, bevel=.04):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True
        if bevel:
            mod = obj.modifiers.new('Soft rounded edges', 'BEVEL')
            mod.width = bevel
            mod.segments = 3
            obj.modifiers.new('Weighted corner normals', 'WEIGHTED_NORMAL')
    return obj

def uv(name, loc, scale, mat, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, name, mat, 0)

def cube(name, loc, scale, mat, bevel=.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, bevel)

def cyl(name, loc, radius, depth, mat, vertices=24, radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2, depth=depth, location=loc)
    return finish(bpy.context.object, name, mat, .025)

def cone(name, loc, radius, depth, mat, vertices=8, radius2=0):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2, depth=depth, location=loc)
    return finish(bpy.context.object, name, mat, .025)

def beam(name, a, b, radius, mat, vertices=10):
    start, end = Vector(a), Vector(b)
    direction = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=direction.length, location=(start + end) / 2)
    obj = bpy.context.object
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    return finish(obj, name, mat, .012)

def reset():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves):
        for data in list(datablocks):
            if data.users == 0:
                datablocks.remove(data)

def eyes():
    for side in (-1, 1):
        uv('Eye white', (side*.16, -.335, 1.72), (.082, .044, .105), M['white'])
        uv('Warm dark pupil', (side*.16, -.374, 1.715), (.043, .027, .064), M['ink'], 16, 12)
        uv('Eye glint', (side*.174, -.398, 1.747), (.015, .012, .02), M['white'], 12, 8)
        uv('Soft cheek', (side*.258, -.318, 1.57), (.075, .025, .039), M['blush'], 16, 10)
    # A shallow curve smile facing the character's front (-Y).
    curve = bpy.data.curves.new('Gentle smile', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = .012
    curve.bevel_resolution = 3
    spline = curve.splines.new('POLY')
    spline.points.add(8)
    for i, point in enumerate(spline.points):
        x = -.073 + i * .01825
        z = 1.555 - .035 * math.sin(math.pi * i / 8)
        point.co = (x, -.37, z, 1)
    smile = bpy.data.objects.new('Small smile', curve)
    bpy.context.collection.objects.link(smile)
    smile.data.materials.append(M['coral'])

def create_character(kind, clothes, hair_color, accessory):
    reset()
    cloth = material('Clothing', clothes)
    hair = material('Hair', hair_color)
    # Plush pear-shaped body and a layered collar.
    uv('Rounded tunic', (0, 0, .82), (.40, .34, .63), cloth)
    cyl('Tunic hem', (0, 0, .39), .375, .13, cloth, 32, .43)
    # Tailored seams and a softly layered hem give the cloth a crafted finish.
    seam = material('Stitched hem', '#C7B68F')
    bpy.ops.mesh.primitive_torus_add(major_radius=.38, minor_radius=.018, major_segments=32, minor_segments=8, location=(0, 0, .36))
    finish(bpy.context.object, 'Fine stitched hem', seam, 0)
    for side in (-1, 1):
        beam('Shoulder seam', (side*.22, -.275, 1.18), (side*.31, -.23, 1.02), .012, seam, 6)
    cone('Soft collar', (0, -.005, 1.31), .2, .18, M['cream'], 8)
    uv('Neck', (0, -.005, 1.35), (.14, .14, .16), M['skin'])
    uv('Face', (0, -.012, 1.65), (.38, .34, .42), M['skin'])
    # Hair cap, side locks and a low fringe.
    uv('Hair cap', (0, .025, 1.93), (.405, .35, .25), hair)
    for side in (-1, 1):
        uv('Side lock', (side*.31, -.04, 1.75), (.105, .25, .27), hair)
    if kind == 'chen':
        for i in range(5):
            x = -.25 + i*.125
            uv('Soft fringe', (x, -.288, 1.87 + .035*math.cos(i)), (.105, .09, .135), hair, 16, 12)
        # A small pressed-glass flower pin.
        uv('Hair flower', (.34, -.11, 1.98), (.12, .055, .12), M['gold'])
        for i in range(5):
            a = math.tau*i/5
            uv('Flower petal', (.34+math.cos(a)*.1, -.13, 1.98+math.sin(a)*.1), (.055, .035, .075), M['cream'], 14, 10)
    elif kind == 'he':
        uv('Bun', (.24, .1, 2.02), (.18, .18, .18), hair)
        for i in range(5):
            x = -.28 + i*.14
            uv('Curled fringe', (x, -.29, 1.87), (.12, .09, .12), hair, 16, 12)
        # Tiny leaf hair clip.
        uv('Mint hair clip', (.28, -.32, 1.91), (.12, .035, .045), M['green_light'], 16, 10).rotation_euler[1] = -.4
    else:
        for i in range(6):
            x = -.3 + i*.12
            uv('Wind-swept fringe', (x, -.28, 1.89 + .07*(i/5)), (.1, .11, .12), hair, 16, 12)
    eyes()
    # Sleeves, little hands, rolled cuffs and dark rounded shoes.
    for side in (-1, 1):
        beam('Sleeve', (side*.3, 0, 1.14), (side*.48, -.015, .66), .14, cloth)
        uv('Hand', (side*.49, -.025, .59), (.14, .14, .14), M['skin'])
        cyl('Cuff', (side*.44, -.015, .76), .145, .09, M['cream'], 16)
        uv('Little shoe', (side*.18, -.04, .12), (.18, .26, .12), M['ink'])
    if kind == 'chen':
        # Glassmaker's apron and a tiny amber glass pendant.
        cube('Artisan apron', (0, -.322, .87), (.43, .07, .48), M['cream'], .08)
        beam('Apron strap L', (-.18, -.3, 1.05), (-.12, -.17, 1.34), .035, M['cream'])
        beam('Apron strap R', (.18, -.3, 1.05), (.12, -.17, 1.34), .035, M['cream'])
        uv('Glass pendant', (0, -.39, 1.23), (.055, .04, .085), M['gold'])
        cube('Apron pocket', (0, -.373, .77), (.2, .035, .15), M['sand'], .025)
        for side in (-1, 1):
            uv('Apron button', (side*.13, -.365, 1.05), (.025, .018, .025), M['gold'], 10, 8)
    elif kind == 'he':
        # A small cross-body book and a thin ribbon at the collar.
        beam('Shoulder ribbon', (-.28, -.22, 1.25), (.3, -.29, .47), .04, M['coral'])
        cube('Pocket notebook', (.27, -.38, .79), (.22, .09, .3), M['sand'], .035)
        cube('Notebook cover', (.27, -.435, .79), (.19, .025, .27), M['coral'], .02)
        cube('Notebook page edge', (.27, -.452, .79), (.16, .012, .23), M['cream'], .012)
        uv('Tiny notebook clasp', (.27, -.47, .79), (.025, .015, .04), M['gold'], 10, 8)
    else:
        # Traveler's short cape and a warm knit scarf.
        uv('Traveler cape', (0, .22, 1.03), (.43, .24, .48), M['blue'])
        beam('Scarf around neck', (-.22, -.24, 1.34), (.2, -.24, 1.34), .09, M['gold'])
        beam('Scarf tail', (.14, -.27, 1.31), (.06, -.31, 1.03), .065, M['gold'])
        for i in range(4):
            beam('Scarf woven stripe', (-.13+i*.08, -.337, 1.32), (-.13+i*.08, -.337, 1.37), .009, M['coral'], 5)
    # subtle accessory picked for the character's role
    if accessory == 'brush':
        beam('Paint brush handle', (.48, -.05, .65), (.55, -.05, 1.05), .035, M['wood'])
        cone('Brush bristles', (.55, -.05, 1.11), .06, .14, M['coral'], 8)
        cube('Paint palette', (.52, -.17, .72), (.2, .07, .16), M['sand'], .05)
        for i, color in enumerate((M['coral'], M['gold'], M['blue'])):
            uv('Palette paint dab', (.46+i*.06, -.218, .73), (.025, .015, .025), color, 10, 8)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'{kind}.glb'), export_format='GLB', use_selection=False, export_apply=True)

def create_post_office():
    reset()
    wall, trim, roof = M['wall'], M['cream'], M['coral']
    glass, wood, green = M['glass'], M['wood'], M['green']
    cube('Warm plaster walls', (0, 0, 1.38), (4.9, 3.8, 2.75), wall, .13)
    # Gabled roof in two beveled halves.
    for side in (-1, 1):
        panel = cube('Coral roof panel', (side*1.18, 0, 3.12), (2.7, 4.15, .22), roof, .06)
        panel.rotation_euler[1] = side*math.radians(36)
    # Layered shingle rows, ridge caps and exposed rafter tails.
    for side in (-1, 1):
        for row in range(4):
            z = 3.82-row*.28
            x = side*(.34+row*.28)
            for col in range(9):
                y = -1.72+col*.43+(row%2)*.2
                shingle = cube('Rounded roof shingle', (x,y,z), (.46,.39,.075), roof if (row+col)%4 else material('Sun-warmed shingle','#DDA084'), .035)
                shingle.rotation_euler[1] = side*math.radians(36)
    beam('Roof ridge', (0, -2.13, 3.9), (0, 2.13, 3.9), .1, M['cream'])
    for y in (-1.85,1.85):
        for side in (-1,1):
            beam('Carved rafter tail',(side*1.88,y,2.62),(side*2.03,y,2.4),.075,wood,8)
    # White corner boards and timber base.
    for x in (-2.35, 2.35):
        cube('Corner trim', (x, -1.92, 1.38), (.15, .15, 2.65), trim)
    cube('Front sill', (0, -1.94, .18), (4.75, .13, .22), wood)
    # Recessed front door, round handle, transom.
    cube('Front door', (0, -1.99, .94), (1.0, .13, 1.68), green, .08)
    cube('Door inset', (0, -2.07, 1.05), (.74, .035, 1.25), M['green_light'], .06)
    cube('Door transom', (0, -2.1, 1.78), (.77, .05, .22), glass, .025)
    uv('Brass handle', (.34, -2.14, .88), (.055, .045, .055), M['gold'], 16, 10)
    cube('Door lower inset', (0,-2.11,.57), (.53,.035,.55), green, .04)
    cube('Door upper inset', (0,-2.11,1.22), (.53,.035,.48), green, .04)
    for side in (-1,1):
        uv('Door nail head', (side*.39,-2.15,.31), (.025,.016,.025), M['gold'], 10, 8)
    # Two cross-paned windows with projecting sills and flower boxes.
    for x in (-1.45, 1.45):
        cube('Window frame', (x, -1.99, 1.54), (.88, .16, .93), trim, .05)
        cube('Window glass', (x, -2.08, 1.54), (.72, .04, .75), glass, .025)
        cube('Window mullion', (x, -2.12, 1.54), (.045, .04, .75), wood, .01)
        cube('Window crossbar', (x, -2.12, 1.54), (.72, .04, .045), wood, .01)
        cube('Flower box', (x, -2.2, 1.03), (.98, .31, .22), wood, .035)
        for j in range(5):
            px = x-.35+j*.17
            uv('Tiny blossoms', (px, -2.23, 1.2), (.09, .075, .075), (M['coral'], M['gold'], M['cream'])[j%3], 12, 8)
    # Striped canopy over the door.
    for i in range(9):
        x = -1.92+i*.48
        cube('Canvas awning stripe', (x, -2.27, 2.17), (.47, .77, .15), roof if i%2==0 else trim, .025)
        uv('Scalloped awning edge', (x, -2.65, 2.08), (.24, .11, .1), roof if i%2==0 else trim, 16, 8)
    # Chimney and an enamel post sign.
    cube('Stone chimney', (1.5, .7, 4.03), (.53, .64, 1.12), M['sand'], .08)
    cube('Chimney cap', (1.5, .7, 4.62), (.72, .78, .16), trim, .045)
    cyl('Mailbox post', (-2.75, -2.06, .88), .085, 1.65, wood, 14)
    cube('Red mailbox', (-2.75, -2.06, 1.72), (.65, .48, .48), roof, .12)
    cube('Mail slot', (-2.75, -2.32, 1.78), (.36, .035, .065), M['ink'], .015)
    cyl('Mailbox flag', (-2.43, -2.06, 1.76), .025, .38, M['gold'], 10)
    cube('Welcome step', (0, -2.28, .16), (1.5, .67, .27), M['sand'], .06)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'post_office.glb'), export_format='GLB', use_selection=False, export_apply=True)

def create_grocery():
    reset()
    wall, trim, roof = material('Buttercream siding','#E7D7B1'), M['cream'], M['green']
    wood, glass = M['wood'], M['glass']
    cube('Warm timber shop walls',(0,0,1.38),(4.9,3.8,2.75),wall,.13)
    for side in (-1,1):
        panel=cube('Sage shop roof',(side*1.18,0,3.12),(2.7,4.15,.22),roof,.06)
        panel.rotation_euler[1]=side*math.radians(36)
        for row in range(4):
            x=side*(.34+row*.28)
            for col in range(9):
                y=-1.72+col*.43+(row%2)*.2
                shingle=cube('Sage roof shingle',(x,y,3.82-row*.28),(.46,.39,.075),roof if (row+col)%4 else material('Mint shingle','#94A77B'),.035)
                shingle.rotation_euler[1]=side*math.radians(36)
    beam('Shop roof ridge',(0,-2.13,3.9),(0,2.13,3.9),.1,trim)
    for x in (-2.35,2.35):cube('Shop corner board',(x,-1.92,1.38),(.15,.15,2.65),trim)
    cube('Shop front sill',(0,-1.94,.18),(4.75,.13,.22),wood)
    cube('Shop entrance',(0,-2,.94),(.92,.14,1.7),wood,.08)
    cube('Shop door inset',(0,-2.09,.97),(.69,.04,1.43),M['green'],.06)
    cube('Door upper glass',(0,-2.12,1.38),(.49,.035,.43),glass,.025)
    uv('Door brass knob',(.28,-2.15,.82),(.05,.04,.05),M['gold'],14,10)
    for x in (-1.43,1.43):
        cube('Shop window frame',(x,-1.99,1.53),(.93,.16,1.05),trim,.055)
        cube('Shop window glass',(x,-2.08,1.53),(.76,.04,.86),glass,.025)
        cube('Shop window mullion',(x,-2.12,1.53),(.05,.04,.86),wood,.01)
        cube('Shop window crossbar',(x,-2.12,1.53),(.76,.04,.05),wood,.01)
        cube('Display counter',(x,-2.18,.94),(1.04,.34,.25),wood,.04)
        for i in range(3):
            jar=cyl('Window jam jar',(x-.28+i*.28,-2.2,1.2),.09,.2,(M['coral'],M['gold'],M['green_light'])[i],16)
            cyl('Jar lid',(x-.28+i*.28,-2.2,1.31),.095,.035,trim,16)
    for i in range(9):
        x=-1.92+i*.48
        cube('Green canvas awning',(x,-2.27,2.17),(.47,.77,.15),trim if i%2 else roof,.025)
        uv('Awning scallop',(x,-2.65,2.08),(.24,.11,.1),trim if i%2 else roof,16,8)
    # Hanging round shop sign on a timber bracket.
    beam('Hanging sign bracket',(1.35,-1.95,2.75),(1.85,-1.95,2.75),.055,wood)
    beam('Hanging sign chains',(1.62,-1.95,2.73),(1.62,-1.95,2.35),.025,M['gold'],8)
    cube('Hanging shop sign',(1.62,-1.95,2.15),(.82,.12,.42),M['cream'],.08)
    uv('Sign flower detail',(1.62,-2.025,2.16),(.1,.03,.1),M['coral'],12,8)
    cube('Shop chimney',(1.52,.7,4.03),(.53,.64,1.12),M['sand'],.08)
    cube('Shop chimney cap',(1.52,.7,4.62),(.72,.78,.16),trim,.045)
    for x in (-2.3,2.3):
        cube('Shop flower trough',(x,-2.14,.68),(.85,.3,.26),wood,.035)
        for i in range(4):
            px=x-.28+i*.18
            uv('Trough leaves',(px,-2.14,.9),(.1,.1,.12),M['green_light'],12,8)
            uv('Trough blooms',(px,-2.14,.98),(.07,.07,.065),(M['coral'],M['gold'])[i%2],12,8)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'grocery.glb'),export_format='GLB',use_selection=False,export_apply=True)

def create_lighthouse():
    reset()
    body, coral, trim, glass, wood = M['cream'], M['coral'], M['white'], M['glass'], M['wood']
    # Tapered shaft with broad painted bands and inset portholes.
    cyl('Tapered lighthouse', (0, 0, 2.26), 1.0, 4.5, body, 32, .68)
    for z, radius in ((.85,.89),(2.15,.81),(3.45,.73)):
        cyl('Coral painted band', (0, 0, z), radius, .3, coral, 32, radius-.035)
    for z, radius in ((1.35,.82),(2.75,.76),(3.8,.70)):
        for a in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4):
            x, y = math.sin(a)*radius, -math.cos(a)*radius
            uv('Blue porthole', (x,y,z), (.13,.07,.19), glass, 16, 12)
            cyl('Porthole rim', (x,y-.035,z), .17, .035, trim, 16)
    cyl('Gallery floor', (0,0,4.58), .98, .2, trim, 32)
    # Balcony posts around the lamp chamber.
    for i in range(24):
        a = math.tau*i/24
        x,y=math.sin(a)*.93,-math.cos(a)*.93
        cyl('Gallery baluster', (x,y,4.82), .025, .42, M['wood'], 8)
    bpy.ops.mesh.primitive_torus_add(major_radius=.95, minor_radius=.035, major_segments=32, minor_segments=8, location=(0,0,5.01))
    finish(bpy.context.object,'Balcony handrail',M['wood'],0)
    # Warm glass lantern room with cross mullions.
    cyl('Lantern base', (0,0,4.79), .68, .35, coral, 24)
    cyl('Golden lantern glass', (0,0,5.36), .57, .86, material('Lantern glow','#F6D47E',.28), 24)
    for a in range(8):
        theta=math.tau*a/8
        x,y=math.sin(theta)*.58,-math.cos(theta)*.58
        beam('Lantern frame', (x,y,4.99), (x,y,5.73), .035, trim, 8)
    cyl('Lantern cornice', (0,0,5.8), .72, .18, coral, 24)
    cone('Lighthouse roof', (0,0,6.15), .77, .68, coral, 16)
    uv('Roof finial', (0,0,6.53), (.12,.12,.18), M['gold'], 16, 10)
    # Arched entrance and stone landing.
    cube('Arched doorway surround', (0,-.72,.92), (.9,.16,1.55), wood, .12)
    cube('Door inset', (0,-.82,.88), (.68,.1,1.36), M['green'], .14)
    uv('Round door window', (0,-.89,1.34), (.15,.06,.15), glass, 16, 12)
    uv('Door brass knob', (.23,-.9,.82), (.045,.04,.045), M['gold'], 12, 8)
    cube('Lighthouse landing', (0,-1.03,.12), (1.65,.86,.24), M['sand'], .06)
    for x in (-.62,.62):
        cube('Landing bollard', (x,-1.31,.35), (.13,.13,.5), trim, .05)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'lighthouse.glb'), export_format='GLB', use_selection=False, export_apply=True)

def main():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    create_character('postie','#718C73','#55483E','bag')
    create_character('chen','#D98570','#57473E','artisan')
    create_character('he','#91A976','#805E43','shopkeeper')
    create_character('man','#7FA2A0','#675641','brush')
    create_post_office()
    create_grocery()
    create_lighthouse()
    print('Exported Blender models to', OUT)

main()
