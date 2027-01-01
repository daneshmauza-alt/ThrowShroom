"""ThrowShroom Day 4: original toy animals. Run inside one Blender process.
Blender authoring: Z up, front -Y. AnimalParts: Roblox Y up, feet at Y=0, front +Z.
CPU only. No Studio/upload/project integration.
"""
import bpy, math, json, os, sys, traceback
from mathutils import Vector, Matrix, Euler
from pathlib import Path

ROOT = Path(r"D:\RobloxProjects\ThrowShroom")
OUT = ROOT / "assets/day4/animals"
EXPORT = ROOT / "assets/day4/exports/animals"
PREVIEW = ROOT / "assets/day4/previews/animals"
RIG = ROOT / "assets/day4/scripts/animal_rig.py"
for p in (OUT, EXPORT, PREVIEW): p.mkdir(parents=True, exist_ok=True)

SPECIES = [
 ("Rabbit","Common","hopper"),("Squirrel","Common","quadruped"),("Mouse","Common","quadruped"),
 ("Duck","Common","bird"),("Chick","Common","bird"),("Frog","Common","hopper"),
 ("Fox","Uncommon","quadruped"),("Hedgehog","Uncommon","quadruped"),("Raccoon","Uncommon","quadruped"),
 ("Turtle","Uncommon","quadruped"),("Beaver","Uncommon","quadruped"),("Deer","Uncommon","quadruped"),
 ("RedPanda","Rare","quadruped"),("Otter","Rare","quadruped"),("Owl","Rare","bird"),
 ("Badger","Rare","quadruped"),("Capybara","Rare","quadruped"),("Koala","Rare","quadruped"),
 ("Peacock","Epic","bird"),("Axolotl","Epic","quadruped"),("ArcticFox","Epic","quadruped"),
 ("SnowLeopard","Epic","quadruped"),("MiniDragon","Epic","dragon"),("SpiritDeer","Epic","quadruped"),
 ("MoonRabbit","Legendary","hopper"),("ForestGuardian","Legendary","quadruped"),
 ("MushroomDragon","Legendary","dragon"),("CrystalFox","Legendary","quadruped"),
 ("GoldenStag","Legendary","quadruped"),("AncientSproutBeast","Legendary","quadruped")]
PALETTES = {
 "Rabbit":(0xD9C6A5,0xF1E6D1),"Squirrel":(0xB96B3F,0xF2C391),"Mouse":(0x9D9290,0xE8C9BD),
 "Duck":(0xF2CD55,0xFFF1AE),"Chick":(0xF7D65C,0xFFF0A0),"Frog":(0x69A95B,0xB7D98B),
 "Fox":(0xD87942,0xF4DEC2),"Hedgehog":(0x76513B,0xDDB995),"Raccoon":(0x858789,0xD8D4CB),
 "Turtle":(0x54855A,0x94AF64),"Beaver":(0x80553D,0xB98C64),"Deer":(0xB78351,0xEACCA2),
 "RedPanda":(0xB95638,0xF2D5B6),"Otter":(0x725044,0xC9A181),"Owl":(0x9B704B,0xE9C99C),
 "Badger":(0x6F7270,0xE4E0D5),"Capybara":(0x9C714C,0xC79C6F),"Koala":(0x929B9E,0xD9DEDC),
 "Peacock":(0x287F85,0x56A49B),"Axolotl":(0xE99DA9,0xFFD0D0),"ArcticFox":(0xE2ECEA,0xFFFFFF),
 "SnowLeopard":(0xBFC6C8,0xEFF0E9),"MiniDragon":(0x7864A8,0xB5A0D1),"SpiritDeer":(0x79AFA5,0xCDE2C5),
 "MoonRabbit":(0xD8D2E9,0xF4E9FF),"ForestGuardian":(0x607B50,0xA9BC79),"MushroomDragon":(0x985D6D,0xE7B9A1),
 "CrystalFox":(0x8AB5D5,0xDAECF5),"GoldenStag":(0xD1A449,0xF5DB87),"AncientSproutBeast":(0x69794D,0xB4B879)}
