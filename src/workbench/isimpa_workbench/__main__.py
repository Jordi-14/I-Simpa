"""Native application entry point and a real, GUI-independent study command."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="I-Simpa four-workspace integration candidate")
    parser.add_argument("project", nargs="?", type=Path, help="Existing I-Simpa .proj archive")
    parser.add_argument("--project", dest="project_option", type=Path)
    parser.add_argument("--headless", action="store_true", help="Inspect a project or run an existing engine without Qt")
    parser.add_argument("--method", choices=("ctr", "spps"), default="ctr")
    parser.add_argument("--engine", type=Path, help="Run this actual engine in a frozen context (headless mode)")
    parser.add_argument("--runs", type=Path, default=Path("workbench-runs"))
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--save-copy", type=Path)
    args = parser.parse_args(argv)
    path = args.project_option or args.project
    if args.headless and path is None:
        parser.error("--headless requires a project path")
    from .model import ProjectDocument
    try:
        document = ProjectDocument.open(path) if path else None
        if args.headless:
            from .contracts import JobState
            info = {"project_id": document.project_id, "scenario_id": document.scenario_id,
                    "entities": len(document.entities()), "read_only": document.read_only}
            if args.engine:
                from .execution import JobSupervisor, prepare_run
                snapshot, stages = prepare_run(document, args.method, args.engine, args.runs)
                supervisor = JobSupervisor()
                try:
                    supervisor.submit(snapshot, stages)
                    completed = supervisor.wait(snapshot.run_id, args.timeout)
                    if completed is None:
                        supervisor.cancel(snapshot.run_id)
                        supervisor.wait(snapshot.run_id, 10)
                        info["error"] = "Calculation timeout; cancellation requested"
                    state = supervisor.state(snapshot.run_id)
                    info["run_id"], info["state"] = snapshot.run_id, state.value
                    info["directory"] = str(snapshot.directory)
                    info["events"] = [{"state": event.state.value, "message": event.message}
                                      for event in supervisor.drain_events()]
                    if state != JobState.SUCCEEDED:
                        print(json.dumps(info, indent=2))
                        return 1
                finally:
                    supervisor.close()
            if args.save_copy:
                document.save_copy(args.save_copy)
                info["saved_copy"] = str(args.save_copy)
            print(json.dumps(info, indent=2))
            return 0
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QIcon
        from .ui import MainWindow
        application = QApplication.instance() or QApplication(sys.argv[:1])
        application.setApplicationName("I-Simpa Workbench")
        application.setOrganizationName("I-Simpa")
        icon = Path(__file__).resolve().parents[2] / "isimpa/isimpa.png"
        if icon.is_file():
            application.setWindowIcon(QIcon(str(icon)))
        window = MainWindow(document)
        window.show()
        return application.exec()
    except ImportError as error:
        print(f"Missing application dependency: {error}. Install src/workbench[gui] in a virtual environment.", file=sys.stderr)
        return 2
    except (OSError, ValueError, TimeoutError) as error:
        print(f"I-Simpa: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
