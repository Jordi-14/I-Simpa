"""Frozen planar physical patches, separate from display/CAD triangulation."""

import hashlib, json, math
import numpy as np
from .contracts import ValidationError
from .native_planar import geometry_library

WB = "{urn:isimpa:workbench:1}"


def settings(doc):
    from .native_workspace import retained

    return retained(
        doc,
        "coherent-early",
        {
            "boundaryModel": "absorption-zero-phase",
            "assumptionConfirmed": False,
            "maxPathMs": 250.0,
            "responses": [],
        },
    )


def validate_settings(value):
    if not isinstance(value, dict) or set(value) != {
        "boundaryModel",
        "assumptionConfirmed",
        "maxPathMs",
        "responses",
    }:
        raise ValidationError(
            "Use the declared first-order boundary model and path limit"
        )
    if value["boundaryModel"] not in ("rigid", "absorption-zero-phase"):
        raise ValidationError(
            "Choose rigid pressure reflection or the explicit absorption/zero-phase approximation"
        )
    if value["assumptionConfirmed"] is not True:
        raise ValidationError("Confirm the selected reflection boundary assumption")
    if (
        type(value["maxPathMs"]) not in (int, float)
        or not math.isfinite(value["maxPathMs"])
        or not 1 <= value["maxPathMs"] <= 2000
    ):
        raise ValidationError(
            "Use a total path propagation limit between 1 and 2,000 ms"
        )
    if not isinstance(value["responses"], list) or len(value["responses"]) > 100:
        raise ValidationError("Use at most 100 calibrated material responses")
    seen = set()
    for r in value["responses"]:
        if (
            not isinstance(r, dict)
            or set(r) != {"materialId", "side", "name", "csv", "rows"}
            or r["side"] not in ("front", "rear", "both")
        ):
            raise ValidationError(
                "Complex boundary responses require a material, side, name and CSV"
            )
        key = (r["materialId"], r["side"])
        if key in seen:
            raise ValidationError("A material side has more than one complex response")
        seen.add(key)
        if (
            not isinstance(r["name"], str)
            or len(r["name"]) > 255
            or not isinstance(r["csv"], str)
            or len(r["csv"]) > 200000
        ):
            raise ValidationError("Use a named boundary CSV below 200 KB")
        import csv, io

        reader = csv.DictReader(io.StringIO(r["csv"]))
        if reader.fieldnames != ["frequency_hz", "real", "imaginary"]:
            raise ValidationError(
                "Boundary CSV columns must be frequency_hz,real,imaginary"
            )
        try:
            rows = [[float(row[k]) for k in reader.fieldnames] for row in reader]
        except (ValueError, TypeError, KeyError) as e:
            raise ValidationError("Invalid complex reflection CSV") from e
        if rows != r["rows"] or not 1 <= len(rows) <= 1000:
            raise ValidationError("Retained boundary CSV and response differ")
        previous = 0
        for f, re, im in rows:
            if (
                not all(math.isfinite(x) for x in (f, re, im))
                or not 20 <= f <= 20000
                or f <= previous
                or math.hypot(re, im) > 1 + 1e-10
            ):
                raise ValidationError(
                    "Boundary samples must be ordered 20 Hz–20 kHz with passive |R| ≤1"
                )
            previous = f
    return value


def save_settings(doc, text):
    from .native_workspace import store

    value = validate_settings(json.loads(text))
    mids = {m.ref.entity_id for m in doc.materials()}
    if any(r["materialId"] not in mids for r in value["responses"]):
        raise ValidationError(
            "Choose existing material identities for boundary responses"
        )
    if value != settings(doc):
        store(doc, "coherent-early", value, "Configure first-order reflections")