DARK=0x29262A; PINK=0xEF9FA2; LEAF=0x6DAA50; LIGHTLEAF=0xA7CF62; STEM=0x69834C
RIG_FN=None
if RIG.exists():
    try:
        import importlib.util
        spec=importlib.util.spec_from_file_location("animal_rig",str(RIG)); mod=importlib.util.module_from_spec(spec)
        source=RIG.read_text(encoding="utf-8").replace("        b.use_relative_scale = True\n","")
        source=source.replace("body_c + Vector((0, -size * 0.35, 0)), None)","body_c + Vector((0, size * 0.35, 0)), None)")
        exec(compile(source,str(RIG),"exec"),mod.__dict__)
        RIG_FN=getattr(mod,"rig_animal",None)
    except Exception: traceback.print_exc()

def srgb(h):
    return tuple(((h>>s)&255)/255 for s in (16,8,0))
def rgba(h): return (*srgb(h),1)
def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for d in list(bpy.data.materials): bpy.data.materials.remove(d)
def mat(h):
    n=f"Toy_{h:06X}"; m=bpy.data.materials.get(n)
    if not m:
        m=bpy.data.materials.new(n); m.diffuse_color=rgba(h); m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=rgba(h); bs.inputs['Roughness'].default_value=.58
    return m
def finish(o,name,h,bone,bevel=.08):
    o.name=name; o.data.materials.append(mat(h)); o["bone"]=bone
    if o.type=='MESH':
        if bevel:
            mod=o.modifiers.new("Soft toy edges","BEVEL"); mod.width=bevel; mod.segments=2
        for p in o.data.polygons: p.use_smooth=True
    return o
def box(name,loc,size,h,bone='Body',bevel=.10,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.rotation_euler=tuple(math.radians(v) for v in rot)
    return finish(o,name,h,bone,min(bevel,min(size)*.35))
def ball(name,loc,size,h,bone='Body',rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=loc)
    o=bpy.context.object; o.scale=tuple(v/2 for v in size); o.rotation_euler=tuple(math.radians(v) for v in rot)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,h,bone,0)
def cyl(name,loc,size,h,bone='Body',rot=(0,0,0),vertices=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=size[0]/2,depth=size[2],location=loc)
    o=bpy.context.object; o.scale.y=size[1]/size[0]; o.rotation_euler=tuple(math.radians(v) for v in rot)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,h,bone,.04)
def cone(name,loc,size,h,bone='Body',rot=(0,0,0),vertices=12):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=size[0]/2,radius2=0,depth=size[2],location=loc)
    o=bpy.context.object; o.rotation_euler=tuple(math.radians(v) for v in rot)
    return finish(o,name,h,bone,.025)
def rod(name,a,b,r,h,bone):
    a,b=Vector(a),Vector(b); o=cyl(name,(a+b)/2,(r*2,r*2,(b-a).length),h,bone)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o

def eyes(head_y,head_z,width,scale=1):
    for s in (-1,1):
        ball(f"Eye_{s}",(s*width,head_y-.34*scale,head_z+.10*scale),(.23*scale,.13*scale,.29*scale),DARK,'Head')
        ball(f"EyeGlint_{s}",(s*width-.035*scale,head_y-.407*scale,head_z+.17*scale),(.065*scale,.035*scale,.075*scale),0xFFFFFF,'Head')
        ball(f"Cheek_{s}",(s*(width+.03),head_y-.30*scale,head_z-.17*scale),(.23*scale,.07*scale,.13*scale),PINK,'Head')
def quadruped(name,base,cream):
    ball("Body",(0,.18,1.25),(1.75,2.35,1.65),base)
    ball("Chest",(0,-.58,1.65),(1.48,1.32,1.50),base)
    ball("Head",(0,-1.05,2.30),(1.58,1.45,1.42),base,'Head')
    ball("Muzzle",(0,-1.77,2.08),(1.00,.48,.60),cream,'Head')
    ball("Nose",(0,-2.035,2.18),(.28,.16,.22),DARK,'Head')
    eyes(-1.54,2.42,.43)
    for x,bone in ((-.60,'LegFL'),(.60,'LegFR'),(-.60,'LegBL'),(.60,'LegBR')):
        y=-.60 if 'F' in bone else .98
        box(bone,(x,y,.61),(.48,.56,1.20),base,bone)
        ball(bone+"Paw",(x,y-.10,.18),(.62,.80,.36),cream,bone)
    ball("Tail",(0,1.46,1.45),(.64,.68,.65),cream,'Tail')

