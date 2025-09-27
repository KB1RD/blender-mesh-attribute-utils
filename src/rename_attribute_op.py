from typing import Tuple
import bmesh
from bpy.props import StringProperty
from bpy.types import Context, Operator, Object

from .mesh_meta import DOMAIN_META, TYPE_META


_cache: dict[int, set[str]] = {}


def _attr_search(self, context: Context, edit_text: str) -> list[Tuple[str, str]]:
    if id(self) not in _cache:
        _cache[id(self)] = set(
            attr.name
            for obj in context.selected_objects
            if obj.type == "MESH"
            for attr in obj.data.attributes
            if not attr.is_internal
            if not attr.is_required
            if attr.domain in DOMAIN_META
            if attr.data_type in TYPE_META
        )
    return list(attr for attr in sorted(_cache[id(self)]) if edit_text in attr)


class RenameAttributeOp(Operator):
    """Create new attributes, copy data, delete old."""

    bl_idname = "mesh.rename_attribute"
    bl_label = "Rename Attribute"
    bl_description = "Rename attributes on all selected meshes"
    bl_options = {"REGISTER", "UNDO_GROUPED"}

    old_name: StringProperty(
        name="old_name",
        search=_attr_search,
        search_options=set(),
    )
    new_name: StringProperty(
        name="new_name",
        search=_attr_search,
        search_options={"SUGGESTION"},
    )

    @classmethod
    def poll(cls, context: Context):
        if not any(o for o in context.selected_objects if o.type == "MESH"):
            return False
        return True

    def invoke(self, context: Context, _event):
        _cache.clear()
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, _context):
        self.layout.prop(self, "old_name", text="Old name")
        self.layout.prop(self, "new_name", text="New name")

    def _process(self, obj: Object) -> str:
        if obj.type != "MESH":
            return "not a mesh"
        mesh = obj.data
        old_attr = mesh.attributes.get(self.old_name)
        if old_attr is None:
            return f"{self.old_name} not found"
        if old_attr.is_internal or old_attr.is_required:
            return f"{self.old_name} is internal or required, can't rename"
        new_attr = mesh.attributes.get(self.new_name)
        if new_attr is not None:
            return f"{self.new_name} already present"

        domain_meta = DOMAIN_META.get(old_attr.domain)
        if not domain_meta:
            return f"{old_attr.domain} domain is not supported"
        type_meta = TYPE_META.get(old_attr.data_type)
        if not type_meta:
            return f"{old_attr.data_type} type is not supported"

        # looks like only bmesh can copy attribute data, so using that
        bm = bmesh.new()
        bm.from_mesh(mesh)
        collection = type_meta.collection(domain_meta.mesh(bm))

        old_layer = collection.get(self.old_name)
        if not old_layer:
            # might be accessible via attributes but not bmesh, e.g. sharp_edge
            return f"{self.old_name} access is not supported"

        new_layer = collection.new(self.new_name)
        new_layer.copy_from(old_layer)
        collection.remove(old_layer)

        bm.to_mesh(mesh)

        return f"replaced {self.old_name} with {self.new_name}"

    def execute(self, context: Context):
        if not self.old_name:
            self.report({"ERROR_INVALID_INPUT"}, "old name must not be empty")
            return {"CANCELLED"}
        if not self.new_name:
            self.report({"ERROR_INVALID_INPUT"}, "new name must not be empty")
            return {"CANCELLED"}
        if self.old_name == self.new_name:
            # nothing to do
            return {"CANCELLED"}

        for obj in context.selected_objects:
            report = self._process(obj)
            self.report({"OPERATOR"}, f"{obj.name}: {report}")
        return {"FINISHED"}


CLASSES = [RenameAttributeOp]
