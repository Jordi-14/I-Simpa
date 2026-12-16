"""Coherent point-source adapter using the shared frozen job/result authority."""

from pathlib import Path
import copy, hashlib, json, math, os, shutil, struct, sys, uuid, xml.etree.ElementTree as ET
from .contracts import (
    ValidationError,
    EntityKind,
    ArtifactRecord,
    RunSnapshot,
    ProcessStage,
    JobState,
)
from .model import ProjectDocument
from .source_processing import processing, validate, direct_settings
from .native_study import ensure, inputs
from .execution import _now, _write_json, _value
from .wire_contract import validate as wire_validate

METHOD = "coherent_direct"
VERSION = "coherent-direct-point-v1"


def validate_view(service, doc, value):
    wire_validate(value, "DirectView")
    if (
        value.get("magnitudeRange")
        and value["magnitudeRange"]["min"] >= value["magnitudeRange"]["max"]
    ):
        raise ValidationError("Magnitude minimum must be below its maximum")
    descriptors = []
    for key in ("datasetId", "overlayDatasetId"):
        if not value[key]:
            continue
        record = service.datasets.get(value[key])
        d = record["descriptor"] if record else None
        if not d or d["kind"] != "complex_transfer":
            raise ValidationError("Select a captured complex point transfer")
        job = service.jobs[d["runId"]]
        if job["dto"]["capture"]["context"]["projectId"] != doc.project_id:
            raise ValidationError("The transfer belongs to another study")
        descriptors.append(d)
    if value.get("frequencyHz") is not None and not any(
        b["nominalHz"] == value["frequencyHz"]
        for b in descriptors[0]["bandAxis"]["bands"]
    ):
        raise ValidationError("The saved marker must be a captured frequency")
    if len(descriptors) == 2:
        a, b = descriptors
        if (
            any(
                a["quantity"][k] != b["quantity"][k]
                for k in ("quantityId", "unit", "normalization", "calibration")
            )
            or a["positionM"] != b["positionM"]
            or service.jobs[a["runId"]]["dto"]["capture"]["executableHash"]
            != service.jobs[b["runId"]]["dto"]["capture"]["executableHash"]
        ):
            raise ValidationError(
                "Transfer overlays need the same input/source identity, location, units and kernel"
            )
    return value


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def axis(frequencies):
    return {
        "kind": "bands",
        "bandwidth": "discrete",
        "convention": {
            "standard": None,
            "edition": None,
            "basis": "discrete_frequency",
            "evidence": "qualified",
        },
        "bands": [
            {
                "id": "tone-" + format(float(f), ".17g"),
                "nominalHz": float(f),
                "centreHz": float(f),
                "lowerHz": None,
                "upperHz": None,
            }
            for f in frequencies
        ],
    }


