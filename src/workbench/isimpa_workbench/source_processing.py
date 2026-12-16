"""Scenario-owned calibrated source/channel definitions; never infer phase."""

import copy, csv, io, json, math, uuid, hashlib, re
from .contracts import ValidationError, EntityKind

WB = "{urn:isimpa:workbench:1}"
MODELS = ("ideal_point", "complex_point")


def finite(value, lo, hi, name):
    if (
        type(value) not in (int, float)
        or not math.isfinite(value)
        or not lo <= value <= hi
    ):
        raise ValidationError(f"{name} must be finite and between {lo} and {hi}")
    return float(value)


def processing(doc, eid):
    raw = doc.node_for(eid).get(WB + "source_processing")
    return json.loads(raw) if raw else None


def channel(doc, eid):
    return processing(doc, eid) or {"gainDb": 0.0, "delayMs": 0.0, "polarity": 1}


def validate(value):
    allowed = {
        "model",
        "gainDb",
        "delayMs",
        "polarity",
        "signalId",
        "signalName",
        "referenceSplDb",
        "referenceDistanceM",
        "response",
        "phaseIncludesReferenceTravel",
        "idealAssumptionConfirmed",
        "responseCsv",
        "responseName",
        "responseSha256",
    }
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValidationError("Unknown source-processing fields")
    result = copy.deepcopy(value)
    if result.get("model") not in MODELS:
        raise ValidationError(
            "Declare an ideal point source or a calibrated complex point response"
        )
    result["gainDb"] = finite(result.get("gainDb", 0), -120, 60, "Channel gain")
    result["delayMs"] = finite(result.get("delayMs", 0), 0, 10000, "Channel delay")
    if type(result.get("polarity", 1)) is not int or result.get("polarity", 1) not in (
        -1,
        1,
    ):
        raise ValidationError("Polarity must be +1 or −1")
    result["polarity"] = result.get("polarity", 1)
    for key in ("signalId", "signalName"):
        if (
            not isinstance(result.get(key), str)
            or not result[key].strip()
            or len(result[key]) > 128
        ):
            raise ValidationError("Choose an explicitly named signal input")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", result["signalId"]):
        raise ValidationError(
            "Signal identities use letters, numbers, dots, colons, underscores and hyphens; the input name may contain spaces"
        )
    if result["model"] == "ideal_point":
        result["referenceSplDb"] = finite(
            result.get("referenceSplDb"), -100, 160, "Reference RMS SPL"
        )
        result["referenceDistanceM"] = finite(
            result.get("referenceDistanceM", 1), 0.01, 100, "Reference distance"
        )
        if result.get("idealAssumptionConfirmed") is not True:
            raise ValidationError(
                "Explicitly confirm the ideal point-source assumption"
            )
    else:
        if "responseCsv" in result:
            rows = parse_response(result["responseCsv"])
            if rows != result.get("response"):
                raise ValidationError(
                    "Retained calibration CSV differs from its parsed complex response"
                )
            result["responseSha256"] = hashlib.sha256(
                result["responseCsv"].encode("utf-8")
            ).hexdigest()
            if (
                not isinstance(result.get("responseName"), str)
                or len(result["responseName"]) > 255
            ):
                raise ValidationError("Name the imported calibration CSV")
        rows = result.get("response")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
            raise ValidationError("Import 1–1,000 calibrated complex frequency samples")
        previous = 0
        for row in rows:
            if not isinstance(row, list) or len(row) != 3:
                raise ValidationError(
                    "Complex response needs frequency, real Pa and imaginary Pa"
                )
            f = finite(row[0], 20, 20000, "Frequency")
            finite(row[1], -1e4, 1e4, "Real pressure")
            finite(row[2], -1e4, 1e4, "Imaginary pressure")
            if f <= previous:
                raise ValidationError("Complex frequencies must be strictly increasing")
            previous = f
        result["referenceDistanceM"] = finite(
            result.get("referenceDistanceM", 1), 0.01, 100, "Reference distance"
        )
        if type(result.get("phaseIncludesReferenceTravel")) is not bool:
            raise ValidationError(
                "Declare whether reference-distance travel is included in measured phase"
            )
    return result