def bird(name,base,cream,duck=False):
    ball("Body",(0,.1,1.25),(1.60,1.75,1.90),base)
    ball("Head",(0,-.48,2.45),(1.52,1.35,1.40),base,'Head')
    for s,bone in ((-1,'WingL'),(1,'WingR')):
        ball(bone,(s*.78,.12,1.43),(.42,1.36,1.18),cream,bone,rot=(0,0,s*12))
    for s in (-1,1):
        rod("Leg"+str(s),(s*.40,0,.55),(s*.40,0,.12),.11,0xD9953E,'LegFL' if s<0 else 'LegFR')
        ball("Foot"+str(s),(s*.40,-.25,.10),(.58,.72,.20),0xD9953E,'LegFL' if s<0 else 'LegFR')
    if duck: box("Bill",(0,-1.27,2.24),(1.02,.75,.30),0xE59B3F,'Head',.10)
    else: cone("Beak",(0,-1.24,2.29),(.55,.40,.68),0xE7A23D,'Head',rot=(90,0,0),vertices=4)
    eyes(-1.04,2.56,.43,.90)
    cone("TailFan",(0,1.10,1.60),(1.18,.5,.90),base,'Tail',rot=(-50,0,0),vertices=5)

def hopper(name,base,cream,frog=False):
    ball("Body",(0,.28,1.05),(1.65,1.80,1.65),base)
    ball("Head",(0,-.65,2.12),(1.72,1.45,1.35),base,'Head')
    if frog:
        for s in (-1,1):
            ball("EyeMound",(s*.55,-.70,2.75),(.65,.62,.64),base,'Head')
            ball("Eye",(s*.55,-1.02,2.79),(.27,.15,.31),DARK,'Head')
            ball("Glint",(s*.55-.03,-1.10,2.88),(.07,.04,.08),0xFFFFFF,'Head')
            ball("HindLeg",(s*.78,.60,.62),(.80,1.35,.78),base,'LegBL' if s<0 else 'LegBR')
            ball("Foot",(s*.72,-.10,.15),(.65,1.1,.30),cream,'LegFL' if s<0 else 'LegFR')
        ball("Belly",(0,-.55,1.02),(1.10,.40,.90),cream)
    else:
        for s in (-1,1):
            ball("Ear",(s*.45,-.55,3.24),(.52,.48,1.72),base,'Head',rot=(0,s*-8,0))
            ball("InnerEar",(s*.45,-.80,3.28),(.27,.10,1.25),PINK,'Head')
            ball("HindLeg",(s*.62,.70,.62),(.73,1.14,.85),base,'LegBL' if s<0 else 'LegBR')
            ball("Foot",(s*.58,-.12,.18),(.58,1.20,.36),cream,'LegFL' if s<0 else 'LegFR')
        eyes(-1.24,2.24,.47,.9); ball("Nose",(0,-1.42,2.00),(.22,.15,.18),PINK,'Head'); ball("Tail",(0,1.27,1.05),(.64,.64,.64),cream,'Tail')

def dragon(name,base,cream):
    quadruped(name,base,cream)
    for s,bone in ((-1,'WingL'),(1,'WingR')):
        # broad triangular membrane, actual silhouette rather than a recolour
        verts=[(s*.65,.15,1.80),(s*2.05,.60,2.85),(s*1.65,.90,1.20),(s*.65,.85,1.25)]
        mesh=bpy.data.meshes.new("WingMembrane"); mesh.from_pydata(verts,[],[(0,1,2,3)]); mesh.update()
        o=bpy.data.objects.new(bone,mesh); bpy.context.collection.objects.link(o); finish(o,bone,cream,bone,0)
        sol=o.modifiers.new("Toy membrane thickness","SOLIDIFY"); sol.thickness=.10
        be=o.modifiers.new("Soft membrane","BEVEL"); be.width=.06; be.segments=2
    for y,z in ((.8,2.0),(.25,2.1),(-.30,2.1)): cone("BackSpike",(0,y,z),(.36,.36,.65),cream,'Body')
    cone("HornL",(-.45,-.90,3.10),(.28,.28,.75),cream,'Head',rot=(0,-15,0))
    cone("HornR",(.45,-.90,3.10),(.28,.28,.75),cream,'Head',rot=(0,15,0))

