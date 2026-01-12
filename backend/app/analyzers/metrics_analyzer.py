"""Code metrics analysis using radon and lizard."""

from pathlib import Path
from typing import Any
from collections import defaultdict

try:
    from radon.complexity import cc_visit
    from radon.metrics import mi_visit, h_visit
    from radon.raw import analyze
    RADON_AVAILABLE = True
except ImportError:
    RADON_AVAILABLE = False

from .base_analyzer import BaseAnalyzer


class MetricsAnalyzer(BaseAnalyzer):
    """Analyzes code complexity and quality metrics."""

    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Analyze code metrics.

        Args:
            repo_path: Path to repository
            code_samples: Code files to analyze

        Returns:
            Dictionary with complexity metrics
        """
        if not RADON_AVAILABLE:
            return {
                "error": "Radon not available",
                "total_files": len(code_samples),
            }

        file_metrics = {}
        complexity_distribution = defaultdict(int)
        maintainability_scores = []

        for file_path, content in code_samples.items():
            if not file_path.endswith('.py'):
                continue

            try:
                metrics = self._analyze_file(content, file_path)
                if metrics:
                    file_metrics[file_path] = metrics

                    # Track distribution
                    for item in metrics.get('complexity', []):
                        complexity_distribution[item['complexity_grade']] += 1

                    # Track maintainability
                    if 'maintainability_index' in metrics:
                        maintainability_scores.append(metrics['maintainability_index'])

            except:
                continue

        # Calculate summary statistics
        summary = {
            "files_analyzed": len(file_metrics),
            "complexity_distribution": dict(complexity_distribution),
            "average_maintainability": (
                sum(maintainability_scores) / len(maintainability_scores)
                if maintainability_scores else 0
            ),
            "high_complexity_files": self._find_complex_files(file_metrics),
            "low_maintainability_files": self._find_low_maintainability(file_metrics),
        }

        return {
            "summary": summary,
            "file_metrics": file_metrics,
        }

    def _analyze_file(self, content: str, file_path: str) -> dict:
        """Analyze a single file."""
        if not RADON_AVAILABLE:
            return {}

        metrics = {}

        try:
            # Cyclomatic complexity
            complexity = cc_visit(content)
            metrics['complexity'] = [
                {
                    "name": item.name,
                    "complexity": item.complexity,
                    "complexity_grade": self._complexity_grade(item.complexity),
                    "lineno": item.lineno,
                }
                for item in complexity
            ]

            # Maintainability index
            mi = mi_visit(content, multi=False)
            metrics['maintainability_index'] = mi

            # Halstead metrics
            halstead = h_visit(content)
            if halstead:
                metrics['halstead'] = {
                    "difficulty": halstead.difficulty if hasattr(halstead, 'difficulty') else 0,
                    "effort": halstead.effort if hasattr(halstead, 'effort') else 0,
                    "volume": halstead.volume if hasattr(halstead, 'volume') else 0,
                }

            # Raw metrics (LOC, comments, etc.)
            raw = analyze(content)
            metrics['raw'] = {
                "loc": raw.loc,
                "sloc": raw.sloc,
                "comments": raw.comments,
                "blank": raw.blank,
            }

        except:
            pass

        return metrics

    def _complexity_grade(self, complexity: int) -> str:
        """Convert complexity score to grade."""
        if complexity <= 5:
            return "A"
        elif complexity <= 10:
            return "B"
        elif complexity <= 20:
            return "C"
        elif complexity <= 30:
            return "D"
        else:
            return "F"

    def _find_complex_files(self, file_metrics: dict, top_n: int = 10) -> list[dict]:
        """Find files with highest complexity."""
        complex_files = []

        for file_path, metrics in file_metrics.items():
            if 'complexity' in metrics:
                avg_complexity = (
                    sum(item['complexity'] for item in metrics['complexity'])
                    / len(metrics['complexity'])
                    if metrics['complexity'] else 0
                )
                complex_files.append({
                    "file": file_path,
                    "average_complexity": avg_complexity,
                    "function_count": len(metrics['complexity']),
                })

        complex_files.sort(key=lambda x: x['average_complexity'], reverse=True)
        return complex_files[:top_n]

    def _find_low_maintainability(self, file_metrics: dict, top_n: int = 10) -> list[dict]:
        """Find files with lowest maintainability."""
        low_maint = []

        for file_path, metrics in file_metrics.items():
            if 'maintainability_index' in metrics:
                low_maint.append({
                    "file": file_path,
                    "maintainability_index": metrics['maintainability_index'],
                })

        low_maint.sort(key=lambda x: x['maintainability_index'])
        return low_maint[:top_n]

    def get_analysis_type(self) -> str:
        """Return analysis type identifier."""
        return "metrics_analysis"
