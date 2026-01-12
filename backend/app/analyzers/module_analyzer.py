"""Module structure analyzer for understanding codebase organization."""

from pathlib import Path
from typing import Any
from collections import defaultdict
import os

from .base_analyzer import BaseAnalyzer


class ModuleAnalyzer(BaseAnalyzer):
    """Analyzes module structure and organization."""

    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Analyze module structure and organization.

        Args:
            repo_path: Path to repository
            code_samples: Code files to analyze

        Returns:
            Dictionary with module structure data
        """
        module_tree = {}
        packages = set()
        module_sizes = {}
        module_types = defaultdict(int)

        # Build module tree
        for file_path in code_samples.keys():
            parts = file_path.split('/')

            # Track packages
            if len(parts) > 1:
                package = '/'.join(parts[:-1])
                packages.add(package)

            # Build tree structure
            current = module_tree
            for part in parts[:-1]:
                if part not in current:
                    current[part] = {}
                current = current[part]

            # Add file
            filename = parts[-1]
            current[filename] = {
                "type": "file",
                "extension": Path(filename).suffix,
                "size": len(code_samples[file_path]),
            }

            # Track module sizes
            module = '/'.join(parts[:-1]) if len(parts) > 1 else "root"
            module_sizes[module] = module_sizes.get(module, 0) + len(code_samples[file_path])

            # Track file types
            ext = Path(filename).suffix
            module_types[ext] += 1

        # Analyze package structure
        package_analysis = self._analyze_packages(packages, code_samples)

        # Find feature modules
        features = self._identify_features(module_tree, code_samples)

        # Calculate cohesion metrics
        cohesion = self._calculate_cohesion(code_samples)

        return {
            "module_tree": module_tree,
            "total_packages": len(packages),
            "packages": list(packages),
            "module_sizes": module_sizes,
            "file_type_distribution": dict(module_types),
            "package_analysis": package_analysis,
            "features": features,
            "cohesion_metrics": cohesion,
            "largest_modules": self._find_largest_modules(module_sizes),
        }

    def _analyze_packages(self, packages: set, code_samples: dict) -> dict:
        """Analyze package structure."""
        package_info = {}

        for package in packages:
            files = [f for f in code_samples.keys() if f.startswith(package + '/')]

            package_info[package] = {
                "file_count": len(files),
                "depth": package.count('/') + 1,
                "has_init": any(f.endswith('__init__.py') for f in files),
                "subpackages": len([p for p in packages if p.startswith(package + '/') and p != package]),
            }

        return package_info

    def _identify_features(self, module_tree: dict, code_samples: dict) -> list[dict]:
        """Identify potential feature modules."""
        features = []

        # Look for common patterns
        feature_patterns = ['features', 'modules', 'services', 'components', 'domains']

        def traverse(tree, path=""):
            for key, value in tree.items():
                current_path = f"{path}/{key}" if path else key

                # Check if this looks like a feature module
                if isinstance(value, dict) and key.lower() in feature_patterns:
                    features.append({
                        "name": key,
                        "path": current_path,
                        "type": "feature_collection",
                    })
                elif isinstance(value, dict) and any(k for k in value if k != "type"):
                    # Recurse into subdirectories
                    if any(k in feature_patterns for k in str(current_path).lower().split('/')):
                        features.append({
                            "name": key,
                            "path": current_path,
                            "type": "feature_module",
                        })
                    traverse(value, current_path)

        traverse(module_tree)
        return features

    def _calculate_cohesion(self, code_samples: dict) -> dict:
        """Calculate module cohesion metrics."""
        # Group files by directory
        dir_files = defaultdict(list)
        for file_path in code_samples.keys():
            directory = os.path.dirname(file_path) or "root"
            dir_files[directory].append(file_path)

        cohesion_scores = {}
        for directory, files in dir_files.items():
            if len(files) > 1:
                # Simple cohesion metric based on naming similarity
                names = [os.path.basename(f) for f in files]
                common_prefixes = self._count_common_prefixes(names)

                cohesion_scores[directory] = {
                    "file_count": len(files),
                    "common_prefix_ratio": common_prefixes / len(files) if files else 0,
                }

        return cohesion_scores

    def _count_common_prefixes(self, names: list[str]) -> int:
        """Count files with common prefixes."""
        if not names:
            return 0

        prefixes = defaultdict(int)
        for name in names:
            # Extract prefix (first word before _ or .)
            parts = name.replace('.', '_').split('_')
            if parts:
                prefixes[parts[0]] += 1

        # Count files that share a prefix with at least one other file
        return sum(1 for count in prefixes.values() if count > 1)

    def _find_largest_modules(self, module_sizes: dict, top_n: int = 10) -> list[dict]:
        """Find largest modules by total code size."""
        modules = [
            {"module": name, "size": size}
            for name, size in module_sizes.items()
        ]

        modules.sort(key=lambda x: x['size'], reverse=True)
        return modules[:top_n]

    def get_analysis_type(self) -> str:
        """Return analysis type identifier."""
        return "module_analysis"