def input_data(doc, scope):
    from .native_surface_state import active_geometry
    from .polygon_sampling import cells
    from .native_planar import geometry_library
    from .mapping_polygon import world

    settings = direct_settings(doc)
    sources = []
    signals = []
    positions = []
    receivers = []
    for entity in doc.entities(EntityKind.SOURCE):
        if entity.ref.entity_id not in scope["sourceIds"]:
            continue
        config = processing(doc, entity.ref.entity_id)
        if config is None:
            raise ValidationError(
                "Configure calibrated processing for source " + entity.label
            )
        config = validate(config)
        if config["model"] == "complex_point" and any(
            f not in {r[0] for r in config["response"]}
            for f in settings["frequenciesHz"]
        ):
            raise ValidationError(
                entity.label + ": complex source calibration lacks a selected frequency"
            )
        signal = next(
            (i for i, g in enumerate(signals) if g["id"] == config["signalId"]), None
        )
        if signal is None:
            signal = len(signals)
            signals.append({"id": config["signalId"], "name": config["signalName"]})
        node = doc.node_for(entity.ref.entity_id)
        delay = node.find("prop/p[@name='delay']")
        sources.append(
            {
                "id": entity.ref.entity_id,
                "name": entity.label,
                "positionM": [
                    float(entity.properties["position." + a].value) for a in "xyz"
                ],
                "emissionDelayS": float(_value(delay)) if delay is not None else 0.0,
                "signalIndex": signal,
                "processing": config,
            }
        )
    if not sources:
        raise ValidationError("Select at least one configured point radiator")
    for entity in doc.entities():
        if entity.ref.entity_id not in scope["receiverIds"]:
            continue
        node = doc.node_for(entity.ref.entity_id)
        start = len(positions)
        if entity.ref.kind == EntityKind.POINT_RECEIVER:
            positions.append(
                [float(entity.properties["position." + a].value) for a in "xyz"]
            )
            record = {"kind": "point", "count": 1}
        elif entity.ref.kind == EntityKind.SURFACE_RECEIVER:
            raw = node.get("{urn:isimpa:workbench:1}mapping_polygon")
            if not raw:
                raise ValidationError(
                    "Coherent direct v1 requires point receivers or authored planar mapping polygons"
                )
            points = json.loads(raw)
            holes = json.loads(node.get("{urn:isimpa:workbench:1}mapping_holes", "[]"))
            a, b, c = [
                [float(entity.properties[p + "." + k].value) for k in "xyz"]
                for p in ("verta", "vertb", "vertc")
            ]
            spacing = float(entity.properties["resolution"].value)
            definition = cells(points, holes, a, b, c, spacing)
            s = geometry_library()
            draw = []
            owners = []
            for i, cell in enumerate(definition["cells"]):
                parts = [s.Polygon(t) for t in cell["trianglesUV"]]
                shape = s.unary_union(parts)
                sample = shape.centroid
                if not shape.covers(sample):
                    sample = shape.representative_point()
                u, v = sample.x, sample.y
                positions.append(
                    [b[k] + u * (c[k] - b[k]) + v * (a[k] - b[k]) for k in range(3)]
                )
                for tri in cell["trianglesUV"]:
                    draw.append(
                        [
                            [
                                b[k] + uv[0] * (c[k] - b[k]) + uv[1] * (a[k] - b[k])
                                for k in range(3)
                            ]
                            for uv in tri
                        ]
                    )
                    owners.append(i)
            record = {
                "kind": "surface_samples",
                "count": len(definition["cells"]),
                "drawing": draw,
                "owners": owners,
                "cellIds": [c["id"] for c in definition["cells"]],
                "areasM2": [c["areaM2"] for c in definition["cells"]],
            }
        else:
            continue
        record.update(
            id=entity.ref.entity_id,
            name=entity.label,
            group=node.get("{urn:isimpa:workbench:1}group_path", ""),
            start=start,
        )
        receivers.append(record)
    if not receivers:
        raise ValidationError("Select point receivers or planar mapping surfaces")
    if (
        len(positions) * len(settings["frequenciesHz"]) * (len(sources) + len(signals))
        > 2_000_000
    ):
        raise ValidationError(
            "Direct capture exceeds two million complex samples; reduce frequencies, receivers or sources"
        )
    env = next(
        (
            e
            for e in doc.entities()
            if "temperature" in e.properties and "humidite" in e.properties
        ),
        None,
    )
    if env is None:
        raise ValidationError("Configure the project atmosphere")
    temperature = float(env.properties["temperature"].value)
    humidity = float(env.properties["humidite"].value)
    pressure = float(env.properties["pression"].value)
    if (
        not -40 <= temperature <= 60
        or not 0 <= humidity <= 100
        or not 10000 <= pressure <= 150000
    ):
        raise ValidationError(
            "Atmospheric values are outside the qualified direct-field range"
        )
    if settings["airAbsorption"] and (
        not -20 <= temperature <= 50
        or not 10 <= humidity <= 100
        or not 80000 <= pressure <= 120000
        or any(not 50 <= f <= 10000 for f in settings["frequenciesHz"])
    ):
        raise ValidationError(
            "Atmospheric absorption v1 requires 50 Hz–10 kHz, −20…50 °C, 10…100 % humidity and 80…120 kPa"
        )
    geometry = active_geometry(doc)
    triangles = [
        [list(geometry.vertices[i]) for i in f.vertices] for f in geometry.faces
    ]
    if any(math.dist(s["positionM"], p) < 0.01 for s in sources for p in positions):
        raise ValidationError(
            "A receiver is within 1 cm of a point radiator; move it outside the singular source region"
        )
    if (
        settings["occlusion"]
        and len(sources) * len(positions) * len(triangles) > 100_000_000
    ):
        raise ValidationError(
            "Obstruction exceeds the v1 segment budget; reduce the receiver grid or source selection"
        )
    return {
        "version": VERSION,
        "frequenciesHz": settings["frequenciesHz"],
        "settings": settings,
        "sources": sources,
        "signals": signals,
        "positionsM": positions,
        "receivers": receivers,
        "trianglesM": triangles,
        "atmosphere": [temperature, humidity, pressure],
        "soundSpeedMs": math.sqrt(1.4 * 287.05 * (temperature + 273.15)),
    }


