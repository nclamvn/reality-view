"""Chuẩn bị mẫu xe mình (ca 04): "3D SUV Car" của Asuking (Sketchfab qua Objaverse, CC BY 4.0, uid dbde4520…).
Chạy bằng Python có bpy (Blender 5.x):  python pipeline/17_ego_car.py -- <vào.glb> viewer/ego.wasm
Việc làm: bỏ đĩa sàn trưng bày; gộp các mảnh vỏ xe (mẫu gốc bị cắt thành nhiều mảnh rời, mối nối hở làm vệt sọc) rồi hàn đỉnh trùng, sửa pháp tuyến, làm mượt theo góc;
đặt lại tên vật liệu để trang xem nhận ra (Paint, Trim, Glass, Taillight, Signallight, Headlight, Chrome); thay vành trắng phẳng bằng vành nhiều chấu sẫm màu;
gom mỗi bánh thành một nút có gốc ở tâm trục (WheelFL, WheelFR, WheelRL, WheelRR) để quay được; rút gọn lưới; xuất glTF nén Draco."""
import bpy, bmesh, sys, math, mathutils
src, dst = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
O = bpy.data.objects; M = bpy.data.materials
O.remove(O['Object_12'])                                     # đĩa sàn trưng bày
for o in [o for o in O if o.type == 'MESH']:                 # bỏ nút cha (xoay −90° của Sketchfab), giữ vị trí thế giới rồi áp biến đổi vào lưới
    mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = mathutils.Matrix.Identity(4)
for o in [o for o in O if o.type == 'EMPTY']: O.remove(o)
for o in list(O):
    if o.type == 'MESH' and len(o.data.polygons) == 0: O.remove(o)
def mat(name, col, rough, metal=0.0, emis=None, coat=0.0, alpha=1.0):
    if name in M: return M[name]                                  # cùng tên dùng chung một vật liệu (tên trùng sẽ thành Taillight.001 và trang xem không nhận ra)
    m = M.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if emis: b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = 1.0
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    return m
NEW = {'Material.001': mat('Paint', (0.82, 0.83, 0.85), 0.25, 0.3, coat=1.0),
       'Material.002': mat('Trim', (0.025, 0.027, 0.03), 0.55),
       'Material.003': mat('Glass', (0.02, 0.025, 0.03), 0.04, 0.6),
       'Material.014': mat('Glass', (0.02, 0.025, 0.03), 0.04, 0.6),
       'Material.005': mat('Taillight', (0.35, 0.02, 0.01), 0.3, emis=(0.6, 0.03, 0.01)),
       'Material.010': mat('Taillight', (0.35, 0.02, 0.01), 0.3, emis=(0.6, 0.03, 0.01)),
       'Material.011': mat('Taillight', (0.35, 0.02, 0.01), 0.3, emis=(0.6, 0.03, 0.01)),   # vỏ đèn gần như trùng mặt với dải đèn: gộp làm một dải sáng, tránh chập chờn
       'Material.008': mat('Headlight', (0.85, 0.88, 0.9), 0.1, emis=(0.5, 0.52, 0.55)),
       'Material.006': mat('Chrome', (0.75, 0.76, 0.78), 0.15, 1.0), 'Material.007': mat('Chrome', (0.75, 0.76, 0.78), 0.15, 1.0),
       'Material.012': mat('Diffuser', (0.04, 0.042, 0.045), 0.4, 0.5), 'Material.013': mat('Trim', (0.025, 0.027, 0.03), 0.55)}
SIG = mat('Signallight', (0.5, 0.25, 0.02), 0.3)
TIRE = mat('Tire', (0.02, 0.02, 0.022), 0.85); RIM = mat('Rim', (0.06, 0.065, 0.07), 0.35, 0.8); SPK = mat('RimSpoke', (0.55, 0.57, 0.6), 0.25, 1.0)
# phân loại vật
body, wheel_parts = [], []
for o in [o for o in O if o.type == 'MESH']:
    mn = o.data.materials[0].name
    if mn in ('Material.040', 'Material.042', 'Material.044', 'Material.047', 'Material.041', 'Material.043', 'Material.046', 'Material.048'): wheel_parts.append(o); continue
    o.data.materials[0] = NEW.get(mn, NEW['Material.002']); body.append(o)
