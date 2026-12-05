# List the data-blocks inside Daniel Bystedt's free hair-cards .blend WITHOUT opening it as the main file and without running any of its scripts.
import bpy
P = "C:/Users/josia/thanksgiving/Captures/tools_dl/bystedt_haircards_1205/hair_cards_from_curves.blend"
with bpy.data.libraries.load(P, link=False) as (src, dst):
    for attr in ("node_groups", "objects", "meshes", "curves", "materials", "images", "texts", "collections", "scenes"):
        names = list(getattr(src, attr))
        print("CHECK", attr, len(names), names[:60])
print("CHECK DONE listing (nothing appended, no scripts run)")
