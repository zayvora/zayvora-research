#!/usr/bin/env python3
"""Research Tracker - Tracks infrastructure experiments and research notes."""

import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class Experiment:
    """Represents a research experiment."""
    experiment_id: str
    name: str
    description: str
    status: str = "planning"  # planning, running, completed, failed
    repository: str = "zayvora-research"
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    results: Optional[Dict] = None
    notes: List[str] = None
    metrics: Optional[Dict] = None

    def __post_init__(self):
        if self.notes is None:
            self.notes = []
        if self.results is None:
            self.results = {}
        if self.metrics is None:
            self.metrics = {}


class ResearchTracker:
    """Tracks research experiments and generates reports."""

    STATUS_OPTIONS = ["planning", "running", "completed", "failed"]

    def __init__(self, experiments_dir: str = "experiments"):
        self.experiments_dir = Path(experiments_dir)
        self.experiments_dir.mkdir(exist_ok=True)
        self.experiments: Dict[str, Experiment] = self._load_experiments()

    def _load_experiments(self) -> Dict[str, Experiment]:
        """Load experiments from directory."""
        experiments = {}
        for exp_file in self.experiments_dir.glob("*.json"):
            with open(exp_file) as f:
                data = json.load(f)
                exp = Experiment(**data)
                experiments[exp.experiment_id] = exp
        return experiments

    def _save_experiment(self, experiment: Experiment):
        """Save experiment to file."""
        exp_file = self.experiments_dir / f"{experiment.experiment_id}.json"
        with open(exp_file, "w") as f:
            json.dump(asdict(experiment), f, indent=2)

    def create_experiment(
        self,
        name: str,
        description: str,
        repository: str = "zayvora-research",
    ) -> Experiment:
        """Create a new experiment."""
        exp_id = f"exp_{int(datetime.now().timestamp())}"
        experiment = Experiment(
            experiment_id=exp_id,
            name=name,
            description=description,
            repository=repository,
        )
        self.experiments[exp_id] = experiment
        self._save_experiment(experiment)
        return experiment

    def start_experiment(self, experiment_id: str) -> Experiment:
        """Start running an experiment."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        exp.status = "running"
        exp.started_at = datetime.now().isoformat()
        self._save_experiment(exp)
        return exp

    def add_note(self, experiment_id: str, note: str) -> Experiment:
        """Add a research note to an experiment."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        exp.notes.append(f"[{datetime.now().isoformat()}] {note}")
        self._save_experiment(exp)
        return exp

    def add_metric(self, experiment_id: str, metric_name: str, value: float):
        """Add a metric measurement."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        exp.metrics[metric_name] = value
        self._save_experiment(exp)

    def complete_experiment(
        self,
        experiment_id: str,
        results: Dict,
    ) -> Experiment:
        """Mark experiment as completed."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        exp.status = "completed"
        exp.completed_at = datetime.now().isoformat()
        exp.results = results
        self._save_experiment(exp)
        return exp

    def fail_experiment(self, experiment_id: str, reason: str) -> Experiment:
        """Mark experiment as failed."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        exp.status = "failed"
        exp.completed_at = datetime.now().isoformat()
        exp.notes.append(f"[FAILED] {reason}")
        self._save_experiment(exp)
        return exp

    def list_experiments(self, status: Optional[str] = None) -> List[Experiment]:
        """List experiments."""
        exps = self.experiments.values()
        if status:
            exps = [e for e in exps if e.status == status]
        return sorted(exps, key=lambda x: x.started_at or x.experiment_id)

    def get_experiment(self, experiment_id: str) -> Experiment:
        """Get experiment details."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")
        return self.experiments[experiment_id]

    def generate_report(self, experiment_id: str) -> str:
        """Generate experiment report."""
        if experiment_id not in self.experiments:
            raise ValueError(f"Experiment not found: {experiment_id}")

        exp = self.experiments[experiment_id]
        report = f"""
# Experiment Report: {exp.name}

## Overview
- **ID**: {exp.experiment_id}
- **Status**: {exp.status}
- **Repository**: {exp.repository}
- **Description**: {exp.description}

## Timeline
- **Started**: {exp.started_at or 'Not started'}
- **Completed**: {exp.completed_at or 'Ongoing'}

## Metrics
"""
        if exp.metrics:
            for metric, value in exp.metrics.items():
                report += f"- {metric}: {value}\n"
        else:
            report += "- None recorded\n"

        report += "\n## Results\n"
        if exp.results:
            for key, value in exp.results.items():
                report += f"- {key}: {value}\n"
        else:
            report += "- No results\n"

        report += "\n## Notes\n"
        if exp.notes:
            for note in exp.notes:
                report += f"- {note}\n"
        else:
            report += "- No notes\n"

        return report