def capability(service, did, scope, prepared_out=None):
    doc = service.documents[did]
    reason = None
    try:
        data = input_data(doc, scope)
        if prepared_out is not None:
            prepared_out['data'] = data
    except (ValidationError, ValueError, KeyError) as error:
        reason = str(error)
    method = next(
        (
            e
            for e in doc.entities(EntityKind.METHOD)
            if doc.node_for(e.ref.entity_id).tag == "spps"
        ),
        None,
    )
    if method is None:
        return None
    from .native_service import reference

    return {
        "capabilityId": "direct-" + did,
        "capabilityVersion": VERSION + "-" + str(service.revisions[did]),
        "methodId": METHOD,
        "methodEntity": reference(method.ref),
        "label": "Coherent direct · calibrated point sources",
        "availability": "unavailable" if reason else "available",
        "reason": reason,
        "executableHash": sha(Path(__file__).with_name("direct_kernel.py")),
        "runtimeIdentity": VERSION,
        "requiresClosedRoom": False,
        "requiresMesh": False,
        "frequencies": {
            "kind": "bands",
            "axis": axis(direct_settings(doc)["frequenciesHz"]),
        },
        "outputs": [
            {
                "outputId": k,
                "label": label,
                "representation": representation,
                "receiverDomain": domain,
                "availability": "unavailable" if reason else "available",
                "reason": reason,
            }
            for k, label, representation, domain in [
                (
                    "direct_surface",
                    "Direct SPL and input phase maps",
                    "scalar_band",
                    "surface_samples",
                ),
                (
                    "direct_point",
                    "Direct SPL and complex point transfers",
                    "complex_transfer",
                    "point",
                ),
            ]
        ],
        "settings": [],
        "provenance": service.provenance(
            notes=[
                "Discrete-frequency calibrated RMS pressure; coherent within one input, energy sum between independent inputs. Direct point field, opaque visibility, no reflections/diffraction or statistical fitting losses."
            ]
        ),
    }


