#!/usr/bin/env python3
"""Read-only plan/ledger checks; optionally save explicit planning evidence.

This checks bookkeeping and declared evidence, not scientific truth or runtime.
--reconciliation-audit verifies preserved frozen records at reconciliation time;
normal checks permit legitimate later state/evidence advances.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "Docs/redesign"
IDENT = r"(?:A\d{2}|B[1-6]-\d{2}|R\d{2}|S\d{2}|U\d{2})"
STAGE_IDENT = r"S\d{2}-[A-Z]"
GATE_IDENT = r"FP-\d{2}"
SCIENCE_EXEMPTIONS = {"S00", "S01", "S02", "S12", "S15"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_dependencies(text):
    for match in list(re.finditer(r"\b(B[1-6]-)(\d{2}) through \1(\d{2})\b", text)):
        prefix, start, end = match.groups()
        text = text.replace(match.group(), ", ".join(prefix + f"{n:02}" for n in range(int(start), int(end) + 1)))
    for match in list(re.finditer(r"\bS(\d{2})\s*[–-]\s*S(\d{2})\b", text)):
        start, end = map(int, match.groups())
        text = text.replace(match.group(), ", ".join(f"S{n:02}" for n in range(start, end + 1)))
    # A stage such as S16-C must not be mistaken for a dependency on its parent.
    return list(dict.fromkeys(re.findall(r"(?<![\w-])(" + IDENT + r")(?![\w-])", text)))


def table_rows(text):
    for line in text.splitlines():
        if line.startswith("|"):
            yield [cell.strip().replace("**", "") for cell in line.split("|")[1:-1]]


def plan_packages(text):
    result = {}
    for cells in table_rows(text):
        if len(cells) >= 3 and re.fullmatch(IDENT, cells[0]):
            if cells[0] in result:
                raise ValueError("Duplicate plan package: " + cells[0])
            result[cells[0]] = {"title": cells[1], "dependencies": parse_dependencies(cells[2]),
                                "qualification_gates": re.findall(GATE_IDENT, cells[2])}
    return result


def plan_stages(text):
    return {cells[0]: {"title": cells[1], "dependencies": parse_dependencies(cells[2])}
            for cells in table_rows(text) if len(cells) >= 3 and re.fullmatch(STAGE_IDENT, cells[0])}


def plan_milestones(text):
    result = {}
    for cells in table_rows(text):
        if len(cells) < 3:
            continue
        match = re.match(r"^(Q(?:\d+|P|S|F)) —", cells[0])
        if match:
            requires, _, finalizes = cells[1].partition("; marker after ")
            result[match[1]] = {"requires": parse_dependencies(requires),
                                "finalizes_after": parse_dependencies(finalizes)}
    return result


def graph_for(tasks, milestones, qualification_gates=None):
    graph = {ident: list(task["dependencies"]) for ident, task in tasks.items()}
    for ident, gate in (qualification_gates or {}).items():
        graph[ident] = list(gate["dependencies"])
    for ident, task in tasks.items():
        graph[ident] += task.get("qualification_gates", [])
        for stage in task.get("stages", []):
            # Parent completion consumes each stage. Stage readiness inherits
            # only the core task dependencies, never the parent completion node.
            graph[stage["id"]] = list(dict.fromkeys(task["dependencies"] + stage["dependencies"] + stage.get("qualification_gates", [])))
            graph[ident].append(stage["id"])
        for condition in task.get("conditional_dependencies", []):
            if condition["when_milestone"] in milestones:
                graph[ident] += condition["dependencies"]
    return graph


def graph_problems(graph):
    missing = [(node, dep) for node, deps in graph.items() for dep in deps if dep not in graph]
    done, active, cycles = set(), set(), []
    def visit(node, path):
        if node in active:
            cycles.append(path + [node]); return
        if node in done:
            return
        active.add(node)
        for dep in graph.get(node, []):
            visit(dep, path + [node])
        active.remove(node); done.add(node)
    for node in graph:
        visit(node, [])
    return missing, cycles


def ancestors(graph, ident):
    found, pending = set(), list(graph.get(ident, []))
    while pending:
        node = pending.pop()
        if node not in found:
            found.add(node); pending.extend(graph.get(node, []))
    return found


def completion_problems(tasks, gates):
    problems = []
    states = {ident: task["state"] for ident, task in tasks.items()}
    states.update({stage["id"]: stage["state"] for task in tasks.values() for stage in task.get("stages", [])})
    for ident, task in tasks.items():
        if task["state"] in ("in_progress", "complete"):
            for gate in task.get("qualification_gates", []):
                if gates.get(gate, {}).get("state") != "passed":
                    problems.append(ident + " production requires passed " + gate)
        if task["state"] == "complete" and any(stage["state"] != "complete" for stage in task.get("stages", [])):
            problems.append(ident + " cannot complete before all acceptance stages")
        for stage in task.get("stages", []):
            if stage["state"] in ("in_progress", "complete"):
                for dep in task["dependencies"] + stage["dependencies"]:
                    if states.get(dep) != "complete":
                        problems.append(stage["id"] + " requires completed " + dep)
    return problems


def validate(ledger, text, docs=DOCS, reconciliation_audit=False):
    errors, checks = [], []
    def check(condition, message):
        (checks if condition else errors).append(message)
    expected, stages, declared_milestones = plan_packages(text), plan_stages(text), plan_milestones(text)
    tasks = {task["id"]: task for task in ledger["tasks"]}
    check(len(tasks) == len(ledger["tasks"]) == len(expected) == ledger["work_package_count"], "Unique package count agrees with the plan and ledger metadata")
    check(set(tasks) == set(expected), "Plan and ledger package IDs match")
    expected_groups = Counter("scientific" if ident.startswith("S") else "upstream" if ident.startswith("U") else "application" for ident in expected)
    groups = Counter(task.get("workstream") for task in tasks.values())
    check(groups == expected_groups == ledger["workstream_counts"], "Workstream counts agree with package identities and metadata")
    check(set(ledger["production_science_exemptions"]) == SCIENCE_EXEMPTIONS, "Only discovery/reference work and wave feasibility bypass production prerequisites")
    gates = ledger.get("qualification_gates", {})
    found_stages = {}
    for ident, row in expected.items():
        if ident not in tasks:
            continue
        task, deps = tasks[ident], set(row["dependencies"])
        if ident.startswith("B") or ident.startswith("S") and ident not in SCIENCE_EXEMPTIONS:
            deps.update(("A07", "A06"))
        check(set(task["dependencies"]) == deps, ident + " dependency reconciliation")
        check(task["title"] == row["title"], ident + " title reconciliation")
        check(set(task.get("qualification_gates", [])) == set(row["qualification_gates"]), ident + " scientific prerequisite reconciliation")
        check(task["state"] in ("pending", "in_progress", "complete", "blocked"), ident + " valid state")
        check(len(task["dependencies"]) == len(set(task["dependencies"])), ident + " unique dependencies")
        for gate in task.get("qualification_gates", []):
            check(gate in gates, ident + " qualification gate exists: " + gate)
        for spec in task.get("related_specifications", []) + ([task["specification"]] if task.get("specification") else []):
            check((docs.parent.parent / spec.split("#")[0]).is_file(), ident + " specification exists: " + spec)
        for stage in task.get("stages", []):
            sid = stage["id"]
            check(sid not in found_stages and sid not in tasks and sid.startswith(ident + "-"), sid + " is a distinct acceptance stage")
            found_stages[sid] = stage
            check(sid in stages, sid + " is declared in the plan")
            if sid in stages:
                check(stage["title"] == stages[sid]["title"] and set(stage["dependencies"]) == set(stages[sid]["dependencies"]), sid + " scope/dependencies agree")
            check(stage["state"] in ("pending", "in_progress", "complete", "blocked"), sid + " valid state")
    check(set(found_stages) == set(stages), "Acceptance stages are synchronized and not counted as packages")
    for ident, gate in gates.items():
        check(gate["state"] in ("pending", "passed", "failed", "inconclusive"), ident + " valid gate state")
        check((docs.parent.parent / gate["specification"]).is_file(), ident + " gate protocol exists")
        if gate["state"] == "passed":
            check(bool(gate.get("decision_record")) and (docs.parent.parent / gate["decision_record"]).is_file(), ident + " explicit decision record exists")
            check(bool(gate.get("validation")) and bool(gate.get("scientific_review")), ident + " independent evidence and scientific review recorded")
    check(set(gates) == {"FP-01"} and gates["FP-01"]["dependencies"] == ["S02"], "Finite-reflector gate depends on independent reference work, not its future implementation")
    for problem in completion_problems(tasks, gates):
        check(False, problem)
    milestones = ledger["release_milestones"]
    check(set(milestones) == set(declared_milestones), "All plan milestones are synchronized")
    check(milestones["QF"].get("finalizes_after") == ["R03"], "QF finalizes after local handoff")
    check(ledger["initial_delivery"]["milestones"] == ["Q0"], "Initial delivery requires only native scientific scope")
    for milestone, data in milestones.items():
        check(all(dep in tasks for dep in data["requires"]), milestone + " references actual packages")
        if milestone in declared_milestones:
            check(set(data["requires"]) == set(declared_milestones[milestone]["requires"]) and data.get("finalizes_after", []) == declared_milestones[milestone]["finalizes_after"], milestone + " plan requirements agree")
        conditions = [c for c in tasks["R02"].get("conditional_dependencies", []) if c["when_milestone"] == milestone]
        check(len(conditions) == 1 and set(conditions[0]["dependencies"]) == set(data["requires"]), milestone + " gates only its claimed scope")
    for ident, task in tasks.items():
        for condition in task.get("conditional_dependencies", []):
            check(condition["when_milestone"] in milestones, ident + " conditional milestone exists")
            check(all(dep in tasks for dep in condition["dependencies"]), ident + " conditional dependencies exist")
    graphs = {"application_base": graph_for(tasks, set(), gates), "delivery_i_q0": graph_for(tasks, {"Q0"}, gates),
              "full_physical": graph_for(tasks, set(milestones) - {"QS"}, gates), "full_with_exchange": graph_for(tasks, set(milestones), gates)}
    for scope, graph in graphs.items():
        missing, cycles = graph_problems(graph)
        check(not missing, scope + " has no missing dependencies: " + str(missing))
        check(not cycles, scope + " is acyclic: " + str(cycles))
    for milestone in milestones:
        missing, cycles = graph_problems(graph_for(tasks, {"Q0", milestone}, gates))
        check(not missing and not cycles, milestone + " scoped graph is valid")
    initial = ancestors(graphs["delivery_i_q0"], "R03")
    check(not (initial & {f"S{n:02}" for n in range(3, 24)} or "FP-01" in initial), "Later science and FP-01 do not block Delivery I")
    check("S19" not in ancestors(graphs["full_physical"], "R03"), "Manufacturer exchange is not a hidden physical-product prerequisite")
    check("U03" in tasks["R03"]["dependencies"], "Local handoff requires local contribution preparation")
    check(not any("U04" in deps for ident, deps in graphs["full_with_exchange"].items() if ident != "U04"), "External submission/acceptance cannot block local release")
    check("S02" not in tasks["A03"]["dependencies"] and "A04" not in tasks["S01"]["dependencies"], "Baseline/scientific contracts avoid reverse dependencies")
    check(set(ledger["required_platforms"]) == {"Windows", "macOS Intel (x86_64)", "macOS Apple Silicon (native arm64)", "Linux"}, "All four platform lanes retained")
    check(ledger["development_order"][:2] == ["existing_study_web_workbench", "web_project_lifecycle_flows"], "Browser workbench precedes lifecycle design")
    compatibility = (docs / "gates/legacy-compatibility.md").read_text()
    check(re.findall(r"^\| (COMP-\d+) \|", compatibility, re.M) == [f"COMP-{n:02}" for n in range(1, 13)], "Twelve compatibility cases retained")
    for ident in ("A03", "A05", "B1-03", "B6-03", "R01", "R02"):
        check("Docs/redesign/gates/legacy-compatibility.md" in tasks[ident]["related_specifications"], ident + " retains compatibility requirements")
    if reconciliation_audit:
        for source in ledger.get("reconciliation_inputs", [ledger["reconciliation_input"]]):
            old = json.loads((docs.parent.parent / source).read_text())
            for ident, record in old["original_records"].items():
                current = tasks[ident]
                check(current["state"] == record["state"], source + ": " + ident + " preserved state")
                check(current["base_commit"] == record["base_commit"], source + ": " + ident + " preserved base")
                if "integrated_prerequisite_commits" in record:
                    check(current.get("integrated_prerequisite_commits", []) == record["integrated_prerequisite_commits"], ident + " preserved prerequisite commits")
                prefix = current["validation"][:record["validation_count"]]
                check(hashlib.sha256(json.dumps(prefix, sort_keys=True).encode()).hexdigest() == record["validation_sha256"], source + ": " + ident + " preserved evidence")
            introduced = old.get("new_task_ids", [f"S{n:02}" for n in range(15)] + [f"U{n:02}" for n in range(5)])
            check(all(tasks[ident]["state"] == "pending" for ident in introduced), source + ": newly introduced tasks remain pending")
    return {"date": ledger["updated"], "scope": "Planning consistency only; no runtime, scientific, human or platform qualification", "work_packages": len(tasks), "workstreams": dict(groups), "task_states": dict(Counter(task["state"] for task in tasks.values())), "acceptance_stages": {key:value["state"] for key,value in found_stages.items()}, "qualification_gates": {key:value["state"] for key,value in gates.items()}, "graph_scopes": list(graphs), "reconciliation_audit": reconciliation_audit, "checks_passed": len(checks), "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconciliation-audit", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    ledger = json.loads((DOCS / "tasks.yaml").read_text())
    report = validate(ledger, (DOCS / "plan.md").read_text(), reconciliation_audit=args.reconciliation_audit)
    if args.report:
        destination = (ROOT / args.report).resolve()
        if not destination.is_relative_to(ROOT):
            raise SystemExit("Report must stay in the repository")
        files = ["plan.md", "tasks.yaml", "status.md", "contracts.md", "interactions.md", "gates/design-readiness.md", "gates/platform-qualification.md", "gates/legacy-compatibility.md", "gates/finite-reflector-feasibility.md", "decisions/0010-expanded-scope-staging-and-geometry.md", "decisions/0036-isimpa-project-format.md", "decisions/0037-spps-polygon-aware-receiver-sampling.md"]
        report["file_sha256"] = {name:digest(DOCS / name) for name in files}
        destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key:value for key,value in report.items() if key != "file_sha256"}, indent=2))
    raise SystemExit(1 if report["errors"] else 0)


if __name__ == "__main__":
    main()
