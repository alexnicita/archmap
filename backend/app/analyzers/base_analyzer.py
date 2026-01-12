"""Base analyzer interface for modular code analysis."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class BaseAnalyzer(ABC):
    """Abstract base class for code analyzers."""

    @abstractmethod
    async def analyze(self, repo_path: Path, code_samples: dict[str, str]) -> dict[str, Any]:
        """Analyze code and return structured results.

        Args:
            repo_path: Path to the repository
            code_samples: Dictionary mapping file paths to contents

        Returns:
            Dictionary containing analysis results
        """
        pass

    @abstractmethod
    def get_analysis_type(self) -> str:
        """Return the type of analysis this analyzer performs.

        Returns:
            String identifier for the analysis type
        """
        pass