def submit(service, did, captured=None, method_id=METHOD):
    from .calculation_scope import current
    from .native_service import digest, identity

    doc = service.documents[did]
    method_id = captured["method"]["methodId"] if captured else method_id
    early = method_id == "coherent_early"
    if early:
        from .early_geometry import input_data as prepare_input
    else:
        prepare_input = input_data
    scope = (
        current(doc)
        if captured is None
        else {k: captured["method"][k] for k in ("sourceIds", "receiverIds")}
    )
    data = (
        prepare_input(doc, scope)
        if captured is None
        else json.loads((captured["directory"] / "direct-input.json").read_text())
    )
    run_id = str(uuid.uuid4())
    directory = service.storage / "runs" / run_id
    directory.mkdir(parents=True)
    (directory / "logs").mkdir()
    worker_name = "early_kernel.py" if early else "direct_kernel.py"
    worker = directory / worker_name
    shutil.copy2(Path(__file__).with_name(worker_name), worker)
    if early:
        shutil.copy2(
            Path(__file__).with_name("direct_kernel.py"), directory / "direct_kernel.py"
        )
    _write_json(directory / "direct-input.json", data)
    (directory / "project.xml").write_bytes(
        doc.project_xml()
        if captured is None
        else (captured["directory"] / "project.xml").read_bytes()
    )
    mapping = {"sources": {}, "point_receivers": {}, "surface_receivers": {}}
    config = ET.Element("configuration", method=method_id)
    ET.SubElement(
        config,
        "simulation",
        duree_simulation="0",
        pasdetemps="0",
        rayon_recepteurp="0",
        direct_calc="1",
        computation_method="1",
    )
    src = ET.SubElement(config, "sources")
    rp = ET.SubElement(config, "recepteursp")
    rs = ET.SubElement(config, "recepteurss")
    for i, source in enumerate(data["sources"]):
        key = str(i)
        mapping["sources"][key] = source["id"]
        ET.SubElement(
            src,
            "source",
            id=key,
            name=source["name"],
            **dict(zip("xyz", map(str, source["positionM"]))),
            processing=json.dumps(source["processing"], sort_keys=True),
        )
    for i, receiver in enumerate(data["receivers"]):
        key = str(i)
        mapping[
            "point_receivers" if receiver["kind"] == "point" else "surface_receivers"
        ][key] = receiver["id"]
        ET.SubElement(
            rp if receiver["kind"] == "point" else rs,
            "recepteur_ponctuel" if receiver["kind"] == "point" else "recepteur_direct",
            id=key,
            name=receiver["name"],
            **dict(zip("xyz", map(str, data["positionsM"][receiver["start"]]))),
            estimator="coherent-direct-point-grid-v1",
        )
    ET.ElementTree(config).write(directory / "config.xml", encoding="utf-8")
    _write_json(directory / "entity-map.json", mapping)
    shutil.copy2(
        Path(__file__).with_name("process_runner.py"), directory / "process_runner.py"
    )
    import numpy
    from .execution import _runtime

    runtime_description = _runtime(Path(sys.executable))
    runtime_description.update(
        {
            "python": sys.version,
            "executable": sys.executable,
            "numpy": numpy.__version__,
            "precision": "float64/complex128",
        }
    )
    _write_json(directory / "runtime.json", runtime_description)
    artifacts = tuple(
        ArtifactRecord(p.name, sha(p), p.stat().st_size)
        for p in directory.iterdir()
        if p.is_file()
    )
    runtime = sha(directory / "runtime.json")
    created = _now()
    scenario_id = (
        captured["dto"]["capture"]["context"]["scenarioId"]
        if captured
        else doc.scenario_id
    )
    snapshot = RunSnapshot(
        run_id,
        doc.project_id,
        scenario_id,
        directory,
        method_id,
        worker,
        sha(worker),
        artifacts,
        (
            ("direct-results.npz", "early-paths.json")
            if early
            else ("direct-results.npz",)
        ),
        created,
        "calibrated direct field",
        runtime,
    )
    _write_json(
        directory / "snapshot.json",
        {
            "run_id": run_id,
            "project_id": doc.project_id,
            "scenario_id": scenario_id,
            "method_id": method_id,
            "created_at": created,
            "executable": worker_name,
            "executable_sha256": sha(worker),
            "expected_outputs": list(snapshot.expected_outputs),
            "runtime_identity": runtime,
            "artifacts": [
                {"relative_path": a.relative_path, "sha256": a.sha256, "size": a.size}
                for a in artifacts
            ],
        },
    )
    ctx = service.context(did)
    bands = axis(data["frequenciesHz"])
    cap = {
        "capabilityId": "direct-" + did,
        "capabilityVersion": VERSION + "-" + str(service.revisions[did]),
    }
    settings = []
    method = {
        "configurationId": "direct-point",
        "capabilityId": cap["capabilityId"],
        "capabilityVersion": cap["capabilityVersion"],
        "methodId": method_id,
        "outputIds": ["direct_point", "direct_surface"],
        "effectiveBandIds": [b["id"] for b in bands["bands"]],
        "excludedBandIds": [],
        **scope,
        "settings": settings,
        "outputScopes": [
            {
                "outputId": oid,
                "receiverDomain": domain,
                "receiverIds": [
                    r["id"]
                    for r in data["receivers"]
                    if (r["kind"] == "point") == (domain == "point")
                ],
            }
            for oid, domain in [
                ("direct_point", "point"),
                ("direct_surface", "surface_samples"),
            ]
            if any(
                (r["kind"] == "point") == (domain == "point") for r in data["receivers"]
            )
        ],
    }
    method["outputIds"] = [o["outputId"] for o in method["outputScopes"]]
    request = {
        "requestId": identity(),
        "context": ctx,
        "requestedBandIds": method["effectiveBandIds"],
        "methods": [
            {
                k: v
                for k, v in method.items()
                if k
                in (
                    "configurationId",
                    "capabilityId",
                    "capabilityVersion",
                    "outputIds",
                    "sourceIds",
                    "receiverIds",
                    "settings",
                )
            }
        ],
    }
    capture = {
        "scenarioName": ensure(service, did).scenarios[did]["name"],
        "runId": run_id,
        "context": ctx,
        "inputHash": sha(directory / "direct-input.json"),
        "geometryHash": digest(
            json.dumps(data["trianglesM"], separators=(",", ":")).encode()
        ),
        "materialsHash": (
            digest(
                json.dumps(data["earlySettings"], sort_keys=True).encode()
                + json.dumps(data["patches"], sort_keys=True).encode()
            )
            if early
            else digest(b"opaque-only-direct-v1")
        ),
        "sourcesHash": digest(json.dumps(data["sources"], sort_keys=True).encode()),
        "request": request,
        "bandAxis": bands,
        "effectiveMethods": [method],
        "executableHash": snapshot.executable_sha256,
        "runtimeIdentity": runtime,
        "artifacts": [
            service.asset(directory / a.relative_path, "engine_input")
            for a in artifacts
        ],
        "provenance": service.provenance(
            hashes=[snapshot.executable_sha256],
            notes=[
                "Calibrated ideal/complex point-source direct field. RMS unit input, exp(-jωt) delay convention. Frequency samples are tones, not octave-band integration."
            ],
        ),
    }
    if captured:
        for key in (
            "context",
            "scenarioName",
            "request",
            "bandAxis",
            "effectiveMethods",
            "geometryHash",
            "materialsHash",
            "sourcesHash",
        ):
            capture[key] = copy.deepcopy(captured["dto"]["capture"][key])
        method = copy.deepcopy(captured["method"])
        capture["provenance"]["notes"].append(
            "Explicit replay of "
            + captured["dto"]["jobId"]
            + " using its frozen inputs and scenario identity; current scenario inputs are unchanged."
        )
    dto = {
        "jobId": run_id,
        "runId": run_id,
        "state": "queued",
        "sequence": 0,
        "capture": capture,
        "progress": None,
        "message": (
            "Queued first-order reflections"
            if early
            else "Queued coherent direct calculation"
        ),
        "datasetIds": [],
        "failureCode": None,
        "parentJobId": captured["dto"]["jobId"] if captured else None,
    }
    wire_validate(dto, "Job")
    job = {
        "dto": dto,
        "directory": directory,
        "snapshot": snapshot,
        "method": method,
        "receiverMap": mapping["point_receivers"],
        "receivers": {
            r["id"]: data["positionsM"][r["start"]]
            for r in data["receivers"]
            if r["kind"] == "point"
        },
    }
    service.jobs[run_id] = job
    service._persist_job(job)
    service.supervisor.submit(
        snapshot,
        (
            ProcessStage(
                JobState.RUNNING,
                (str(worker), str(directory / "direct-input.json")),
                snapshot.expected_outputs,
                python=True,
            ),
        ),
    )
    ensure(service, did).run_version += 1
    service.emit("job.changed", dto)
    return copy.deepcopy(dto)


