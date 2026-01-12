"""Diagram formatters."""

from app.formatters.base_formatter import BaseFormatter, DetailLevel
from app.formatters.mermaid_formatter import MermaidFormatter
from app.formatters.lucid_formatter import LucidFormatter
from app.formatters.plantuml_formatter import PlantUMLFormatter
from app.models.schemas import OutputFormat


class FormatterFactory:
    """Factory for creating diagram formatters."""

    @staticmethod
    def get_formatter(
        output_format: OutputFormat,
        detail_level: DetailLevel = DetailLevel.STANDARD
    ):
        """Get the appropriate formatter for the output format.

        Args:
            output_format: Desired output format
            detail_level: Level of detail to include

        Returns:
            Formatter instance

        Raises:
            ValueError: If format is not supported
        """
        if output_format == OutputFormat.MERMAID:
            return MermaidFormatter(detail_level=detail_level)
        elif output_format == OutputFormat.LUCID:
            return LucidFormatter(detail_level=detail_level)
        elif output_format == OutputFormat.PLANTUML:
            return PlantUMLFormatter(detail_level=detail_level)
        else:
            raise ValueError(f"Unsupported output format: {output_format}")


__all__ = [
    "BaseFormatter",
    "DetailLevel",
    "MermaidFormatter",
    "LucidFormatter",
    "PlantUMLFormatter",
    "FormatterFactory",
]
