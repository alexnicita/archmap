"""Call graph analysis to map function/method invocations."""

from pathlib import Path
from typing import Any
from collections import defaultdict
import ast

import networkx as nx

from .base_analyzer import BaseAnalyzer


class CallGraphAnalyzer(BaseAnalyzer):
    """Analyzes function and method call relationships."""

    def __init__(self):
        self.call_graph = nx.DiGraph()
        self.function_definitions = {}

    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Build call graph showing function/method invocations.

        Args:
            repo_path: Path to repository
            code_samples: Code files to analyze

        Returns:
            Dictionary with call graph data
        """
        # First pass: collect all function definitions
        for file_path, content in code_samples.items():
            if not file_path.endswith('.py'):
                continue

            try:
                tree = ast.parse(content, filename=file_path)
                self._collect_definitions(tree, file_path)
            except:
                continue

        # Second pass: build call graph
        call_relationships = defaultdict(list)

        for file_path, content in code_samples.items():
            if not file_path.endswith('.py'):
                continue

            try:
                tree = ast.parse(content, filename=file_path)
                calls = self._extract_call_relationships(tree, file_path)
                for caller, callee in calls:
                    self.call_graph.add_edge(caller, callee)
                    call_relationships[caller].append(callee)
            except:
                continue

        # Analyze call graph
        analysis = {
            "call_relationships": dict(call_relationships),
            "total_functions": len(self.function_definitions),
            "total_calls": self.call_graph.number_of_edges(),
            "entry_points": self._find_entry_points(),
            "hotspots": self._find_hotspots(),
            "call_chains": self._find_call_chains(),
            "unreachable_functions": self._find_unreachable(),
        }

        return analysis

    def _collect_definitions(self, tree: ast.AST, file_path: str):
        """Collect all function and method definitions."""
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_name = node.name

                # For methods, include class name
                for parent in ast.walk(tree):
                    if isinstance(parent, ast.ClassDef) and node in parent.body:
                        func_name = f"{parent.name}.{node.name}"
                        break

                full_name = f"{file_path}::{func_name}"
                self.function_definitions[full_name] = {
                    "name": func_name,
                    "file": file_path,
                    "lineno": node.lineno,
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                }

    def _extract_call_relationships(self, tree: ast.AST, file_path: str) -> list[tuple[str, str]]:
        """Extract caller-callee relationships."""
        relationships = []

        # Find all function definitions and their calls
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                caller_name = node.name

                # Check if it's a method
                for parent in ast.walk(tree):
                    if isinstance(parent, ast.ClassDef) and node in parent.body:
                        caller_name = f"{parent.name}.{node.name}"
                        break

                caller_full = f"{file_path}::{caller_name}"

                # Find calls within this function
                for call_node in ast.walk(node):
                    if isinstance(call_node, ast.Call):
                        callee = self._get_call_name(call_node)
                        if callee:
                            relationships.append((caller_full, callee))

        return relationships

    def _get_call_name(self, call_node: ast.Call) -> str:
        """Extract function name from call node."""
        func = call_node.func

        if isinstance(func, ast.Name):
            return func.id
        elif isinstance(func, ast.Attribute):
            # Handle obj.method() calls
            if isinstance(func.value, ast.Name):
                return f"{func.value.id}.{func.attr}"
            return func.attr

        return ""

    def _find_entry_points(self, top_n: int = 10) -> list[dict]:
        """Find potential entry points (functions with no callers)."""
        entry_points = []

        for func_name in self.function_definitions:
            if self.call_graph.in_degree(func_name) == 0:
                out_degree = self.call_graph.out_degree(func_name)
                if out_degree > 0:  # Only include if it calls other functions
                    entry_points.append({
                        "function": func_name,
                        "calls_count": out_degree,
                    })

        # Sort by number of calls
        entry_points.sort(key=lambda x: x['calls_count'], reverse=True)
        return entry_points[:top_n]

    def _find_hotspots(self, top_n: int = 10) -> list[dict]:
        """Find frequently called functions."""
        hotspots = []

        for func_name in self.function_definitions:
            in_degree = self.call_graph.in_degree(func_name)
            if in_degree > 0:
                hotspots.append({
                    "function": func_name,
                    "called_by_count": in_degree,
                    "calls_count": self.call_graph.out_degree(func_name),
                })

        # Sort by number of callers
        hotspots.sort(key=lambda x: x['called_by_count'], reverse=True)
        return hotspots[:top_n]

    def _find_call_chains(self, max_length: int = 5) -> list[list[str]]:
        """Find longest call chains."""
        if self.call_graph.number_of_nodes() == 0:
            return []

        chains = []
        try:
            # Find paths from entry points
            entry_points = [f for f in self.function_definitions
                          if self.call_graph.in_degree(f) == 0]

            for entry in entry_points[:5]:  # Check first 5 entry points
                for target in self.function_definitions:
                    if entry != target:
                        try:
                            if nx.has_path(self.call_graph, entry, target):
                                path = nx.shortest_path(self.call_graph, entry, target)
                                if len(path) > 2:
                                    chains.append(path)
                        except:
                            continue

            # Sort by length and return longest chains
            chains.sort(key=len, reverse=True)
            return chains[:10]
        except:
            return []

    def _find_unreachable(self) -> list[str]:
        """Find functions that are never called."""
        unreachable = []

        for func_name in self.function_definitions:
            # Unreachable if no incoming edges and no outgoing edges
            if (self.call_graph.in_degree(func_name) == 0 and
                self.call_graph.out_degree(func_name) == 0):
                unreachable.append(func_name)

        return unreachable[:20]  # Return first 20

    def get_analysis_type(self) -> str:
        """Return analysis type identifier."""
        return "callgraph_analysis"
