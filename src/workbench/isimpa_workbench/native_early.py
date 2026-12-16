"""First-order method adapter and typed captured physical paths."""

from pathlib import Path
import copy, hashlib, json
import numpy as np
from .contracts import ValidationError
from .wire_contract import validate

METHOD = "coherent_early"
VERSION = "coherent-first-order-v1"


def capability(service, did, scope, direct_capability=None, prepared=None):
    from .native_direct import capability as base, sha
    from .early_geometry import input_data

    cap = (
        direct_capability
        if direct_capability is not None
        else base(service, did, scope)
    )
    if not cap:
        return None
    cap = copy.deepcopy(cap)
    reason = None
    try:
        input_data(service.documents[did], scope, prepared)
    except (ValidationError, ValueError, KeyError) as e:
        reason = str(e)
    cap.update(
        capabilityId="early-" + did,
        capabilityVersion=VERSION + "-" + str(service.revisions[did]),
        methodId=METHOD,
        label="Direct + first-order reflections",
        executableHash=sha(Path(__file__).with_name("early_kernel.py")),
        runtimeIdentity=VERSION,
        availability="unavailable" if reason else "available",
        reason=reason,
    )
    cap["outputs"] = [
        dict(
            outputId=key,
            label=label,
            representation=kind,
            receiverDomain=domain,
            availability=cap["availability"],
            reason=reason,
        )
        for key, label, kind, domain in [
            (
                "direct_surface",
                "Direct / reflected / combined maps",
                "scalar_band",
                "surface_samples",
            ),
            (
                "direct_point",
                "Point components, transfer and reflection paths",
                "saved_paths",
                "point",
            ),
        ]
    ]
    cap["provenance"] = service.provenance(
        notes=[
            "Conventional first-order specular centre rays on finite patches, physical two-leg visibility, declared pressure boundary coefficients; no statistical tail, diffraction, room modes or higher orders."
        ]
    )
    return cap


