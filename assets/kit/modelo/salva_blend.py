"""Grava modelo/saida/modelo.blend (modelo completo, materiais, sol e ceu do dia) para abrir no Blender."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, cena_blender as CB
CB.limpa(); D = CB.carrega(); CB.objetos(D); CB.mundo("dia", D, luz=.6)
c = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); bpy.context.scene.collection.objects.link(c); c.location = (-3.6, -11.6, 2.2); c.rotation_euler = (1.51, 0, -.587); bpy.context.scene.camera = c
f = os.path.join(CB.SAIDA, "modelo.blend"); bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print(f, f"{os.path.getsize(f)/1e6:.1f} MB")