def main():
    """CLI interface for research tracking."""
    parser = argparse.ArgumentParser(description="Zayvora Research Tracker")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Create experiment
    create_parser = subparsers.add_parser("create", help="Create experiment")
    create_parser.add_argument("name", help="Experiment name")
    create_parser.add_argument("--description", required=True, help="Description")
    create_parser.add_argument("--repo", default="zayvora-research", help="Repository")

    # Start experiment
    start_parser = subparsers.add_parser("start", help="Start experiment")
    start_parser.add_argument("experiment_id", help="Experiment ID")

    # Add note
    note_parser = subparsers.add_parser("note", help="Add note to experiment")
    note_parser.add_argument("experiment_id", help="Experiment ID")
    note_parser.add_argument("note", help="Note text")

    # Add metric
    metric_parser = subparsers.add_parser("metric", help="Add metric")
    metric_parser.add_argument("experiment_id", help="Experiment ID")
    metric_parser.add_argument("metric_name", help="Metric name")
    metric_parser.add_argument("value", type=float, help="Metric value")

    # Complete experiment
    complete_parser = subparsers.add_parser("complete", help="Mark as completed")
    complete_parser.add_argument("experiment_id", help="Experiment ID")

    # List experiments
    list_parser = subparsers.add_parser("list", help="List experiments")
    list_parser.add_argument("--status", help="Filter by status")

    # Get experiment
    get_parser = subparsers.add_parser("get", help="Get experiment details")
    get_parser.add_argument("experiment_id", help="Experiment ID")

    # Report
    report_parser = subparsers.add_parser("report", help="Generate report")
    report_parser.add_argument("experiment_id", help="Experiment ID")

    args = parser.parse_args()
    tracker = ResearchTracker()

    try:
        if args.command == "create":
            exp = tracker.create_experiment(
                name=args.name,
                description=args.description,
                repository=args.repo,
            )
            print(f"✓ Experiment created: {exp.experiment_id}")
            print(f"  Name: {exp.name}")

        elif args.command == "start":
            exp = tracker.start_experiment(args.experiment_id)
            print(f"✓ Experiment started: {exp.experiment_id}")

        elif args.command == "note":
            tracker.add_note(args.experiment_id, args.note)
            print(f"✓ Note added to {args.experiment_id}")

        elif args.command == "metric":
            tracker.add_metric(
                args.experiment_id, args.metric_name, args.value
            )
            print(f"✓ Metric {args.metric_name}={args.value} recorded")

        elif args.command == "complete":
            tracker.complete_experiment(args.experiment_id, {})
            print(f"✓ Experiment {args.experiment_id} completed")

        elif args.command == "list":
            exps = tracker.list_experiments(args.status)
            print(f"\n{len(exps)} experiment(s):")
            for exp in exps:
                print(f"  [{exp.status}] {exp.experiment_id}: {exp.name}")

        elif args.command == "get":
            exp = tracker.get_experiment(args.experiment_id)
            print(f"\nExperiment: {exp.experiment_id}")
            print(f"  Name: {exp.name}")
            print(f"  Status: {exp.status}")
            print(f"  Repository: {exp.repository}")

        elif args.command == "report":
            report = tracker.generate_report(args.experiment_id)
            print(report)

        else:
            parser.print_help()

    except Exception as e:
        print(f"✗ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