def geometry(service, job, data):
    from .native_service import reference
    from .contracts import EntityRef, EntityKind

    grouped = {}
    for face in data["surfaceContext"]:
        grouped.setdefault(face["id"], []).append(face)
    positions = []
    indices = []
    spans = []
    ctx = job["dto"]["capture"]["context"]
    for eid, faces in grouped.items():
        first = len(indices) // 3
        for face in faces:
            base = len(positions)
            positions.extend(face["points"])
            indices.extend([base, base + 1, base + 2])
        spans.append(
            {
                "entity": {
                    "projectId": ctx["projectId"],
                    "scenarioId": ctx["scenarioId"],
                    "entityId": eid,
                    "kind": "surface",
                },
                "firstTriangle": first,
                "triangleCount": len(faces),
            }
        )
    return dict(
        geometryHash=job["dto"]["capture"]["geometryHash"],
        frameId="native-world",
        unit="m",
        axes="right_handed_z_up",
        surfaces=spans,
        positions=service.buffer(
            np.asarray(positions, dtype="<f8").tobytes(), "float64", [len(positions), 3]
        ),
        triangles=service.buffer(
            np.asarray(indices, dtype="<u4").tobytes(), "uint32", [len(indices) // 3, 3]
        ),
    )


def adopt_paths(service, job):
    from .native_direct import sha
    from .native_service import digest

    path = job["directory"] / "early-paths.json"
    output = json.loads((job["directory"] / "outputs.json").read_text())
    expected = next(
        a["sha256"]
        for a in output["artifacts"]
        if a["relative_path"] == "early-paths.json"
    )
    if sha(path) != expected or path.stat().st_size > 100_000_000:
        raise ValidationError("Reflection path checksum/budget mismatch")
    bundle = json.loads(path.read_text())
    validate(bundle, "EarlyPathBundle")
    data = json.loads((job["directory"] / "direct-input.json").read_text())
    cap = job["dto"]["capture"]
    f = len(data["frequenciesHz"])
    source_ids = {s["id"] for s in data["sources"]}
    receiver_ids = {r["id"] for r in data["receivers"] if r["kind"] == "point"}
    surface_ids = {s["id"] for s in data["surfaceContext"]}
    if (
        bundle["frequenciesHz"] != data["frequenciesHz"]
        or bundle["sources"] != data["sources"]
        or bundle["receivers"] != [r for r in data["receivers"] if r["kind"] == "point"]
        or bundle["settings"] != data["earlySettings"]
        or bundle["soundSpeedMs"] != data["soundSpeedMs"]
    ):
        raise ValidationError(
            "Captured reflection axes/inputs differ from the frozen calculation"
        )
    sources = {s["id"]: s for s in data["sources"]}
    receivers = {r["id"]: r for r in data["receivers"] if r["kind"] == "point"}
    patch_ids = {p["id"] for p in data["patches"]}
    identities = set()
    for p in bundle["paths"]:
        if (
            p["id"] in identities
            or p["sourceId"] not in source_ids
            or p["receiverId"] not in receiver_ids
            or len(p["realPa"]) != f
            or len(p["imaginaryPa"]) != f
            or len(p["pointsM"]) != p["order"] + 2
            or not set(p["surfaceIds"]) <= surface_ids
            or p["order"] == 1
            and (p["patchId"] not in patch_ids or not p["surfaceIds"])
            or p["order"] == 0
            and (p["patchId"] is not None or p["surfaceIds"])
        ):
            raise ValidationError("Invalid captured reflection identity/axes")
        source, receiver = sources[p["sourceId"]], receivers[p["receiverId"]]
        points = np.asarray(p["pointsM"], float)
        length = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())
        if (
            not np.allclose(points[0], source["positionM"], rtol=0, atol=1e-8)
            or not np.allclose(
                points[-1], data["positionsM"][receiver["start"]], rtol=0, atol=1e-8
            )
            or abs(length - p["lengthM"]) > 1e-8
            or abs(p["propagationTimeS"] - length / data["soundSpeedMs"]) > 1e-9
            or abs(
                p["arrivalS"]
                - p["propagationTimeS"]
                - source["emissionDelayS"]
                - source["processing"]["delayMs"] / 1000
            )
            > 1e-9
        ):
            raise ValidationError(
                "Captured reflection geometry/time differs from its physical route"
            )
        identities.add(p["id"])
    asset = service.asset(path, "engine_output")
    context = geometry(service, job, data)
    ids = []
    for r in data["receivers"]:
        if r["kind"] != "point":
            continue
        identity = "dataset-" + digest(
            (cap["runId"] + r["id"] + "early-paths").encode()
        )
        q = dict(
            quantityId="early.paths.pressure",
            unit="Pa / unit RMS input",
            referenceValue=None,
            referenceUnit=None,
            weighting="none",
            normalization="none",
            calibration="declared",
            sourceBasis="single",
            channelBasis="monaural",
            spectralAggregation="none",
        )
        d = dict(
            kind="saved_paths",
            datasetId=identity,
            runId=cap["runId"],
            inputHash=cap["inputHash"],
            geometryHash=cap["geometryHash"],
            receiverId=r["id"],
            receiverLabel=r["name"],
            receiverGroupPath=r["group"],
            receiverDomain="point",
            frameId="native-world",
            positionM=data["positionsM"][r["start"]],
            quantity=q,
            quantityLabel="Reflection paths",
            bandAxis=cap["bandAxis"],
            status="ready",
            pathsAsset=asset,
            pathCount=sum(p["receiverId"] == r["id"] for p in bundle["paths"]),
            directReferenceId=None,
            contextGeometry=context,
            provenance=service.provenance(
                "imported" if job.get("restoring") else "native",
                hashes=[expected, cap["executableHash"]],
                notes=[
                    bundle["scope"],
                    "Individual path phasors and geometric/channel arrival times; no pressure impulse waveform is inferred from discrete tones.",
                    "Path exclusions are inspection filters, not geometry changes.",
                ],
            ),
        )
        validate(d, "Dataset")
        service.datasets[identity] = {"descriptor": d, "bundle": bundle}
        ids.append(identity)
    return ids


def save_view(service, doc, text):
    from .native_workspace import store

    value = json.loads(text)
    validate(value, "EarlyView")
    d = service.datasets.get(value["datasetId"], {}).get("descriptor")
    if (
        not d
        or d["kind"] != "saved_paths"
        or service.jobs[d["runId"]]["dto"]["capture"]["context"]["projectId"]
        != doc.project_id
    ):
        raise ValidationError("Choose this study’s captured reflection paths")
    if value["minDb"] >= value["maxDb"] or value["fromMs"] >= value["toMs"]:
        raise ValidationError("Use increasing chart bounds")
    bundle = service.datasets[value["datasetId"]]["bundle"]
    if value["sourceId"] is not None and value["sourceId"] not in {
        s["id"] for s in bundle["sources"]
    }:
        raise ValidationError("The selected source is not in this capture")
    if value["selectedPathId"] is not None and not any(
        p["id"] == value["selectedPathId"] and p["receiverId"] == d["receiverId"]
        for p in bundle["paths"]
    ):
        raise ValidationError("The selected path is not from this captured receiver")
    if not set(value["hiddenSurfaceIds"]) <= {
        f["id"] for f in bundle["surfaces"]
    } or not set(value["hiddenGroups"]) <= {f["group"] for f in bundle["surfaces"]}:
        raise ValidationError("Path filters require captured surface/group identities")
    if (
        value.get("frequencyHz") is not None
        and value["frequencyHz"] not in bundle["frequenciesHz"]
    ):
        raise ValidationError("The selected frequency is not captured")
    store(doc, "early-view", value, "Save reflection inspection")