def features(name,base,cream):
    if name in ("Rabbit","MoonRabbit","Frog"): return
    if name=="Squirrel":
        ball("PlumeTail",(0,1.68,2.05),(1.20,1.15,2.65),base,'Tail',rot=(18,0,0)); ball("TailTip",(0,1.62,3.17),(.88,.86,.82),cream,'Tail')
        for s in (-1,1): cone("Ear",(s*.47,-.99,3.06),(.48,.35,.67),base,'Head')
    elif name=="Mouse":
        for s in (-1,1): ball("RoundEar",(s*.60,-.90,2.95),(.83,.38,.83),PINK,'Head')
        rod("LongTail",(0,1.45,1.2),(0,2.50,.70),.10,PINK,'Tail'); rod("TailTip",(0,2.50,.70),(.65,2.85,.55),.08,PINK,'Tail')
    elif name in ("Duck","Chick"): return
    elif name in ("Fox","ArcticFox","CrystalFox"):
        for s in (-1,1): cone("PointEar",(s*.48,-.96,3.13),(.65,.52,1.05),base,'Head')
        ball("BrushTail",(.15,1.88,1.65),(1.02,2.10,1.00),base,'Tail',rot=(-28,0,0)); ball("TailTip",(.15,2.62,1.25),(.95,.83,.92),cream,'Tail')
    elif name=="Hedgehog":
        for y in (-.1,.45,1.0):
            for x in (-.58,0,.58): cone("Quill",(x,y,2.08),(.38,.38,.82),0x574238,'Body',rot=(0,x*20,0))
    elif name=="Raccoon":
        for s in (-1,1): ball("Mask",(s*.43,-1.66,2.47),(.60,.18,.45),DARK,'Head')
        for i in range(3): cyl("TailRing",(0,1.46+i*.26,1.45),(.67-i*.08,.67-i*.08,.16),DARK if i%2==0 else cream,'Tail',rot=(90,0,0))
        for s in (-1,1): cone("Ear",(s*.48,-.98,3.03),(.48,.4,.63),DARK,'Head')
    elif name=="Turtle":
        ball("Shell",(0,.30,1.54),(1.98,2.45,1.30),0x587947)
        for x,y in ((0,.25),(-.52,.15),(.52,.15),(0,.80),(-.45,.8),(.45,.8)): cyl("ShellPlate",(x,y,2.14),(.58,.58,.08),cream,'Body',vertices=6)
        ball("Tail",(0,1.53,.98),(.35,.65,.32),base,'Tail')
    elif name=="Beaver":
        ball("PaddleTail",(0,1.93,.62),(1.22,2.0,.32),0x624232,'Tail')
        for s in (-1,1): box("Incisor",(s*.14,-2.05,1.91),(.23,.16,.39),0xFFF2C7,'Head',.025)
        for s in (-1,1): ball("Ear",(s*.55,-.82,2.92),(.48,.30,.48),base,'Head')
    elif name in ("Deer","SpiritDeer","GoldenStag","ForestGuardian"):
        for s in (-1,1): ball("Ear",(s*.75,-.94,2.93),(.72,.32,.40),base,'Head',rot=(0,s*25,s*15))
        if name!="Deer" or True:
            for s in (-1,1):
                rod("Antler",(s*.42,-.80,2.92),(s*.65,-.64,3.82),.09,cream,'Head')
                rod("AntlerBranch",(s*.57,-.71,3.38),(s*1.02,-.69,3.66),.075,cream,'Head')
                rod("AntlerTine",(s*.66,-.64,3.67),(s*.86,-.60,4.08),.065,cream,'Head')
        for x,y in ((-.72,.3),(.72,.5),(-.65,.9),(.65,1.0)): ball("Spot",(x,y,1.72),(.18,.25,.20),cream)
    elif name=="RedPanda":
        for s in (-1,1): cone("Ear",(s*.52,-.92,3.08),(.64,.45,.65),DARK,'Head'); ball("EyePatch",(s*.43,-1.65,2.43),(.52,.16,.40),cream,'Head')
        ball("RingTail",(0,1.95,1.5),(.95,2.2,.85),base,'Tail')
        for y in (1.45,1.9,2.35): cyl("TailBand",(0,y,1.5),(.98,.98,.16),cream,'Tail',rot=(90,0,0))
    elif name=="Otter":
        rod("ThickTail",(0,1.42,1.1),(0,2.55,.48),.30,base,'Tail'); ball("Chin",(0,-1.86,1.95),(.66,.25,.35),cream,'Head')
        for s in (-1,1): ball("Ear",(s*.58,-.88,2.88),(.40,.25,.40),base,'Head')
    elif name=="Owl":
        for s in (-1,1):
            ball("FaceDisk",(s*.43,-1.08,2.52),(.88,.25,1.02),cream,'Head'); ball("BigEye",(s*.43,-1.25,2.59),(.40,.16,.43),DARK,'Head')
            cone("EarTuft",(s*.55,-.44,3.19),(.46,.40,.73),base,'Head')
        cone("Beak",(0,-1.35,2.30),(.40,.30,.50),0xD7A447,'Head',rot=(90,0,0),vertices=4)
    elif name=="Badger":
        for s in (-1,1): ball("HeadStripe",(s*.38,-1.70,2.55),(.24,.12,1.00),DARK,'Head',rot=(0,s*-16,0))
        for s in (-1,1): ball("Ear",(s*.54,-.88,2.91),(.43,.25,.43),DARK,'Head')
    elif name=="Capybara":
        box("SquareMuzzle",(0,-1.79,2.18),(1.14,.60,.70),cream,'Head',.18)
        for s in (-1,1): ball("Ear",(s*.52,-.78,2.98),(.42,.30,.43),base,'Head')
    elif name=="Koala":
        for s in (-1,1): ball("FluffyEar",(s*.77,-.86,2.83),(.85,.48,.94),base,'Head'); ball("EarInner",(s*.77,-1.12,2.83),(.54,.12,.62),PINK,'Head')
        ball("BigNose",(0,-2.03,2.20),(.49,.25,.57),DARK,'Head')
    elif name=="Peacock":
        for i in range(7):
            a=math.radians(-65+i*130/6); x=math.sin(a)*1.55; z=2.05+math.cos(a)*1.4
            ball("TailPlume",(x,1.10,z),(.68,.28,1.85),0x377E63,'Tail',rot=(0,-math.degrees(a),0))
            ball("TailEye",(x, .91,z+.38),(.35,.10,.43),0xD8B64C,'Tail')
        for x in (-.18,0,.18): rod("Crest",(x,-.42,3.05),(x*1.6,-.42,3.52),.035,base,'Head')
    elif name=="Axolotl":
        for s in (-1,1):
            for i in range(3): rod("ExternalGill",(s*.68,-.76,2.55-i*.24),(s*1.22,-.63,2.95-i*.26),.09,0xC85C84,'Head')
        ball("LongTail",(0,1.92,1.12),(1.02,2.18,.65),base,'Tail')
    elif name=="SnowLeopard":
        ball("ThickTail",(0,1.92,1.32),(.90,2.18,.83),base,'Tail')
        for x,y,z in ((-.72,-.2,1.65),(.73,.4,1.52),(-.70,.8,1.40),(.52,1.1,1.75),(-.48,-1.55,2.65),(.52,-1.50,2.31)):
            cyl("Rosette",(x,y,z),(.27,.27,.055),DARK,'Head' if y< -1 else 'Body',rot=(0,90,0))
        for s in (-1,1): ball("Ear",(s*.52,-.89,2.94),(.48,.32,.48),base,'Head')
    elif name in ("MiniDragon","MushroomDragon"): return
    elif name=="MoonRabbit": pass