def parse_response(text):
    if not isinstance(text, str) or len(text) > 200000:
        raise ValidationError("Use a complex response CSV below 200 KB")
    try:
        reader = csv.DictReader(io.StringIO(text))
        required = ["frequency_hz", "real_pa", "imag_pa"]
        if reader.fieldnames != required:
            raise ValidationError(
                "CSV columns must be frequency_hz,real_pa,imag_pa (RMS Pa per unit input)"
            )
        rows = [[float(row[k]) for k in required] for row in reader]
    except (ValueError, TypeError, KeyError) as error:
        raise ValidationError("Invalid calibrated complex CSV") from error
    return rows


def apply(doc, ids, text):
    from .native_workspace import store, retained

    ids = doc._editable_ids(ids)
    payload = json.loads(text)
    if (
        not isinstance(payload, dict)
        or set(payload) - {"sources"}
        or not isinstance(payload.get("sources"), list)
    ):
        raise ValidationError("Source processing requires a sources list")
    changes = []
    buses = {}
    for item in payload["sources"]:
        if (
            not isinstance(item, dict)
            or set(item) != {"id", "processing"}
            or item["id"] not in ids
        ):
            raise ValidationError("Choose each source being edited explicitly")
        eid = item["id"]
        if doc.entity(eid).ref.kind != EntityKind.SOURCE:
            raise ValidationError("Processing belongs to sound sources")
        value = validate(item["processing"])
        bus = value["signalId"]
        name = value["signalName"]
        if bus in buses and buses[bus] != name:
            raise ValidationError("One signal input must have one name")
        buses[bus] = name
        node = doc.node_for(eid)
        changes.append(
            (
                node,
                WB + "source_processing",
                node.get(WB + "source_processing"),
                json.dumps(value, sort_keys=True, separators=(",", ":")),
            )
        )
    if len(changes) != len(ids) or len({id(n) for n, k, b, a in changes}) != len(ids):
        raise ValidationError("Edit each selected source once")
    # All rows validate before one command. Group IDs are signal identities,
    # independent of CAD layers/source collections.
    other = {
        e.ref.entity_id: processing(doc, e.ref.entity_id)
        for e in doc.entities(EntityKind.SOURCE)
        if e.ref.entity_id not in ids
    }
    for value in other.values():
        if (
            value
            and value["signalId"] in buses
            and buses[value["signalId"]] != value["signalName"]
        ):
            raise ValidationError("A shared signal name conflicts with another source")
    doc._execute_deltas("Edit calibrated source processing and signal routing", changes)


def direct_settings(doc):
    from .native_workspace import retained

    return retained(
        doc,
        "coherent-direct",
        {
            "frequenciesHz": [63, 125, 250, 500, 1000, 2000, 4000, 8000],
            "airAbsorption": True,
            "occlusion": True,
        },
    )


def save_direct_settings(doc, text):
    from .native_workspace import store

    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {
        "frequenciesHz",
        "airAbsorption",
        "occlusion",
    }:
        raise ValidationError(
            "Use frequencies, air absorption and obstruction settings"
        )
    fs = value["frequenciesHz"]
    if not isinstance(fs, list) or not 1 <= len(fs) <= 1000:
        raise ValidationError("Select 1–1,000 discrete frequency samples")
    for f in fs:
        finite(f, 20, 20000, "Frequency")
    if fs != sorted(set(fs)):
        raise ValidationError("Frequency samples must be unique and increasing")
    for key in ("airAbsorption", "occlusion"):
        if type(value[key]) is not bool:
            raise ValidationError("Calculation switches require explicit booleans")
    if value["airAbsorption"] and any(not 50 <= f <= 10000 for f in fs):
        raise ValidationError(
            "Atmospheric absorption v1 supports 50 Hz–10 kHz. Disable it for other discrete frequencies."
        )
    if value != direct_settings(doc):
        store(doc, "coherent-direct", value, "Configure coherent direct calculation")