def read_results(service, job, component=None, loaded=None):
    import numpy as np
    import zipfile
    from .native_service import digest

    if job["method"].get("methodId") == "coherent_early" and component is None:
        collected = []
        for part in ("direct", "reflected", "early"):
            read_results(service, job, part)
            collected.extend(job["readyIds"])
        from .native_early import adopt_paths

        collected.extend(adopt_paths(service, job))
        job["readyIds"] = collected
        return
    early = component is not None
    prefix = component + "_" if early else ""
    namespace = ("early." + component) if early else "direct"
    component_label = {
        "direct": "Direct",
        "reflected": "Reflected",
        "early": "Direct + first reflections",
    }.get(component, "Direct")
    path = job["directory"] / "direct-results.npz"
    output = json.loads((job["directory"] / "outputs.json").read_text())
    expected = next(
        a["sha256"]
        for a in output["artifacts"]
        if a["relative_path"] == "direct-results.npz"
    )
    if sha(path) != expected:
        raise ValidationError("Direct result checksum mismatch")
    with zipfile.ZipFile(path) as archive:
        if sum(i.file_size for i in archive.infolist()) > 200_000_000:
            raise ValidationError(
                "Direct bulk result exceeds the bounded decompression budget"
            )
    data = json.loads((job["directory"] / "direct-input.json").read_text())
    result = np.load(path, allow_pickle=False)
    real = result[prefix + "pressure_real"]
    imag = result[prefix + "pressure_imag"]
    total = result[prefix + "total_pa2"]
    phase_valid = result[prefix + "phase_valid"]
    N = len(data["positionsM"])
    F = len(data["frequenciesHz"])
    G = len(data["signals"])
    if (
        real.shape != (G, N, F)
        or imag.shape != real.shape
        or total.shape != (N, F)
        or not all(np.isfinite(a).all() for a in (real, imag, total))
    ):
        raise ValidationError("Invalid direct bulk result shape/values")
    if (
        phase_valid.shape != real.shape
        or not np.isin(phase_valid, [0, 1]).all()
        or np.any(total < 0)
    ):
        raise ValidationError("Invalid direct phase mask or mean-square pressure")
    for key in (prefix + "source_real", prefix + "source_imag"):
        if (
            result[key].shape != (len(data["sources"]), N, F)
            or not np.isfinite(result[key]).all()
        ):
            raise ValidationError("Invalid per-source complex result")
    ids = []
    cap = job["dto"]["capture"]
    source_notes = []
    for source in data["sources"]:
        summary = {
            k: v
            for k, v in source["processing"].items()
            if k not in ("response", "responseCsv")
        }
        if "response" in source["processing"]:
            summary["complexResponseHash"] = digest(
                json.dumps(source["processing"]["response"], sort_keys=True).encode()
            )
        source_notes.append(
            "Source: "
            + json.dumps(
                {
                    "id": source["id"],
                    "name": source["name"][:128],
                    "positionM": source["positionM"],
                    "emissionDelayS": source["emissionDelayS"],
                    "processing": summary,
                },
                sort_keys=True,
            )
        )
    xyz = [p for tri in data["trianglesM"] for p in tri]
    context = {
        "geometryHash": cap["geometryHash"],
        "frameId": "native-world",
        "unit": "m",
        "axes": "right_handed_z_up",
        "positions": service.buffer(
            np.asarray(xyz, dtype="<f8").reshape(-1, 3).tobytes(),
            "float64",
            [len(xyz), 3],
        ),
        "triangles": service.buffer(
            np.arange(len(xyz), dtype="<u4").reshape(-1, 3).tobytes(),
            "uint32",
            [len(xyz) // 3, 3],
        ),
        "surfaces": [],
    }
    for receiver in data["receivers"]:
        lo = receiver["start"]
        hi = lo + receiver["count"]
        surface = receiver["kind"] == "surface_samples"
        geometry = None
        sampling = None
        if surface:
            positions = [p for tri in receiver["drawing"] for p in tri]
            triangles = list(range(len(positions)))
            owners = receiver["owners"]
            geometry = {
                "positions": service.buffer(
                    np.asarray(positions, dtype="<f8").tobytes(),
                    "float64",
                    [len(positions), 3],
                ),
                "triangles": service.buffer(
                    np.asarray(triangles, dtype="<u4").tobytes(),
                    "uint32",
                    [len(triangles) // 3, 3],
                ),
                "sampleIndices": service.buffer(
                    np.asarray(owners, dtype="<u4").tobytes(), "uint32", [len(owners)]
                ),
            }
            sampling = {
                "estimatorId": "coherent-direct-point-grid-v1",
                "version": 1,
                "domainAreaM2": sum(receiver["areasM2"]),
                "cellAreasM2": receiver["areasM2"],
                "sourceFaceIndices": list(range(receiver["count"])),
            }

        def dataset(
            qid,
            label,
            rows,
            unit,
            reference=None,
            complex_data=None,
            mask=None,
            basis="coherent_sum",
        ):
            identity = "dataset-" + digest(
                (cap["runId"] + receiver["id"] + qid).encode()
            )
            q = {
                "quantityId": qid,
                "unit": unit,
                "referenceValue": reference,
                "referenceUnit": unit if reference else None,
                "weighting": "Z" if reference else "none",
                "normalization": "none",
                "calibration": "declared",
                "sourceBasis": basis,
                "channelBasis": "monaural",
                "spectralAggregation": "none",
            }
            values = np.asarray(rows, float)
            valid = np.isfinite(values) if mask is None else mask
            d = {
                "kind": (
                    "complex_transfer" if complex_data is not None else "scalar_band"
                ),
                "datasetId": identity,
                "runId": cap["runId"],
                "inputHash": cap["inputHash"],
                "geometryHash": cap["geometryHash"],
                "receiverId": receiver["id"],
                "receiverLabel": receiver["name"],
                "receiverGroupPath": receiver["group"],
                "receiverDomain": "surface_samples" if surface else "point",
                "frameId": "native-world",
                "positionM": None if surface else data["positionsM"][lo],
                "quantity": q,
                "quantityLabel": label,
                "bandAxis": cap["bandAxis"],
                "provenance": service.provenance(
                    "imported" if job.get("restoring") else "native",
                    hashes=[expected, cap["executableHash"]],
                    notes=[
                        (
                            (
                                "Conventional direct + first-order specular pressure; no higher orders, diffraction, diffuse/SPPS tail or room modes. Component: "
                                + str(component)
                                + ". Boundary assumptions: "
                                + json.dumps(data["earlySettings"], sort_keys=True)[
                                    :3000
                                ]
                            )
                            if early
                            else "Discrete frequency-domain direct field; no reflected/diffracted energy or room modes."
                        ),
                        "Captured runtime identity: " + cap["runtimeIdentity"],
                        "Input phase reference: declared acoustic origin / documented complex calibration; travel and channel delay applied once.",
                        "Settings: "
                        + json.dumps(
                            {
                                k: v
                                for k, v in data["settings"].items()
                                if k != "frequenciesHz"
                            },
                            sort_keys=True,
                        ),
                        "Atmosphere [°C, RH %, Pa]: "
                        + json.dumps(data["atmosphere"])
                        + "; sound speed "
                        + str(data["soundSpeedMs"])
                        + " m/s.",
                        "Input phase is valid above max(1e-10 Pa, 1e-8 times the maximum receiver amplitude per input/frequency). Source-transfer phase uses the 1e-10 Pa floor. Complex pressure values remain retained at nulls.",
                        "Point samples at frozen receiver coordinates. Mapping values are point samples, not area averages.",
                        "Mean-square pressure below 1e-20 Pa² is reported as numerical zero, without a finite dB floor. Original complex channels and raw NPZ remain retained.",
                    ]
                    + source_notes,
                ),
                "status": "ready",
                "validity": service.buffer(
                    valid.astype("uint8").tobytes(), "uint8", list(valid.shape)
                ),
            }
            if complex_data is None:
                d.update(
                    sampleIds=receiver.get("cellIds", [receiver["id"]]),
                    values=service.buffer(
                        np.where(valid, values, 0).astype("<f8").tobytes(),
                        "float64",
                        list(values.shape),
                    ),
                )
                if surface:
                    d.update(
                        sampleGeometry=geometry,
                        sampling=sampling,
                        samplePositions=service.buffer(
                            np.asarray(
                                data["positionsM"][lo:hi], dtype="<f8"
                            ).tobytes(),
                            "float64",
                            [hi - lo, 3],
                        ),
                        contextGeometry=context,
                    )
            else:
                d["validity"] = service.buffer(
                    np.isfinite(values).ravel().astype("uint8").tobytes(), "uint8", [F]
                )
                d["phaseValidity"] = service.buffer(
                    valid.ravel().astype("uint8").tobytes(), "uint8", [F]
                )
                d.update(
                    real=service.buffer(
                        complex_data[0].astype("<f8").tobytes(), "float64", [F]
                    ),
                    imaginary=service.buffer(
                        complex_data[1].astype("<f8").tobytes(), "float64", [F]
                    ),
                )
            row_valid = np.isfinite(values) if complex_data is not None else valid
            wire_validate(d, "Dataset")
            service.datasets[identity] = {
                "descriptor": d,
                "rows": [
                    [float(v) if ok else None for v, ok in zip(row, m)]
                    for row, m in zip(values, row_valid)
                ],
            }
            ids.append(identity)

        dataset(
            namespace + ".total.pa2",
            component_label + " SPL",
            np.where(total[lo:hi] < 1e-20, 0.0, total[lo:hi]),
            "Pa²",
            4e-10,
            basis="coherent_sum" if G == 1 else "incoherent_sum",
        )
        for index, signal in enumerate(data["signals"]):
            r = real[index, lo:hi]
            im = imag[index, lo:hi]
            valid = phase_valid[index, lo:hi].astype(bool)
            field = r + 1j * im
            dataset(
                namespace + ".phase." + signal["id"],
                (component_label + " phase · " if early else "Phase · ")
                + signal["name"],
                np.angle(field, deg=True),
                "°",
                mask=valid,
            )
            if not surface:
                dataset(
                    namespace + ".transfer." + signal["id"],
                    (component_label + " transfer · " if early else "Transfer · ")
                    + signal["name"],
                    np.abs(field),
                    "Pa / unit RMS input",
                    complex_data=(r, im),
                    mask=valid,
                )
        if not surface:
            for index, source in enumerate(data["sources"]):
                r = result[prefix + "source_real"][index, lo:hi]
                im = result[prefix + "source_imag"][index, lo:hi]
                amp = np.hypot(r, im)
                dataset(
                    namespace + ".source." + source["id"],
                    "Source transfer · " + source["name"],
                    amp,
                    "Pa / unit RMS input",
                    complex_data=(r, im),
                    mask=amp > 1e-10,
                    basis="single",
                )
    job["readyIds"] = ids
