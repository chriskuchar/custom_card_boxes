"""Write multi-part 3MF files that Bambu Studio / OrcaSlicer load with each part already on its filament slot.

Each object is an assembly of mesh parts. Metadata/model_settings.config stores the per-part "extruder"
(1-based filament / AMS slot). Verified by loading and re-exporting with Bambu Studio 2.9 (CLI --export-3mf).
Do not add an "Application: BambuStudio" tag: Bambu then expects full project data and crashes without it.
"""
import zipfile
from xml.sax.saxutils import escape

import numpy as np

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
</Types>
"""
RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def _mesh_xml(oid, name, mesh):
    v = "\n".join(f'     <vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in np.asarray(mesh.vertices))
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in np.asarray(mesh.faces))
    return (f'  <object id="{oid}" name="{escape(name)}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n'
            f'    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n')


def write(path, objects):
    """objects: list of (object_name, [(part_name, trimesh, filament_slot), ...], (x, y) bed position)."""
    resources, build, settings = [], [], []
    oid = 1
    for obj_name, parts, (px, py) in objects:
        lo = np.min([m.bounds[0] for _, m, _ in parts], axis=0)
        hi = np.max([m.bounds[1] for _, m, _ in parts], axis=0)
        centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        part_ids, part_cfg = [], []
        for part_name, mesh, slot in parts:
            m = mesh.copy()
            m.apply_translation(-centre)
            resources.append(_mesh_xml(oid, part_name, m))
            part_ids.append(oid)
            part_cfg.append(f'    <part id="{oid}" subtype="normal_part">\n'
                            f'      <metadata key="name" value="{escape(part_name)}"/>\n'
                            f'      <metadata key="extruder" value="{slot}"/>\n    </part>\n')
            oid += 1
        comps = "\n".join(f'    <component objectid="{i}"/>' for i in part_ids)
        resources.append(f'  <object id="{oid}" name="{escape(obj_name)}" type="model">\n   <components>\n{comps}\n'
                         f'   </components>\n  </object>\n')
        build.append(f'  <item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {px:.3f} {py:.3f} 0" printable="1"/>\n')
        settings.append(f'  <object id="{oid}">\n    <metadata key="name" value="{escape(obj_name)}"/>\n'
                        f'    <metadata key="extruder" value="{parts[0][2]}"/>\n' + "".join(part_cfg) + "  </object>\n")
        oid += 1

    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
             ' <resources>\n' + "".join(resources) + ' </resources>\n <build>\n' + "".join(build) + ' </build>\n</model>\n')
    config = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "".join(settings) + '</config>\n'

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", config)
