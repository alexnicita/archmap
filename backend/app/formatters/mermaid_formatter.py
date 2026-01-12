"""Professional Mermaid flowchart formatter for system architecture diagrams.

Implements industry best practices from:
- C4 Model (c4model.com)
- AWS Architecture Center
- Google Cloud Architecture Framework
- Azure AI Agent Design Patterns
"""

from datetime import datetime
from typing import Literal
from .base_formatter import BaseFormatter, DetailLevel


class MermaidFormatter(BaseFormatter):
    """Converts architecture analysis to professional Mermaid flowchart diagrams."""

    # Professional color themes
    THEMES = {
        "professional": {
            "presentation": "fill:#f5f5f5,stroke:#333,stroke-width:2px,color:#000",
            "application": "fill:#e0e0e0,stroke:#333,stroke-width:2px,color:#000",
            "domain": "fill:#bdbdbd,stroke:#333,stroke-width:3px,color:#000",
            "infrastructure": "fill:#9e9e9e,stroke:#333,stroke-width:2px,color:#000",
            "external": "fill:#757575,stroke:#333,stroke-width:2px,color:#fff",
            "database": "fill:#fff9c4,stroke:#f57f17,stroke-width:3px,color:#000",
        },
        "tech": {
            "presentation": "fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#000",
            "application": "fill:#bbdefb,stroke:#1976d2,stroke-width:2px,color:#000",
            "domain": "fill:#90caf9,stroke:#1e88e5,stroke-width:3px,color:#000",
            "infrastructure": "fill:#64b5f6,stroke:#2196f3,stroke-width:2px,color:#000",
            "external": "fill:#42a5f5,stroke:#1976d2,stroke-width:2px,color:#fff",
            "database": "fill:#fff59d,stroke:#f9a825,stroke-width:3px,color:#000",
        },
        "cloud": {
            "presentation": "fill:#ff9900,stroke:#ec7211,stroke-width:2px,color:#000",
            "application": "fill:#527fff,stroke:#2e5bff,stroke-width:2px,color:#fff",
            "domain": "fill:#00a1c9,stroke:#007fa3,stroke-width:3px,color:#fff",
            "infrastructure": "fill:#7aa116,stroke:#5d7c0f,stroke-width:2px,color:#fff",
            "external": "fill:#8c4fff,stroke:#6939d1,stroke-width:2px,color:#fff",
            "database": "fill:#ff6384,stroke:#d93636,stroke-width:3px,color:#fff",
        },
    }

    # Layer labels (professional, no emojis)
    LAYER_LABELS = {
        "presentation": "Presentation Layer",
        "application": "Application Layer",
        "domain": "Domain Layer",
        "infrastructure": "Infrastructure Layer",
        "external": "External Services",
    }

    def __init__(
        self,
        theme: Literal["professional", "tech", "cloud"] = "professional",
        detail_level: DetailLevel = DetailLevel.STANDARD,
    ):
        """Initialize formatter with theme and detail level.

        Args:
            theme: Color theme for diagram styling
            detail_level: Level of detail to include
        """
        super().__init__(detail_level)
        self.theme = theme

    def format(self, analysis: dict) -> str:
        """Convert analysis to professional Mermaid flowchart.

        Args:
            analysis: Architecture analysis from LLM

        Returns:
            Professional Mermaid flowchart diagram
        """
        components = analysis.get("components", [])
        relationships = analysis.get("relationships", [])

        # Filter components based on detail level
        filtered_components = self._filter_components_by_detail(components)
        filtered_relationships = self._filter_relationships_by_detail(
            relationships, filtered_components
        )

        diagram = self._build_flowchart(
            analysis, filtered_components, filtered_relationships
        )
        return diagram

    def get_format_name(self) -> str:
        """Get the name of this formatter.

        Returns:
            Format name
        """
        return "mermaid"

    def _build_flowchart(
        self, analysis: dict, components: list, relationships: list
    ) -> str:
        """Build a professional layered flowchart."""

        # Determine flow direction based on architecture type
        arch_style = analysis.get("architecture_style", "layered")
        direction = (
            "TB"
            if arch_style in ["layered", "hexagonal", "onion", "agent-based"]
            else "LR"
        )

        lines = [f"flowchart {direction}"]

        # Add Mermaid configuration for better rendering
        lines.append(
            "    %%{init: {'theme':'base', 'themeVariables': {'fontSize':'16px'}}}%%"
        )
        lines.append("")

        # Add professional metadata
        lines.extend(self._add_metadata(analysis))

        # Add legend
        lines.extend(self._add_legend())

        # Group components by layer
        layers = self._group_by_layer(components)
        component_ids = {}
        counter = 1

        # Layer order for display (top to bottom)
        layer_order = [
            "presentation",
            "application",
            "domain",
            "infrastructure",
            "external",
        ]

        # Define each layer as a subgraph
        for layer_name in layer_order:
            if layer_name not in layers or not layers[layer_name]:
                continue

            layer_label = self.LAYER_LABELS.get(layer_name, layer_name.title())

            # Start subgraph with proper spacing
            lines.append(f'    subgraph {layer_name}["{layer_label}"]')

            # Add components in this layer
            for component in layers[layer_name]:
                comp_id = f"comp{counter}"
                component_ids[component["name"]] = comp_id
                counter += 1

                # Get node definition with appropriate shape
                node_def = self._create_node(comp_id, component)
                lines.append(f"        {node_def}")

            lines.append("    end")
            lines.append("")  # Visual separation between layers

        # Add relationships with proper grouping
        if relationships:
            lines.append("    %% Relationships")

            # Group by type for better organization
            data_rels = []
            sync_rels = []
            async_rels = []

            for rel in relationships:
                from_name = rel.get("from", "")
                to_name = rel.get("to", "")
                rel_type = rel.get("type", "")

                from_id = component_ids.get(from_name)
                to_id = component_ids.get(to_name)

                if from_id and to_id:
                    arrow, label = self._get_arrow_and_label(
                        rel_type, rel.get("description", "")
                    )
                    rel_str = (
                        f"    {from_id} {arrow}|{label}| {to_id}"
                        if label
                        else f"    {from_id} {arrow} {to_id}"
                    )

                    # Categorize
                    if "==>" in arrow:
                        data_rels.append(rel_str)
                    elif ".->" in arrow:
                        async_rels.append(rel_str)
                    else:
                        sync_rels.append(rel_str)

            # Add in logical order
            if data_rels:
                lines.append("    %% Data Flow")
                lines.extend(data_rels)
                lines.append("")

            if sync_rels:
                lines.append("    %% Synchronous Calls")
                lines.extend(sync_rels)
                lines.append("")

            if async_rels:
                lines.append("    %% Asynchronous / Dependencies")
                lines.extend(async_rels)
                lines.append("")

        # Add styling
        lines.append("    %% Styling")
        lines.extend(self._get_styles(components, component_ids))

        return "\n".join(lines)

    def _create_node(
        self, comp_id: str, component: dict
    ) -> str:
        """Create a node definition with the appropriate shape.

        CRITICAL: Uses Mermaid Markdown Strings with ACTUAL newlines (not \\n)
        """
        name = component["name"]
        comp_type = component.get("type", "Service")

        # Build label based on detail level using ACTUAL newlines
        detail_str = self.detail_level.value
        if detail_str == "minimal":
            # Name only
            label = f'"`{name}`"'
        elif detail_str in ["detailed", "comprehensive"]:
            # Name + type + metadata
            tech = component.get("tech_stack", [])
            tech_str = ", ".join(tech[:2]) if tech else ""
            responsibilities = component.get("responsibilities", [])
            resp_str = responsibilities[0][:40] if responsibilities else ""

            # Use actual newlines (not \\n)
            parts = [f"**{name}**", f"*[{comp_type}]*"]
            if tech_str:
                parts.append(f"_{tech_str}_")
            if resp_str:
                parts.append(resp_str)

            # Join with actual newline character
            label = f'''"`{chr(10).join(parts)}`"'''
        else:
            # Standard: name + type with ACTUAL newline
            label = f'''"`{name}
[{comp_type}]`"'''

        # Choose shape based on component type
        comp_type_lower = comp_type.lower()

        if comp_type_lower in ["database", "db", "datastore", "cache", "queue"]:
            # Cylinder shape for databases and data stores
            return f"{comp_id}[({label})]"
        elif comp_type_lower in ["external", "api", "third-party"]:
            # Rounded rectangle for external services
            return f"{comp_id}({label})"
        elif comp_type_lower in ["agent", "worker", "processor"]:
            # Hexagon for agents/workers
            return f"{comp_id}{{{{{label}}}}}"
        elif comp_type_lower in ["frontend", "ui", "cli", "web"]:
            # Stadium (rounded) for user-facing
            return f"{comp_id}([{label}])"
        elif comp_type_lower in ["apiclient", "connector", "adapter"]:
            # Trapezoid for clients/connectors
            return f"{comp_id}[/{label}/]"
        elif comp_type_lower in ["gateway", "proxy", "load-balancer"]:
            # Double circle for gateways
            return f"{comp_id}(({label}))"
        else:
            # Default rectangle for services
            return f"{comp_id}[{label}]"

    def _get_arrow_and_label(
        self, rel_type: str, description: str
    ) -> tuple[str, str]:
        """Get arrow style and label based on relationship type.

        Arrow types:
            -->  : Solid (synchronous calls)
            -.-> : Dashed (async/dependencies)
            ==>  : Thick (data flow/integration)
        """
        rel_lower = rel_type.lower()

        # Choose label - shorter for cleaner diagrams
        label = (
            description[:20]
            if description and description != rel_type
            else rel_type[:20]
        )

        # Enhanced arrow mapping for microservices and agents
        arrow_mapping = {
            # Data operations
            "stores_in": ("==>", "stores"),
            "persists_to": ("==>", "persists"),
            "writes_to": ("==>", "writes"),
            "reads_from": ("-->", "reads"),
            "fetches_from": ("-->", "fetches"),
            "loads_from": ("-->", "loads"),
            "queries": ("-->", "queries"),
            # Synchronous communication
            "calls": ("-->", "calls"),
            "requests": ("-->", "requests"),
            "uses": ("-->", "uses"),
            "invokes": ("-->", "invokes"),
            # Asynchronous communication
            "publishes_to": ("-.->", "publishes"),
            "subscribes_to": ("-.->", "subscribes"),
            "sends_event": ("-.->", "event"),
            "notifies": ("-.->", "notifies"),
            "streams_to": ("-.->", "streams"),
            # Dependencies
            "depends_on": ("-.->", "depends"),
            "requires": ("-.->", "requires"),
            # Integrations
            "integrates_with": ("==>", "integrates"),
            "authenticates_with": ("==>", "auth"),
            "provides": ("-->", "provides"),
            "serves": ("-->", "serves"),
            # Agent-specific
            "orchestrates": ("==>", "orchestrates"),
            "coordinates": ("==>", "coordinates"),
            "delegates_to": ("-->", "delegates"),
            "hands_off": ("-->", "hands off"),
            "reports_to": ("-.->", "reports"),
            "escalates_to": ("-.->", "escalates"),
            # Service mesh
            "routes_to": ("-->", "routes"),
            "load_balances": ("-->", "balances"),
        }

        return arrow_mapping.get(rel_lower, ("-->", label if label else ""))

    def _get_styles(self, components: list, component_ids: dict) -> list[str]:
        """Generate style definitions using selected theme."""
        lines = []

        # Define style classes using theme colors
        theme_styles = self.THEMES[self.theme]
        for layer, style in theme_styles.items():
            lines.append(f"    classDef {layer} {style}")

        lines.append("")

        # Apply styles to components
        for component in components:
            comp_name = component["name"]
            comp_id = component_ids.get(comp_name)
            if not comp_id:
                continue

            comp_type = component.get("type", "").lower()
            layer = component.get("layer", "application")

            # Special styling for databases and data stores
            if comp_type in ["database", "db", "datastore", "cache", "queue"]:
                lines.append(f"    class {comp_id} database")
            else:
                # Apply layer-based styling
                lines.append(f"    class {comp_id} {layer}")

        return lines

    def _group_by_layer(self, components: list) -> dict:
        """Group components by their layer."""
        layers = {}
        for component in components:
            layer = component.get("layer", "application")
            if layer not in layers:
                layers[layer] = []
            layers[layer].append(component)
        return layers

    def _add_metadata(self, analysis: dict) -> list[str]:
        """Add professional metadata to diagram."""
        lines = []

        # Title
        title = analysis.get("title", "System Architecture Diagram")
        lines.append(f"    %% {title}")

        # Summary (wrap long lines)
        summary = analysis.get("architecture_summary", "")
        if summary:
            # Wrap at 80 characters
            words = summary.split()
            current_line = "    %% "
            for word in words:
                if len(current_line) + len(word) + 1 > 80:
                    lines.append(current_line)
                    current_line = "    %% " + word
                else:
                    current_line += (" " if current_line != "    %% " else "") + word
            if current_line != "    %% ":
                lines.append(current_line)

        # Generated timestamp
        lines.append(
            f"    %% Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )

        # Architecture style
        arch_style = analysis.get("architecture_style", "")
        if arch_style:
            lines.append(f"    %% Architecture Style: {arch_style}")

        lines.append("")
        return lines

    def _add_legend(self) -> list[str]:
        """Add legend/key to explain diagram elements."""
        lines = [
            "    %% LEGEND",
            "    %% Shapes:",
            "    %%   [Rectangle]: Service/Component",
            "    %%   ([Rounded]): Frontend/UI",
            "    %%   [(Cylinder)]: Database/Store",
            "    %%   {{Hexagon}}: Agent/Worker",
            "    %%   [/Trapezoid/]: Client/Connector",
            "    %%   ((Double Circle)): Gateway/Proxy",
            "    %% Arrows:",
            "    %%   Solid (-->): Synchronous call",
            "    %%   Dashed (-.->): Asynchronous/Dependency",
            "    %%   Thick (==>): Data flow/Integration",
            "",
        ]
        return lines