def legendary(name,cream):
    if name=="MoonRabbit":
        cyl("MoonHalo",(0,.0,3.75),(1.38,1.38,.12),0xF5DA79,'Head',rot=(90,0,0),vertices=24)
        ball("HaloCut",(0,-.08,3.92),(1.06,1.05,.18),0xD8D2E9,'Head')
    if name=="CrystalFox":
        for x,y,z in ((-.55,.0,2.05),(0,.45,2.22),(.55,.75,2.03)): cone("BackCrystal",(x,y,z),(.42,.42,.92),0x9BE4EF,'Body',rot=(0,x*20,0),vertices=5)
        cone("ForeheadCrystal",(0,-1.1,3.05),(.28,.28,.66),0xD5F4F2,'Head',vertices=5)
    if name=="GoldenStag":
        ball("ChestSun",(0,-1.21,1.75),(.53,.16,.58),0xFFEAA0)

def briar(name):
    # Species-aware growth anchors and forms. Every variant has stems, leaves and a cap.
    tall = name in ("Peacock","Owl","Duck","Chick")
    z = 3.15 if tall else (3.05 if name not in ("Frog","Mouse","Turtle") else 2.65)
    rod("BriarStem",(0,.25,1.95),(0,.25,z),.085,STEM,'Body')
    for s in (-1,1):
        o=ball("BriarLeaf",(s*.34,.25,z-.43),(.74,.34,.18),LEAF,'Body',rot=(0,s*-24,s*15))
        rod("LeafVein",(0,.25,z-.43),(s*.57,.25,z-.30),.025,LIGHTLEAF,'Body')
    cyl("MushroomStem",(0,.25,z),(.25,.25,.62),0xF4DFC0,'Body')
    ball("MushroomCap",(0,.25,z+.33),(1.18,1.08,.48),0xD66B4E,'Body')
    for x,y in ((-.28,.08),(.26,.31),(.12,-.08)): ball("CapSpot",(x,y,z+.54),(.18,.18,.07),0xFFE8C4,'Body')
    if name in ("Deer","SpiritDeer","GoldenStag","ForestGuardian","AncientSproutBeast"):
        for s in (-1,1):
            rod("AntlerVine",(s*.63,-.64,3.32),(s*.92,-.56,3.62),.055,LEAF,'Head')
            ball("AntlerLeaf",(s*1.02,-.56,3.72),(.52,.26,.17),LIGHTLEAF,'Head',rot=(0,s*30,0))
    if name in ("MiniDragon","MushroomDragon"):
        for s in (-1,1): ball("WingSprout",(s*1.50,.70,2.33),(.63,.30,.18),LEAF,'WingL' if s<0 else 'WingR',rot=(0,s*25,0))
    if name in ("Turtle","Hedgehog","AncientSproutBeast"):
        for x in (-.5,.5):
            rod("SideStem",(x,.5,1.90),(x,.5,2.75),.06,STEM,'Body'); ball("SideCap",(x,.5,2.78),(.70,.65,.32),0xE8B84E,'Body')
    if name in ("Axolotl","Frog"):
        for s in (-1,1): ball("GillLeaf",(s*.98,-.60,2.85),(.55,.24,.16),LIGHTLEAF,'Head',rot=(0,s*30,0))

