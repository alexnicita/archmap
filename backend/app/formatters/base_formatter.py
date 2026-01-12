"""Base class for diagram formatters."""

from abc import ABC, abstractmethod
from typing import Any
from enum import Enum


class DetailLevel(Enum):
    """Detail level for diagram generation."""
    MINIMAL = "minimal"  # High-level overview only
    STANDARD = "standard"  # Standard detail with main components
    DETAILED = "detailed"  # All components and relationships
    COMPREHENSIVE = "comprehensive"  # Maximum detail with metrics


class BaseFormatter(ABC):
    """Abstract base class for all diagram formatters."""

    def __init__(self, detail_level: DetailLevel = DetailLevel.STANDARD):
        """Initialize formatter with detail level.

        Args:
            detail_level: Level of detail to include in diagrams
        """
        self.detail_level = detail_level

    @abstractmethod
    def format(self, analysis: dict[str, Any]) -> str:
        """Format the analysis results into a diagram.

        Args:
            analysis: Architecture analysis results from LLM

        Returns:
            Formatted diagram string
        """
        pass

    @abstractmethod
    def get_format_name(self) -> str:
        """Get the name of this formatter.

        Returns:
            Format name (e.g., "mermaid", "plantuml")
        """
        pass

    def _filter_components_by_detail(self, components: list[dict]) -> list[dict]:
        """Filter components based on detail level.

        Args:
            components: Full list of components

        Returns:
            Filtered components based on detail level
        """
        if self.detail_level == DetailLevel.MINIMAL:
            # Only Core, Service, Database, External
            return [c for c in components if c.get("type") in [
                "Core", "Service", "Database", "External", "API"
            ]]
        elif self.detail_level == DetailLevel.STANDARD:
            # Core, Service, Database, External, major Modules
            return [c for c in components if c.get("type") not in [
                "Utility", "Helper"
            ]]
        else:
            # DETAILED or COMPREHENSIVE: show everything
            return components

    def _filter_relationships_by_detail(
        self,
        relationships: list[dict],
        filtered_components: list[dict]
    ) -> list[dict]:
        """Filter relationships to only include those between filtered components.

        Args:
            relationships: Full list of relationships
            filtered_components: Components that passed the filter

        Returns:
            Filtered relationships
        """
        component_names = {c.get("name") for c in filtered_components}
        return [
            r for r in relationships
            if r.get("from") in component_names and r.get("to") in component_names
        ]

    def _should_include_metrics(self) -> bool:
        """Check if metrics should be included based on detail level.

        Returns:
            True if metrics should be included
        """
        return self.detail_level in [DetailLevel.DETAILED, DetailLevel.COMPREHENSIVE]

    def _should_include_legend(self) -> bool:
        """Check if legend should be included.

        Returns:
            True if legend should be included
        """
        return self.detail_level in [DetailLevel.STANDARD, DetailLevel.DETAILED, DetailLevel.COMPREHENSIVE]

    def _should_include_external_services(self) -> bool:
        """Check if external services should be shown.

        Returns:
            True if external services should be included
        """
        return self.detail_level != DetailLevel.MINIMAL