# đèn xi nhan: phần đèn cam ở hai đầu dải đèn hậu (nếu có) giữ là Taillight; xi nhan trước lấy từ đèn pha cam cũ
# gộp vỏ: mọi mảnh dùng Paint thành một vật, hàn đỉnh, sửa pháp tuyến
def join(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); return bpy.context.view_layer.objects.active
def clean(o, ratio, merge=0.0008, ang=40):
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=merge); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    if ratio < 1: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
byMat = {}
for o in body: byMat.setdefault(o.data.materials[0].name, []).append(o)
parts = []
for name, objs in byMat.items():
    j = join(objs) if len(objs) > 1 else objs[0]; j.name = 'Body_' + name
    if name in ('Taillight', 'Headlight', 'Signallight'):          # đèn nằm sát vỏ: đẩy ra ngoài 2 mm theo pháp tuyến để không chập chờn với lớp sơn bên dưới
        bm = bmesh.new(); bm.from_mesh(j.data); bm.normal_update()
        for v in bm.verts: v.co += v.normal * 0.0014
        bm.to_mesh(j.data); bm.free()
    n = len(j.data.polygons); clean(j, min(1.0, 60000 / n) if name == 'Paint' else min(1.0, 20000 / n), ang=40 if name != 'Glass' else 60); parts.append(j)
# bánh: tâm theo cặp (lốp + vành)
cents = {}
for o in wheel_parts:
    c = sum((o.matrix_world @ mathutils.Vector(v) for v in o.bound_box), mathutils.Vector()) / 8
    key = (round(c.y, 1), 'R' if c.x < -1.7 else 'L'); cents.setdefault(key, []).append((o, c))
ys = sorted({k[0] for k in cents}); front_y = ys[0]                 # mũi xe ở phía −Y của mẫu gốc
root = bpy.data.objects.new('EgoCar', None); bpy.context.scene.collection.objects.link(root)
for p in parts: p.parent = root
for (y, side), lst in cents.items():
    tire = max(lst, key=lambda q: q[0].dimensions.x)[0]; c = sum((q[1] for q in lst), mathutils.Vector()) / len(lst); c.x = tire.matrix_world.translation.x + sum(((tire.matrix_world @ mathutils.Vector(v)).x for v in tire.bound_box)) / 8 - tire.matrix_world.translation.x
    R = max(tire.dimensions.y, tire.dimensions.z) / 2; W = tire.dimensions.x
    name = 'Wheel' + ('F' if y == front_y else 'R') + side; piv = bpy.data.objects.new(name, None); piv.location = c; piv.parent = root; bpy.context.scene.collection.objects.link(piv)
    for o, _ in lst: O.remove(o)
    outer = 1 if c.x > -1.7 else -1                                  # mặt ngoài của bánh hướng ra xa tâm xe (x = −1,7)
    bm = bmesh.new()
    def cyl(r, h, x0, seg, m):
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h); vs = g['verts']
        bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.pi / 2, 3, 'Y')); bmesh.ops.translate(bm, verts=vs, vec=(x0, 0, 0))
        for f in {f for v in vs for f in v.link_faces}: f.material_index = m
    def torus(R0, r0, x0, m, seg=48, sides=12):
        vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; ring = []
            for j in range(sides):
                b = 2 * math.pi * j / sides; rr = R0 + r0 * math.cos(b); ring.append(bm.verts.new((x0 + r0 * 1.15 * math.sin(b), rr * math.cos(a), rr * math.sin(a))))
            vs.append(ring)
        for i in range(seg):
            for j in range(sides):
                f = bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sides], vs[i][(j + 1) % sides])); f.material_index = m
    # lốp: xuyến dẹt; vành: đĩa sâu sẫm màu, 10 chấu kim loại sáng xếp đôi, nắp giữa
    torus(R * 0.78, R * 0.22, 0, 0)
    cyl(R * 0.62, W * 0.7, 0, 48, 1)
    for k in range(5):
        for dk in (-0.11, 0.11):
            a = 2 * math.pi * k / 5 + dk; g = bmesh.ops.create_cube(bm, size=1.0); vs = g['verts']
            bmesh.ops.scale(bm, verts=vs, vec=(W * 0.08, R * 0.06, R * 0.56)); bmesh.ops.translate(bm, verts=vs, vec=(outer * W * 0.36, 0, R * 0.3))
            bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(a, 3, 'X'))
            for f in {f for v in vs for f in v.link_faces}: f.material_index = 2
    cyl(R * 0.12, W * 0.08, outer * W * 0.38, 24, 2)
    me = bpy.data.meshes.new(name + '_m'); bm.to_mesh(me); bm.free()
    for m in (TIRE, RIM, SPK): me.materials.append(m)
    w = bpy.data.objects.new(name + '_geo', me); bpy.context.scene.collection.objects.link(w); w.parent = piv
    for p in me.polygons: p.use_smooth = True
# đổi sang trục glTF: không cần, bộ xuất tự đổi +Z lên thành +Y lên
bpy.ops.export_scene.gltf(filepath=dst.replace('.wasm', '.glb'), export_format='GLB', export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_apply=True)
import os; os.replace(dst.replace('.wasm', '.glb'), dst)
print('xong', dst, os.path.getsize(dst), 'mặt', sum(len(o.data.polygons) for o in O if o.type == 'MESH'), [o.name for o in O if o.name.startswith('Wheel') and o.type == 'EMPTY'])