def apply_studs(name):
    # One restrained stud row makes these ThrowShroom toys, not generic balloon animals.
    for x in (-.43,0,.43): cyl("BackStud",(x,.35,2.055),(.22,.22,.09),0xFFFFFF if name=="ArcticFox" else PALETTES[name][1],'Body',vertices=12)

def roblox_parts():
    # Coordinate conversion is proper rotation: (x,y,z) Blender -> (x,z,-y) Roblox.
    conv=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
    result=[]
    for o in sorted([q for q in bpy.context.scene.objects if q.type=='MESH'],key=lambda q:q.name):
        bpy.context.view_layer.update(); deps=bpy.context.evaluated_depsgraph_get(); eo=o.evaluated_get(deps)
        mesh=eo.to_mesh(); vs=[eo.matrix_world@v.co for v in mesh.vertices]
        lo=Vector(tuple(min(v[i] for v in vs) for i in range(3))); hi=Vector(tuple(max(v[i] for v in vs) for i in range(3)))
        center=(lo+hi)/2; size=hi-lo; rot=(conv@eo.matrix_world.to_3x3()).to_euler('XYZ')
        dims=(size.x,size.z,size.y)
        # Primitive classification supports the Part recipe; complex custom membranes use Block envelopes.
        shape='Ball' if o.name.startswith(('Body','Head','Muzzle','Tail','Ear','Eye','Cheek','Shell','Plume','Brush','Thick','Paddle','Long','Round','Fluffy','Big','Mask','Belly','Hind','Foot','Paw','Gill','WingSprout')) else 'Block'
        if o.name.startswith(('Leg','Antler','BriarStem','LeafVein','ExternalGill','Crest','ThickTail','LongTail')): shape='Cylinder'
        result.append({"name":o.name,"size":[round(v,4) for v in dims],"position":[round(center.x,4),round(center.z,4),round(-center.y,4)],"color":[round(c,5) for c in o.data.materials[0].diffuse_color[:3]],"rotation":[round(math.degrees(v),3) for v in rot],"shape":shape})
        eo.to_mesh_clear()
    return result

