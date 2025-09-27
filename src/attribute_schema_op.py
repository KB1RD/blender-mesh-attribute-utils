from bpy.props import BoolProperty, CollectionProperty, StringProperty, EnumProperty
from bpy.types import Context, Operator, PropertyGroup
from dataclasses import dataclass


_DOMAIN_ICON = {
    "POINT": "VERTEXSEL",
    "EDGE": "EDGESEL",
    "FACE": "FACESEL",
    "CORNER": "FACE_CORNER",
    "CURVE": "CURVE_DATA",
    "INSTANCE": "MOD_INSTANCE",
    "LAYER": "GREASEPENCIL_LAYER_GROUP",
}


@dataclass
class AttributeMeta:
    data_type: str
    domain: str


class AttributeDef(PropertyGroup):
    operation: EnumProperty(
        items=[
            (
                "IGNORE",
                "Ignore",
                "Do nothing",
                "UNLINKED",
                0,
            ),
            (
                "DELETE",
                "Delete",
                "Delete this Attribute from all selected Meshes that have it",
                "TRASH",
                1,
            ),
            (
                "ADD",
                "Add",
                "Add this Attribute to all selected Meshes that don't have it",
                "PLUS",
                2,
            ),
        ],
        default="ADD",
        name="operation",
    )
    name: StringProperty(name="name")


class AttributeSchemaOp(Operator):
    """Edit multiple meshes' attribute definitions."""

    bl_idname = "mesh.attribute_schema"
    bl_label = "Edit Mesh Attribute Schema"
    bl_description = "Create missing attributes on all meshes in the selection"
    bl_options = {"REGISTER", "UNDO_GROUPED"}

    meta: dict[str, AttributeMeta]
    attributes: CollectionProperty(type=AttributeDef)

    @classmethod
    def poll(cls, context: Context):
        if not any(o for o in context.selected_objects if o.type == "MESH"):
            return False
        return True

    def invoke(self, context: Context, _event):
        self.attributes.clear()
        self.meta = {}
        for obj in context.selected_objects:
            if obj.type != "MESH":
                continue
            for attr in obj.data.attributes:
                if attr.is_internal or attr.is_required:
                    continue
                if attr.name in self.meta:
                    continue
                prop = self.attributes.add()
                prop.name = attr.name
                self.meta[attr.name] = AttributeMeta(attr.data_type, attr.domain)

        return context.window_manager.invoke_props_dialog(self)

    def draw(self, _context):
        c = self.layout.column()
        for attr in self.attributes:
            r = c.row()
            er = r.row(align=True)
            er.prop_enum(attr, "operation", "IGNORE", text="")
            er.prop_enum(attr, "operation", "ADD", text="")
            er.prop_enum(attr, "operation", "DELETE", text="")
            r.label(text=attr.name)
            lr = r.row()
            lr.enabled = False
            meta = self.meta[attr.name]
            lr.label(icon=_DOMAIN_ICON[meta.domain], text=meta.data_type)

    def execute(self, context: Context):
        added = 0
        removed = 0
        for obj in context.selected_objects:
            if obj.type != "MESH":
                continue
            for attr in self.attributes:
                match attr.operation:
                    case "IGNORE":
                        pass
                    case "DELETE":
                        existing = obj.data.attributes.get(attr.name)
                        if existing:
                            obj.data.attributes.remove(existing)
                            removed += 1
                    case "ADD" if attr.name not in obj.data.attributes:
                        meta = self.meta[attr.name]
                        obj.data.attributes.new(attr.name, meta.data_type, meta.domain)
                        added += 1
        self.report({"OPERATOR"}, f"attributes {added=}, {removed=}")
        return {"FINISHED"}


CLASSES = [
    AttributeDef,
    AttributeSchemaOp,
]
