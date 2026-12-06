"""Read-only adapters for original experiments; never execute notebook cells."""

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class ResearchSource:
    notebook: str

    def source(self) -> str:
        path = (ROOT / self.notebook).resolve()
        allowed = (ROOT / "research/notebooks").resolve()
        if not path.is_relative_to(allowed) or path.suffix != ".ipynb":
            raise ValueError("Research source must be a repository notebook")
        document = json.loads(path.read_text())
        return "\n\n".join(
            "".join(cell.get("source", []))
            for cell in document["cells"]
            if cell["cell_type"] == "code"
        )
