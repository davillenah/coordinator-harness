"""The registry: which harnesses exist and where they live. Pure data, no harness code is ever imported."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

VERSION_LINE = re.compile(r'^CONTRACT_VERSION\s*=\s*"([^"]+)"', re.MULTILINE)


class CoordinatorError(Exception):
    """Anything the coordinator refuses to do."""


@dataclass(frozen=True)
class Harness:
    id: str
    discipline: str
    directory: Path
    entry: str
    contract_file: str
    handoff_dir: str
    profiles_dir: str
    folder: str = ""
    questionnaire_dir: str = ""

    @property
    def subfolder(self):
        """Name of this harness's folder inside a project (defaults to the discipline name)."""
        return self.folder or self.discipline

    @property
    def exists(self):
        return (self.directory / self.entry).is_file()

    def contract_version(self):
        """Read the contract version as text from the harness's envelope file; the harness is never imported."""
        found = VERSION_LINE.search((self.directory / self.contract_file).read_text(encoding="utf-8"))
        if not found:
            raise CoordinatorError(f"{self.id}: no CONTRACT_VERSION in {self.contract_file}")
        return found.group(1)

    def profiles(self):
        folder = self.directory / self.profiles_dir
        return sorted(p.stem for p in folder.glob("*.json")) if folder.is_dir() else []

    def catalog(self):
        """Output names each profile can publish, read as text from the profile files: ``{profile: [names]}``."""
        folder = self.directory / self.profiles_dir
        files = sorted(folder.glob("*.json")) if folder.is_dir() else []
        return {f.stem: list(json.loads(f.read_text(encoding="utf-8")).get("outputs", [])) for f in files}


class Registry:
    def __init__(self, harnesses, projects=None):
        self._harnesses = {h.id: h for h in harnesses}
        self.projects = projects

    @classmethod
    def load(cls, file, workspace=None):
        file = Path(file)
        data = json.loads(file.read_text(encoding="utf-8"))
        root = Path(workspace) if workspace else (file.parent / data.get("workspace", "..")).resolve()
        harnesses = [Harness(name, spec["discipline"], root / spec["path"], spec["entry"], spec["contract_file"],
                             spec["handoff_dir"], spec["profiles_dir"], spec.get("folder", ""), spec.get("questionnaire_dir", "")) for name, spec in data["harnesses"].items()]
        projects = (file.parent / data["projects"]).resolve() if data.get("projects") else None
        return cls(harnesses, projects)

    def get(self, harness_id):
        if harness_id not in self._harnesses:
            raise CoordinatorError(f"unknown harness {harness_id!r}; known: {', '.join(self._harnesses)}")
        return self._harnesses[harness_id]

    def by_discipline(self, discipline):
        return [h for h in self._harnesses.values() if h.discipline == discipline]

    def all(self):
        return list(self._harnesses.values())