def coefficient(material, side, frequencies, options):
    responses = [
        r
        for r in options["responses"]
        if r["materialId"] == material.ref.entity_id and r["side"] in (side, "both")
    ]
    if len(responses) > 1:
        raise ValidationError(
            material.label + ": overlapping side/both boundary definitions"
        )
    if responses:
        response = responses[0]
        values = {f: [re, im] for f, re, im in response["rows"]}
        if any(f not in values for f in frequencies):
            raise ValidationError(
                material.label
                + ": complex reflection response lacks a selected frequency"
            )
        return [values[f] for f in frequencies], {
            "model": "complex-pressure",
            "materialId": material.ref.entity_id,
            "side": side,
            "name": response["name"],
            "csvSha256": hashlib.sha256(response["csv"].encode()).hexdigest(),
        }
    if options["boundaryModel"] == "rigid":
        return [[1.0, 0.0] for f in frequencies], {
            "model": "rigid-pressure-plus-one",
            "materialId": material.ref.entity_id,
            "side": side,
        }
    known = sorted(
        (float(k.split(".")[0]), float(p.value))
        for k, p in material.properties.items()
        if k.endswith(".absorb")
    )
    if not known or any(not 0 <= a <= 1 for f, a in known):
        raise ValidationError(
            material.label + ": valid absorption coefficients are required"
        )
    alpha = np.interp(
        np.log(frequencies), np.log([r[0] for r in known]), [r[1] for r in known]
    )
    return [[math.sqrt(max(0, 1 - a)), 0.0] for a in alpha], {
        "model": "sqrt-one-minus-alpha-zero-phase-assumption",
        "materialId": material.ref.entity_id,
        "side": side,
        "interpolation": "linear alpha in log frequency; nearest endpoint",
        "ignored": "scattering, transmission and diffuse-incidence conversion; not measured complex reflection",
    }


def patches(doc, data, options):
    from .native_surface_state import active_geometry

    s = geometry_library()
    g = active_geometry(doc)
    mats = {m.native_key: m for m in doc.materials()}
    groups = {}
    context = []
    for index, face in enumerate(g.faces):
        if not face.entity_id:
            raise ValidationError(
                "Reflection boundaries need assigned physical surface identities"
            )
        entity = doc.entity(face.entity_id)
        node = doc.node_for(face.entity_id)
        points = np.asarray([g.vertices[i] for i in face.vertices], float)
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        length = np.linalg.norm(normal)
        if length < 1e-12:
            raise ValidationError("Degenerate reflection triangle on " + entity.label)
        normal /= length
        flip = next(float(v) for v in normal if abs(v) > 1e-9) < 0
        if flip:
            normal = -normal
        # Canonical serialization must not distinguish +0 from -0 after a
        # winding reversal of the same plane.
        normal[abs(normal) < 1e-14] = 0.0
        distance = float(points[0] @ normal)
        if abs(distance) < 1e-14:
            distance = 0.0
        axis = np.eye(3)[int(np.argmin(abs(normal)))]
        u = np.cross(normal, axis)
        u /= np.linalg.norm(u)
        v = np.cross(normal, u)
        material = mats.get(str(entity.properties["idmat"].value))
        if material is None:
            raise ValidationError(entity.label + ": reflecting material is unresolved")
        front, fp = coefficient(material, "front", data["frequenciesHz"], options)
        rear, rp = coefficient(material, "rear", data["frequenciesHz"], options)
        if flip:
            front, rear, fp, rp = rear, front, rp, fp
        key = (
            tuple(np.round(normal, 8)),
            round(distance, 6),
            json.dumps([front, rear], sort_keys=True),
        )
        record = groups.setdefault(
            key,
            dict(
                normal=normal.tolist(),
                distance=distance,
                u=u.tolist(),
                v=v.tolist(),
                front=front,
                rear=rear,
                provenance=[fp, rp],
                faces=[],
            ),
        )
        uv = np.column_stack(
            [points @ np.asarray(record["u"]), points @ np.asarray(record["v"])]
        ).tolist()
        shape = s.Polygon(uv)
        if not shape.is_valid or shape.area < 1e-12:
            raise ValidationError("Invalid projected physical triangle")
        record["faces"].append(
            dict(
                index=index,
                id=face.entity_id,
                name=entity.label,
                group=node.get(WB + "group_path", ""),
                material=material.label,
                uv=uv,
                points=points.tolist(),
            )
        )
        context.append(
            dict(
                id=face.entity_id,
                name=entity.label,
                group=node.get(WB + "group_path", ""),
                material=material.label,
                points=points.tolist(),
            )
        )
    # Coincident triangles with an identical response describe one physical
    # patch. Conflicting responses on the same area have no unique boundary;
    # reject them instead of inventing two reflected paths.
    planes = {}
    for key, group in groups.items():
        plane = key[:2]
        prior = planes.setdefault(plane, [])
        for other in prior:
            u, v = np.asarray(other["u"]), np.asarray(other["v"])
            projected = s.unary_union(
                [
                    s.Polygon(
                        np.column_stack(
                            [np.asarray(f["points"]) @ u, np.asarray(f["points"]) @ v]
                        )
                    )
                    for f in group["faces"]
                ]
            )
            existing = s.unary_union([s.Polygon(f["uv"]) for f in other["faces"]])
            if projected.intersection(existing).area > 1e-8:
                raise ValidationError(
                    "Overlapping coplanar surfaces have conflicting pressure responses: "
                    + group["faces"][0]["name"]
                    + " / "
                    + other["faces"][0]["name"]
                    + ". Resolve the coincident boundaries before calculating reflections."
                )
        prior.append(group)
    result = []
    for group in groups.values():
        shape = s.unary_union([s.Polygon(f["uv"]) for f in group["faces"]])
        if not shape.is_valid:
            raise ValidationError(
                "Coplanar boundary union is invalid; correct the geometry"
            )
        for component in s.get_parts(shape):
            if component.geom_type != "Polygon" or component.area < 1e-10:
                continue
            owners = [
                f
                for f in group["faces"]
                if component.intersection(s.Polygon(f["uv"])).area > 1e-12
            ]
            rings = [list(component.exterior.coords)[:-1]] + [
                list(r.coords)[:-1] for r in component.interiors
            ]
            canonical = s.normalize(
                component.simplify(1e-8, preserve_topology=True)
            ).wkb_hex
            pid = (
                "patch-"
                + hashlib.sha256(
                    json.dumps(
                        [
                            group["normal"],
                            group["distance"],
                            canonical,
                            sorted({f["id"] for f in owners}),
                            group["front"],
                            group["rear"],
                        ],
                        sort_keys=True,
                    ).encode()
                ).hexdigest()[:32]
            )
            result.append(
                {
                    k: group[k]
                    for k in (
                        "normal",
                        "distance",
                        "u",
                        "v",
                        "front",
                        "rear",
                        "provenance",
                    )
                }
                | dict(id=pid, rings=rings, faces=owners, areaM2=float(component.area))
            )
    result.sort(key=lambda p: p["id"])
    return result, context


