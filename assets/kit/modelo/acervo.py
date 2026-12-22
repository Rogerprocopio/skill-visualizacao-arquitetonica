"""Modelos CC0 (Poly Haven): importa, reduz e guarda em cache como Malhas. Rodar uma vez: python modelo/acervo.py"""
import json, os, pickle, sys
import numpy as np
AQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "acervo"); CACHE = os.path.join(AQ, "cache.pkl")
# modelo -> {objeto: triangulos alvo}
ALVO = {
 "mid_century_lounge_chair": {"mid_century_lounge_chair": 6148}, "modern_arm_chair_01": {"modern_arm_chair_01": 5000},
 "dining_chair_02": {"dining_chair_02": 4500}, "modern_ceiling_lamp_01": {"modern_ceiling_lamp_01": 3000},
 "modern_coffee_table_01": {"modern_coffee_table_01": 3000}, "side_table_01": {"side_table_01": 2000},
 "modern_wooden_cabinet": {"modern_wooden_cabinet_body": 6000, "modern_wooden_cabinet_door_l": 2200, "modern_wooden_cabinet_door_r": 2200},
 "potted_plant_01": {"potted_plant_01_leaves": 16000, "potted_plant_01_pebbles": 1200, "potted_plant_01_pot": 1500, "potted_plant_01_stem": 1500},
 "potted_plant_02": {"potted_plant_02_dirt": 500, "potted_plant_02_leaves": 7000, "potted_plant_02_pot": 1500},
 "potted_plant_04": {"potted_plant_04_dirt": 200, "potted_plant_04_ground": 200, "potted_plant_04_plant": 2200, "potted_plant_04_pot": 900},
 "pachira_aquatica_01": {"pachira_aquatica_01_bark_d": 1800, "pachira_aquatica_01_leaves_d": 14000, "pachira_aquatica_01_bark_c": 1500, "pachira_aquatica_01_leaves_c": 9000},
 "anthurium_botany_01": {"anthurium_botany_01_a": 6500, "anthurium_botany_01_b": 5500, "anthurium_botany_01_c": 4000},
 "calathea_orbifolia_01": {"calathea_orbifolia_01_a": 4500, "calathea_orbifolia_01_b": 2800, "calathea_orbifolia_01_c": 2800},
 "fern_02": {"fern_02_a": 784, "fern_02_b": 2384, "fern_02_c": 2248, "fern_02_d": 816},
 "periwinkle_plant": {"periwinkle_plant_01_LOD0": 3500, "periwinkle_plant_03_LOD0": 2200},
 "ceramic_vase_01": {"ceramic_vase_01": 1400}, "ceramic_vase_02": {"ceramic_vase_02": 1400}, "ceramic_vase_04": {"ceramic_vase_04": 1400},
 "wine_bottles_01": {"wine_bottles_01_alsace": 1500, "wine_bottles_01_bordeaux": 1500, "wine_bottles_01_burgundy": 1500, "wine_bottles_01_champagne": 1500},
 "wooden_bowl_01": {"wooden_bowl_01": 1600}, "wooden_cutting_board": {"wooden_cutting_board": 700}, "wicker_basket_01": {"wicker_basket_01": 5000},
 "tea_set_01": {"tea_set_01_teapot_01": 1800, "tea_set_01_teapot_01_lid": 600, "tea_set_01_cup_small_01": 900, "tea_set_01_saucer_circular_04": 500, "tea_set_01_plate_large_circular_03": 500},
 "pot_enamel_01": {"pot_enamel_01_lid": 1200, "pot_enamel_01_base": 2200}, "throw_pillows_01": {"throw_pillows_01_pillow01": 1500, "throw_pillows_01_pillow02": 1500},
 "shrub_03": {"shrub_03_a": 1500, "shrub_03_b": 1400, "shrub_03_c": 1200, "shrub_03_d": 1200},
 "outdoor_table_chair_set_01": {"outdoor_table_chair_set_01_chair_01": 3752, "outdoor_table_chair_set_01_chair_02": 3752, "outdoor_table_chair_set_01_table": 2324},
}

# automovel conceito (CC-BY 4.0, Darmstadt Graphics Group / Khronos): so a geometria; as texturas (com marcas) nao sao usadas
CARRO = {"Paint 1 Carmine": "pintura", "Paint 2 Carmine": "pintura2", "Glass": "vidro_carro", "Mirror": "cromado", "Tireside": "pneu", "Tiretread": "pneu", "Rim1": "roda", "Rim2": "roda", "Disc": "inox", "Brake": "plastico_preto",
         "Headlight": "farol", "Brakelight": "lanterna", "Signallight": "lanterna", "License": "papel", "Interior 1": "couro_caramelo", "Interior 2": "couro_caramelo", "Interior 3 Carmine": "couro_caramelo"}