def setup_render():
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=True
    sc.render.resolution_x=384; sc.render.resolution_y=384; sc.render.resolution_percentage=100
    sc.world.color=(.16,.16,.16)
    bpy.ops.object.camera_add(location=(6,-9,5.5)); cam=bpy.context.object; cam.name='PreviewCamera'; cam.rotation_euler=(Vector((0,0,1.8))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=6.3; sc.camera=cam
    for loc,energy,size in (((-3,-4,7),500,5),((4,-1,5),350,4),((0,4,6),400,3)):
        bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.data.energy=energy; l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(Vector((0,0,1.5))-l.location).to_track_quat('-Z','Y').to_euler()

def build_one(name,rarity,family,variant):
    clear(); base,cream=PALETTES[name]
    if family=='bird': bird(name,base,cream,name=='Duck')
    elif family=='hopper': hopper(name,base,cream,name=='Frog')
    elif family=='dragon': dragon(name,base,cream)
    else: quadruped(name,base,cream)
    features(name,base,cream); legendary(name,cream); apply_studs(name)
    if variant=='Briar': briar(name)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    rig_status='not_available'
    if RIG_FN:
        try: RIG_FN(meshes,family); rig_status='integrated'
        except Exception as e: rig_status='failed: '+str(e); traceback.print_exc()
    recipe=roblox_parts()
    key=f"{name}_{variant}"; blend=OUT/f"{key}.blend"; fbx=EXPORT/f"{key}.fbx"; png=PREVIEW/f"{key}.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.export_scene.fbx(filepath=str(fbx),use_selection=False,apply_unit_scale=True,axis_forward='-Z',axis_up='Y',object_types={'MESH','ARMATURE'},add_leaf_bones=False)
    setup_render(); sc=bpy.context.scene; sc.render.filepath=str(png); bpy.ops.render.render(write_still=True)
    tris=0
    for o in meshes:
        if o.name in bpy.data.objects:
            eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=eo.to_mesh(); me.calc_loop_triangles(); tris+=len(me.loop_triangles); eo.to_mesh_clear()
    return {"species":name,"rarity":rarity,"family":family,"variant":variant,"blend":str(blend.relative_to(ROOT)),"fbx":str(fbx.relative_to(ROOT)),"preview":str(png.relative_to(ROOT)),"parts":len(recipe),"triangles":tris,"rig":rig_status}

def main():
    entries=[]; parts={}; failures=[]
    for name,rarity,family in SPECIES:
        parts[name]={}
        for variant in ('Wild','Briar'):
            try:
                print(f"BUILD {name} {variant}",flush=True); e=build_one(name,rarity,family,variant); entries.append(e)
                # Re-open the authored data before adding render-only camera and lights: recipe was captured pre-render.
                parts[name][variant]=None
            except Exception as ex:
                failures.append(f"{name}_{variant}: {ex}"); traceback.print_exc()
    # Recipe collection is repeated cheaply from saved blend files, ensuring exact final geometry.
    for name,_,_ in SPECIES:
        for variant in ('Wild','Briar'):
            bpy.ops.wm.open_mainfile(filepath=str(OUT/f"{name}_{variant}.blend")); parts[name][variant]=roblox_parts()
    manifest={"title":"ThrowShroom Day 4 Animals","speciesCount":len(SPECIES),"appearanceCount":len(entries),"blender":bpy.app.version_string,"renderEngine":"Cycles CPU","coordinateContract":{"blender":"Z up, front -Y","roblox":"Y up, foot origin, front +Z"},"rigModuleFound":RIG.exists(),"appearances":entries,"failures":failures,"visualInspection":"required; generated previews are not self-certified"}
    for path,data in ((ROOT/'assets/day4/AnimalParts.json',parts),(OUT/'manifest.json',manifest),(EXPORT/'manifest.json',manifest)):
        path.write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(json.dumps({"complete":len(entries),"failures":failures},indent=2),flush=True)
    if failures: raise RuntimeError(f"{len(failures)} appearances failed")
if __name__=='__main__': main()