def input_data(doc, scope, prepared=None):
    from .native_direct import input_data as direct

    options = validate_settings(settings(doc))
    # Capability probing can reuse the same immutable direct preparation.
    # Runs still prepare fresh current inputs, and the early keys are new.
    data = dict(prepared) if prepared is not None else direct(doc, scope)
    if not data["settings"]["occlusion"]:
        raise ValidationError(
            "First-order reflections require physical obstruction checks"
        )
    data["earlySettings"] = options
    data["patches"], data["surfaceContext"] = patches(doc, data, options)
    if not data["patches"]:
        raise ValidationError(
            "Add physical reflecting surfaces before calculating reflections"
        )
    n = len(data["positionsM"])
    sources = len(data["sources"])
    freq = len(data["frequenciesHz"])
    count = len(data["patches"])
    if n * sources * count > 2_000_000:
        raise ValidationError(
            "First-order candidate budget exceeded; reduce receivers or source selection"
        )
    if n * freq * (sources + len(data["signals"])) > 1_000_000:
        raise ValidationError(
            "First-order complex data budget exceeded; reduce frequencies or receivers"
        )
    point_count = sum(r["kind"] == "point" for r in data["receivers"])
    if point_count * sources * (count + 1) > 40_000:
        raise ValidationError(
            "Saved point-path count budget exceeded; reduce point receivers or sources"
        )
    if point_count * sources * count * freq > 2_000_000:
        raise ValidationError(
            "Saved point-path budget exceeded; reduce frequencies or point receivers"
        )
    data["version"] = "coherent-first-order-v1"
    return data