CARRO_FORA = ("Engine", "Axles", "Wipers", "Pedal", "Emblem", "Hardware", "HandleL", "HandleR", "HoodInterior", "HoodUnder", "DoorL06", "DoorR06", "DoorL05", "DoorR05", "Cylinder", "DashColumn", "Floormats", "InteriorFloor", "SeatsFrame2")

def materiais_gltf(n):
    g = json.load(open(f"{AQ}/mod/{n}/{n}.gltf")); im = lambda t: None if t is None else f"mod/{n}/" + g["images"][g["textures"][t["index"]]["source"]]["uri"]
    out = {}
    for m in g["materials"]:
        p = m.get("pbrMetallicRoughness", {})
        out[m["name"]] = dict(d=im(p.get("baseColorTexture")), n=im(m.get("normalTexture")), arm=im(p.get("metallicRoughnessTexture")),
            alfa=m.get("alphaMode", "OPAQUE"), fator=p.get("baseColorFactor"), rug=p.get("roughnessFactor", 1), met=p.get("metallicFactor", 1), duplo=m.get("doubleSided", False), ext=list(m.get("extensions", {})))
    return out

def le_malha(o, alvo):
    """Objeto do Blender -> {material: Malha} reduzida a ~alvo triangulos."""
    import bpy
    from geo import Malha
    nt = sum(len(p.vertices)-2 for p in o.data.polygons)
    if nt > alvo * 1.05:
        d = o.modifiers.new("d", "DECIMATE"); d.ratio = alvo / nt; d.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    me.calc_loop_triangles(); NL = len(me.loops)
    vi = np.zeros(NL, int); me.loops.foreach_get("vertex_index", vi)
    co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    nr = np.zeros(NL*3); me.corner_normals.foreach_get("vector", nr); nr = nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
    uv = np.zeros(NL*2)
    if me.uv_layers: me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2); nT = len(me.loop_triangles); tl = np.zeros(nT*3, int); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    mi = np.zeros(nT, int); me.loop_triangles.foreach_get("material_index", mi); partes = []
    for k in np.unique(mi):
        L = tl[mi == k].ravel(); key = np.concatenate([np.round(co[vi[L]]*1e4), np.round(nr[L]*40), np.round(uv[L]*4096)], 1).astype(np.int64)
        _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); partes.append((o.data.materials[k].name, Malha(co[vi[L]][ix], nr[L][ix], uv[L][ix], inv.reshape(-1, 3))))
    return nt, nT, partes

def gera_carro():
    """Carro inteiro reduzido, agrupado por material simples do projeto."""
    import bpy
    from geo import junta
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{AQ}/mod/carro_conceito/carro_conceito.glb"); bpy.context.view_layer.update(); G = {}; a = b = 0
    for o in list(bpy.data.objects):
        if o.type != "MESH" or any(k in o.name for k in CARRO_FORA): continue
        n = sum(len(p.vertices)-2 for p in o.data.polygons); ext = o.name.startswith("Body"); roda = "Rim" in o.name
        alvo = max(40, n*(.34 if ext else .22 if roda else .12)); alvo = min(alvo, 3000 if ext else 1300 if roda else 300)
        nt, nT, ps = le_malha(o, alvo if n > 600 else n); a += nt; b += nT
        for mt, m in ps: G.setdefault(CARRO.get(mt, "plastico_preto"), []).append(m)
    P = np.concatenate([m.P for L in G.values() for m in L]); print("carro", a, "->", b, "tri; dimensoes", P.max(0)-P.min(0)); return [(k, junta(L)) for k, L in G.items()]

def gera():
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    MODS, MATS = {}, {}
    for n, alvos in ALVO.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{AQ}/mod/{n}/{n}.gltf")
        gm = materiais_gltf(n)
        for k, v in gm.items(): MATS[f"ph:{n}:{k}"] = v
        for on, alvo in alvos.items():
            o = bpy.data.objects.get(on)
            if o is None: print("nao achei", n, on, [x.name for x in bpy.data.objects]); continue
            nt, nT, ps = le_malha(o, alvo); partes = [(f"ph:{n}:{mt}", m) for mt, m in ps]
            MODS[on] = partes; print(on, nt, "->", nT, "tri", sum(len(m.P) for _, m in partes), "vert")
    MODS["carro"] = gera_carro()
    pickle.dump(dict(mods=MODS, mats=MATS), open(CACHE, "wb"))

_c = None
def pega(nome):
    """Lista [(material, Malha)] centralizada em x/y e apoiada em z=0."""
    global _c
    if _c is None: _c = pickle.load(open(CACHE, "rb"))
    nomes = [nome] if isinstance(nome, str) else nome
    ps = [(mt, m.copia()) for n in nomes for mt, m in _c["mods"][n]]
    P = np.concatenate([m.P for _, m in ps]); lo, hi = P.min(0), P.max(0)
    for _, m in ps: m.P = m.P - np.array([(lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]])
    return ps
if __name__ == "__main__": gera()
