import collections

import bmesh
from bmesh.types import (
    BMEdge,
    BMEdgeSeq,
    BMFace,
    BMFaceSeq,
    BMLayerAccessEdge,
    BMLayerAccessFace,
    BMLayerAccessVert,
    BMLayerCollection,
    BMLayerItem,
    BMVert,
    BMVertSeq,
    BMesh,
)
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    StringProperty,
)
from bpy.types import Attribute, Context, Mesh, Operator
from mathutils import Vector

from .mesh_meta import AttributeProps, get_supported_attributes


class BatchSetAttributesOp(Operator):
    """Set multiple attributes in batch."""

    bl_idname = "mesh.batch_set_attributes"
    bl_label = "Batch Set Attributes"
    bl_description = "Set attributes for the selected vertexes, edges and/or faces."
    bl_options = {"REGISTER", "UNDO_GROUPED"}

    props: CollectionProperty(type=AttributeProps, options={"HIDDEN"})

    @classmethod
    def poll(cls, context: Context):
        if context.mode != "EDIT_MESH":
            return False
        mesh = context.object.data
        if not isinstance(mesh, Mesh):
            return False
        bm = None
        for attr in get_supported_attributes(mesh).values():
            if bm is None:
                bm = bmesh.from_edit_mesh(mesh)
            if attr.domain_meta.mode in bm.select_mode:
                return True
        return False

    def invoke(self, context: Context, event):
        self._fetch_attrs(context)
        return context.window_manager.invoke_props_dialog(self)

    def _fetch_attrs(self, context: Context):
        o_mesh = context.object.data
        b_mesh = bmesh.from_edit_mesh(o_mesh)
        self.props.clear()

        for attr in get_supported_attributes(o_mesh).values():
            if attr.domain_meta.mode not in b_mesh.select_mode:
                continue
            domain, layer = attr.get_layer(b_mesh)
            values = collections.Counter()
            for element in domain:
                if element.select:
                    value = element[layer]
                    values[attr.type_meta.to_prop(value)] += 1

            prop = self.props.add()
            prop.name = attr.name
            prop.write = len(values) == 1
            value = values.most_common(1)[0][0]
            prop[attr.type_meta.field_name] = value

    def draw(self, context):
        self.layout.label(text="Only checked attributes are written.")
        attrs = get_supported_attributes(context.object.data)
        for prop in self.props:
            attr = attrs[prop.name]
            r = self.layout.row()
            r.prop(prop, "write", text="")
            r.label(icon=attr.domain_meta.icon, text="")
            r.prop(prop, attr.type_meta.field_name, text=prop.name)

    def execute(self, context):
        report = []
        b_mesh = bmesh.from_edit_mesh(context.object.data)
        attrs = get_supported_attributes(context.object.data)
        for prop in self.props:
            if not prop.write:
                continue
            attr = attrs[prop.name]
            domain, layer = attr.get_layer(b_mesh)
            value = attr.type_meta.from_prop(prop[attr.type_meta.field_name])
            changed = 0
            for element in domain:
                if element.select:
                    prev = element[layer]
                    if prev != value:
                        changed += 1
                        element[layer] = value
            if changed != 0:
                report.append(f"{attr.name} on {changed}")
        if not report:
            self.report({"OPERATOR"}, "No attributes changed")
            return {"CANCELLED"}
        bmesh.update_edit_mesh(context.object.data)
        self.report({"OPERATOR"}, f"set {', '.join(report)} elements")
        return {"FINISHED"}


CLASSES = [
    AttributeProps,
    BatchSetAttributesOp,
]
