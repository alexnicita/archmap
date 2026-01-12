"""AST-based code analyzer using tree-sitter."""

import ast
from pathlib import Path
from typing import Any
from collections import defaultdict

from .base_analyzer import BaseAnalyzer


class ASTAnalyzer(BaseAnalyzer):
    """Analyzes code structure using Abstract Syntax Trees."""

    def __init__(self):
        self.classes = []
        self.functions = []
        self.imports = []
        self.call_sites = []

    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Analyze Python code using AST parsing.

        Args:
            repo_path: Path to repository
            code_samples: Code files to analyze

        Returns:
            Dictionary with classes, functions, imports, and calls
        """
        classes_by_file = {}
        functions_by_file = {}
        imports_by_file = {}
        inheritance_map = {}
        method_calls = []

        for file_path, content in code_samples.items():
            if not file_path.endswith('.py'):
                continue

            try:
                tree = ast.parse(content, filename=file_path)

                # Extract classes
                classes = self._extract_classes(tree, file_path)
                if classes:
                    classes_by_file[file_path] = classes

                # Extract inheritance
                for cls in classes:
                    if cls.get('bases'):
                        inheritance_map[cls['name']] = cls['bases']

                # Extract functions
                functions = self._extract_functions(tree, file_path)
                if functions:
                    functions_by_file[file_path] = functions

                # Extract imports
                imports = self._extract_imports(tree)
                if imports:
                    imports_by_file[file_path] = imports

                # Extract method/function calls
                calls = self._extract_calls(tree, file_path)
                method_calls.extend(calls)

            except SyntaxError:
                continue
            except Exception:
                continue

        return {
            "classes": classes_by_file,
            "functions": functions_by_file,
            "imports": imports_by_file,
            "inheritance": inheritance_map,
            "method_calls": method_calls,
            "total_classes": sum(len(v) for v in classes_by_file.values()),
            "total_functions": sum(len(v) for v in functions_by_file.values()),
        }

    def _extract_classes(self, tree: ast.AST, file_path: str) -> list[dict]:
        """Extract class definitions from AST."""
        classes = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_info = {
                    "name": node.name,
                    "file": file_path,
                    "bases": [self._get_name(base) for base in node.bases],
                    "methods": [m.name for m in node.body if isinstance(m, ast.FunctionDef)],
                    "decorators": [self._get_name(d) for d in node.decorator_list],
                    "lineno": node.lineno,
                }
                classes.append(class_info)

        return classes

    def _extract_functions(self, tree: ast.AST, file_path: str) -> list[dict]:
        """Extract function definitions from AST."""
        functions = []

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Skip methods (functions inside classes)
                if any(isinstance(parent, ast.ClassDef) for parent in ast.walk(tree) if hasattr(parent, 'body') and node in parent.body):
                    continue

                func_info = {
                    "name": node.name,
                    "file": file_path,
                    "args": [arg.arg for arg in node.args.args],
                    "decorators": [self._get_name(d) for d in node.decorator_list],
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                    "lineno": node.lineno,
                }
                functions.append(func_info)

        return functions

    def _extract_imports(self, tree: ast.AST) -> list[dict]:
        """Extract import statements from AST."""
        imports = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "type": "import",
                        "module": alias.name,
                        "alias": alias.asname,
                    })
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append({
                        "type": "from_import",
                        "module": module,
                        "name": alias.name,
                        "alias": alias.asname,
                    })

        return imports

    def _extract_calls(self, tree: ast.AST, file_path: str) -> list[dict]:
        """Extract function/method calls from AST."""
        calls = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                call_info = {
                    "file": file_path,
                    "function": self._get_name(node.func),
                    "lineno": node.lineno if hasattr(node, 'lineno') else 0,
                }
                calls.append(call_info)

        return calls

    def _get_name(self, node: ast.AST) -> str:
        """Get the name from an AST node."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._get_name(node.value)}.{node.attr}"
        elif isinstance(node, ast.Call):
            return self._get_name(node.func)
        return str(node)

    def get_analysis_type(self) -> str:
        """Return analysis type identifier."""
        return "ast_analysis"
