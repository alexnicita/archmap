"""Orchestrator to coordinate multiple analyzers for comprehensive analysis."""

from pathlib import Path
from typing import Any
import asyncio

from .ast_analyzer import ASTAnalyzer
from .dependency_analyzer import DependencyAnalyzer
from .callgraph_analyzer import CallGraphAnalyzer
from .metrics_analyzer import MetricsAnalyzer
from .module_analyzer import ModuleAnalyzer
from .llm_analyzer import LLMAnalyzer


class AnalysisOrchestrator:
    """Coordinates multiple analyzers to produce comprehensive architecture analysis."""

    def __init__(self):
        self.analyzers = {
            "ast": ASTAnalyzer(),
            "dependencies": DependencyAnalyzer(),
            "callgraph": CallGraphAnalyzer(),
            "metrics": MetricsAnalyzer(),
            "modules": ModuleAnalyzer(),
        }
        self.llm_analyzer = LLMAnalyzer()

    async def analyze_repository(
        self,
        repo_path: Path,
        repo_structure: dict,
        key_files: dict[str, str],
        code_samples: dict[str, str],
    ) -> dict[str, Any]:
        """Run comprehensive analysis using all analyzers.

        Args:
            repo_path: Path to repository
            repo_structure: Repository structure from scanner
            key_files: Key configuration files
            code_samples: Code samples to analyze

        Returns:
            Comprehensive analysis dictionary
        """
        print("🔬 Running comprehensive multi-analyzer analysis...")

        # Run all static analyzers in parallel
        analysis_tasks = {
            name: analyzer.analyze(repo_path, code_samples)
            for name, analyzer in self.analyzers.items()
        }

        # Execute all analyses concurrently
        analysis_results = {}
        for name, task in analysis_tasks.items():
            try:
                print(f"   Running {name} analyzer...")
                result = await task
                analysis_results[name] = result
                print(f"   ✓ {name} complete")
            except Exception as e:
                print(f"   ✗ {name} failed: {e}")
                analysis_results[name] = {"error": str(e)}

        # Synthesize results for LLM
        print("   Synthesizing results...")
        synthesized_data = self._synthesize_results(analysis_results)

        # Run LLM analysis with enriched context
        print("   Running LLM synthesis...")
        llm_analysis = await self.llm_analyzer.analyze_architecture(
            repo_structure,
            key_files,
            code_samples,
            enriched_context=synthesized_data,
        )

        # Combine all results
        comprehensive_analysis = {
            "llm_synthesis": llm_analysis,
            "static_analysis": analysis_results,
            "metrics_summary": self._generate_metrics_summary(analysis_results),
            "recommendations": self._generate_recommendations(analysis_results),
        }

        return comprehensive_analysis

    def _synthesize_results(self, analysis_results: dict) -> dict:
        """Synthesize results from all analyzers into structured context."""
        synthesis = {}

        # AST insights
        if "ast" in analysis_results:
            ast_data = analysis_results["ast"]
            synthesis["code_structure"] = {
                "total_classes": ast_data.get("total_classes", 0),
                "total_functions": ast_data.get("total_functions", 0),
                "inheritance_relationships": len(ast_data.get("inheritance", {})),
                "method_call_count": len(ast_data.get("method_calls", [])),
            }

        # Dependency insights
        if "dependencies" in analysis_results:
            dep_data = analysis_results["dependencies"]
            synthesis["dependencies"] = {
                "module_count": dep_data.get("module_count", 0),
                "dependency_count": dep_data.get("dependency_count", 0),
                "has_cycles": len(dep_data.get("cycles", [])) > 0,
                "central_modules": dep_data.get("central_modules", [])[:5],
                "layers_detected": len(dep_data.get("layers", {})),
            }

        # Call graph insights
        if "callgraph" in analysis_results:
            cg_data = analysis_results["callgraph"]
            synthesis["call_patterns"] = {
                "entry_points": len(cg_data.get("entry_points", [])),
                "hotspots": cg_data.get("hotspots", [])[:5],
                "longest_chain_length": (
                    max(len(chain) for chain in cg_data.get("call_chains", []))
                    if cg_data.get("call_chains") else 0
                ),
            }

        # Metrics insights
        if "metrics" in analysis_results:
            metrics_data = analysis_results["metrics"].get("summary", {})
            synthesis["quality_metrics"] = {
                "files_analyzed": metrics_data.get("files_analyzed", 0),
                "average_maintainability": metrics_data.get("average_maintainability", 0),
                "high_complexity_files": len(metrics_data.get("high_complexity_files", [])),
            }

        # Module insights
        if "modules" in analysis_results:
            mod_data = analysis_results["modules"]
            synthesis["module_organization"] = {
                "total_packages": mod_data.get("total_packages", 0),
                "features_identified": len(mod_data.get("features", [])),
                "largest_modules": mod_data.get("largest_modules", [])[:5],
            }

        return synthesis

    def _generate_metrics_summary(self, analysis_results: dict) -> dict:
        """Generate high-level metrics summary."""
        summary = {
            "complexity": "unknown",
            "maintainability": "unknown",
            "modularity": "unknown",
            "test_coverage": "unknown",
        }

        # Complexity assessment
        if "metrics" in analysis_results:
            metrics = analysis_results["metrics"].get("summary", {})
            complexity_dist = metrics.get("complexity_distribution", {})

            high_complexity = complexity_dist.get("D", 0) + complexity_dist.get("F", 0)
            total = sum(complexity_dist.values()) or 1

            if high_complexity / total > 0.3:
                summary["complexity"] = "high"
            elif high_complexity / total > 0.1:
                summary["complexity"] = "medium"
            else:
                summary["complexity"] = "low"

            # Maintainability assessment
            avg_maint = metrics.get("average_maintainability", 0)
            if avg_maint > 65:
                summary["maintainability"] = "high"
            elif avg_maint > 40:
                summary["maintainability"] = "medium"
            else:
                summary["maintainability"] = "low"

        # Modularity assessment
        if "dependencies" in analysis_results:
            dep_data = analysis_results["dependencies"]
            has_cycles = len(dep_data.get("cycles", [])) > 0

            if has_cycles:
                summary["modularity"] = "needs_improvement"
            elif dep_data.get("layers_detected", 0) > 2:
                summary["modularity"] = "good"
            else:
                summary["modularity"] = "moderate"

        return summary

    def _generate_recommendations(self, analysis_results: dict) -> list[str]:
        """Generate actionable recommendations based on analysis."""
        recommendations = []

        # Complexity recommendations
        if "metrics" in analysis_results:
            metrics = analysis_results["metrics"].get("summary", {})
            high_complexity = metrics.get("high_complexity_files", [])

            if len(high_complexity) > 5:
                recommendations.append(
                    f"Found {len(high_complexity)} files with high complexity. "
                    "Consider refactoring to reduce cyclomatic complexity."
                )

            low_maint = metrics.get("low_maintainability_files", [])
            if len(low_maint) > 3:
                recommendations.append(
                    f"Found {len(low_maint)} files with low maintainability index. "
                    "Focus on improving code quality in these files."
                )

        # Dependency recommendations
        if "dependencies" in analysis_results:
            dep_data = analysis_results["dependencies"]
            cycles = dep_data.get("cycles", [])

            if len(cycles) > 0:
                recommendations.append(
                    f"Detected {len(cycles)} circular dependencies. "
                    "Break these cycles to improve modularity."
                )

        # Call graph recommendations
        if "callgraph" in analysis_results:
            cg_data = analysis_results["callgraph"]
            unreachable = cg_data.get("unreachable_functions", [])

            if len(unreachable) > 10:
                recommendations.append(
                    f"Found {len(unreachable)} potentially unreachable functions. "
                    "Consider removing dead code."
                )

        # Module recommendations
        if "modules" in analysis_results:
            mod_data = analysis_results["modules"]
            features = mod_data.get("features", [])

            if len(features) < 3 and mod_data.get("total_packages", 0) > 10:
                recommendations.append(
                    "Consider organizing code into clear feature modules "
                    "for better separation of concerns."
                )

        if not recommendations:
            recommendations.append("Code structure looks good! No major issues detected.")

        return recommendations
