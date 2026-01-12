"""Dependency analysis using networkx for graph building."""

from pathlib import Path
from typing import Any
from collections import defaultdict
import re

import networkx as nx

from .base_analyzer import BaseAnalyzer


class DependencyAnalyzer(BaseAnalyzer):
    """Analyzes dependencies between modules and files."""

    def __init__(self):
        self.dependency_graph = nx.DiGraph()

    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Analyze dependencies between modules.

        Args:
            repo_path: Path to repository
            code_samples: Code files to analyze

        Returns:
            Dictionary with dependency graph data
        """
        dependencies = defaultdict(list)
        module_map = {}

        # Build module map
        for file_path in code_samples.keys():
            module_name = self._file_to_module(file_path)
            module_map[module_name] = file_path

        # Extract dependencies
        for file_path, content in code_samples.items():
            source_module = self._file_to_module(file_path)

            # Extract imports
            imports = self._extract_imports(content, file_path)

            for imp in imports:
                target_module = imp['module']

                # Add edge to graph
                self.dependency_graph.add_edge(source_module, target_module, type=imp['type'])

                dependencies[source_module].append({
                    "target": target_module,
                    "type": imp['type'],
                    "imported_names": imp.get('names', []),
                })

        # Analyze graph properties
        analysis_results = {
            "dependencies": dict(dependencies),
            "module_count": len(module_map),
            "dependency_count": self.dependency_graph.number_of_edges(),
            "cycles": self._detect_cycles(),
            "central_modules": self._find_central_modules(),
            "layers": self._detect_layers(),
            "clusters": self._detect_clusters(),
        }

        return analysis_results

    def _file_to_module(self, file_path: str) -> str:
        """Convert file path to module name."""
        # Remove extension and convert slashes to dots
        module = file_path.replace('/', '.').replace('\\', '.')

        # Remove .py, .js, .ts extensions
        for ext in ['.py', '.js', '.ts', '.tsx', '.jsx']:
            if module.endswith(ext):
                module = module[:-len(ext)]

        # Remove __init__
        if module.endswith('.__init__'):
            module = module[:-9]

        return module

    def _extract_imports(self, content: str, file_path: str) -> list[dict]:
        """Extract import statements from code."""
        imports = []

        # Python imports
        if file_path.endswith('.py'):
            # import X
            for match in re.finditer(r'^import\s+([\w.]+)(?:\s+as\s+\w+)?', content, re.MULTILINE):
                imports.append({
                    "type": "import",
                    "module": match.group(1),
                    "names": [],
                })

            # from X import Y
            for match in re.finditer(r'^from\s+([\w.]+)\s+import\s+(.+)', content, re.MULTILINE):
                module = match.group(1)
                names = [n.strip().split()[0] for n in match.group(2).split(',')]
                imports.append({
                    "type": "from_import",
                    "module": module,
                    "names": names,
                })

        # JavaScript/TypeScript imports
        elif file_path.endswith(('.js', '.ts', '.tsx', '.jsx')):
            # import X from 'Y'
            for match in re.finditer(r"import\s+.*?\s+from\s+['\"]([^'\"]+)['\"]", content):
                imports.append({
                    "type": "import",
                    "module": match.group(1),
                    "names": [],
                })

            # const X = require('Y')
            for match in re.finditer(r"require\(['\"]([^'\"]+)['\"]\)", content):
                imports.append({
                    "type": "require",
                    "module": match.group(1),
                    "names": [],
                })

        return imports

    def _detect_cycles(self) -> list[list[str]]:
        """Detect circular dependencies."""
        try:
            cycles = list(nx.simple_cycles(self.dependency_graph))
            return cycles[:10]  # Return first 10 cycles
        except:
            return []

    def _find_central_modules(self, top_n: int = 10) -> list[dict]:
        """Find modules with highest centrality."""
        if self.dependency_graph.number_of_nodes() == 0:
            return []

        try:
            # PageRank centrality
            pagerank = nx.pagerank(self.dependency_graph)

            # Sort by centrality
            sorted_modules = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)

            return [
                {
                    "module": module,
                    "centrality": score,
                    "in_degree": self.dependency_graph.in_degree(module),
                    "out_degree": self.dependency_graph.out_degree(module),
                }
                for module, score in sorted_modules[:top_n]
            ]
        except:
            return []

    def _detect_layers(self) -> dict[str, list[str]]:
        """Detect architectural layers based on dependency direction."""
        if self.dependency_graph.number_of_nodes() == 0:
            return {}

        try:
            # Topological sort (if DAG)
            if nx.is_directed_acyclic_graph(self.dependency_graph):
                layers = {}
                for node in nx.topological_sort(self.dependency_graph):
                    # Calculate layer depth (max distance from leaf nodes)
                    if self.dependency_graph.out_degree(node) == 0:
                        depth = 0
                    else:
                        depths = []
                        for successor in self.dependency_graph.successors(node):
                            if successor in layers:
                                depths.append(layers[successor]['depth'])
                        depth = max(depths) + 1 if depths else 0

                    layer_name = f"layer_{depth}"
                    if layer_name not in layers:
                        layers[layer_name] = []
                    layers[layer_name].append(node)

                return layers
        except:
            pass

        return {}

    def _detect_clusters(self) -> list[list[str]]:
        """Detect module clusters using community detection."""
        if self.dependency_graph.number_of_nodes() < 2:
            return []

        try:
            # Convert to undirected for community detection
            undirected = self.dependency_graph.to_undirected()

            # Use connected components as clusters
            clusters = list(nx.connected_components(undirected))

            # Return clusters with more than 1 node
            return [list(cluster) for cluster in clusters if len(cluster) > 1][:10]
        except:
            return []

    def get_analysis_type(self) -> str:
        """Return analysis type identifier."""
        return "dependency_analysis"
