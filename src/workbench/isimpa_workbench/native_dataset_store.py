"""Resolve retained dataset identities when a caller first inspects a run."""


class DatasetStore(dict):
    def __init__(self, service, records=()):
        super().__init__(records)
        self.service = service

    def __missing__(self, dataset_id):
        with self.service.lock:
            for job in self.service.jobs.values():
                if (
                    job.get("results_pending")
                    and dataset_id in job["dto"]["datasetIds"]
                ):
                    self.service.ensure_results(job)
                    if dict.__contains__(self, dataset_id):
                        return dict.__getitem__(self, dataset_id)
        raise KeyError(dataset_id)

    def get(self, dataset_id, default=None):
        try:
            return self[dataset_id]
        except KeyError:
            return default

    def copy(self):
        return DatasetStore(self.service, self)


def verify_retained_outputs(directory):
    """Check retained bytes before advertising recovered completion."""
    import json
    from pathlib import PurePosixPath
    from .execution import _hash
    from .wire_contract import ProtocolError

    manifest = json.loads((directory / "outputs.json").read_text())
    for artifact in manifest["artifacts"]:
        relative = PurePosixPath(artifact["relative_path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ProtocolError("Unsafe captured output path")
        path = directory.joinpath(*relative.parts)
        if not path.resolve().is_relative_to(directory.resolve()):
            raise ProtocolError("Captured output escapes its run directory")
        if _hash(path) != artifact["sha256"]:
            raise ProtocolError("Captured output checksum mismatch: " + str(relative))
