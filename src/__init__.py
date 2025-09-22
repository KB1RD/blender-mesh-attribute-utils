import bpy
from bpy.types import Context

from . import batch_set_attributes_op, show_attributes_op

bl_info = {
    "name": "Mesh Attribute Utils",
    "blender": (3, 4, 5),
    "category": "Mesh",
}

_CLASSES = batch_set_attributes_op.CLASSES + show_attributes_op.CLASSES


def _menu_func(self, context: Context):
    self.layout.operator(
        batch_set_attributes_op.BatchSetAttributesOp.bl_idname, icon="SPREADSHEET"
    )
    self.layout.operator(
        show_attributes_op.ShowAttributesOp.bl_idname, icon="SPREADSHEET"
    )


def register() -> None:
    for clazz in _CLASSES:
        bpy.utils.register_class(clazz)
    bpy.types.VIEW3D_MT_edit_mesh.append(_menu_func)


def unregister() -> None:
    for clazz in _CLASSES:
        bpy.utils.unregister_class(clazz)
    bpy.types.VIEW3D_MT_edit_mesh.remove(_menu_func)
