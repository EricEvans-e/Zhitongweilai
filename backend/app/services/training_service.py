from __future__ import annotations

from dataclasses import dataclass

from backend.app.domain.training.pipeline import TrainConfig, build_paths, run_all


@dataclass
class TrainingService:
    def run(self, project_root: str, cfg: TrainConfig) -> dict:
        paths = build_paths(project_root)
        return run_all(paths, cfg)
