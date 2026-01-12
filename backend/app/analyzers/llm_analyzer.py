"""LLM-based code analyzer using OpenAI or OpenRouter."""

from openai import OpenAI
from app.core.config import settings
import json


class LLMAnalyzer:
    """Analyzes code structure using OpenAI or OpenRouter."""

    def __init__(self):
        if settings.llm_provider == "openrouter":
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=settings.openrouter_api_key,
            )
        else:  # openai
            self.client = OpenAI(
                api_key=settings.openai_api_key,
            )

    async def analyze_architecture(
        self,
        repo_structure: dict,
        key_files: dict[str, str],
        code_samples: dict[str, str],
        enriched_context: dict = None,
    ) -> dict:
        """Analyze repository architecture using LLM.

        Args:
            repo_structure: Repository structure from scanner
            key_files: Important configuration files
            code_samples: Sample code files
            enriched_context: Optional enriched context from other analyzers

        Returns:
            Dictionary containing architecture analysis
        """
        # Build the prompt with enriched context
        prompt = self._build_analysis_prompt(
            repo_structure, key_files, code_samples, enriched_context
        )

        # Call LLM (OpenAI or OpenRouter)
        response = self.client.chat.completions.create(
            model=settings.default_model,
            max_tokens=settings.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        # Parse the response
        analysis_text = response.choices[0].message.content

        # Try to extract JSON from response
        try:
            # Look for JSON block in response
            if "```json" in analysis_text:
                json_start = analysis_text.find("```json") + 7
                json_end = analysis_text.find("```", json_start)
                json_str = analysis_text[json_start:json_end].strip()
                analysis = json.loads(json_str)
            else:
                # Try to parse entire response as JSON
                analysis = json.loads(analysis_text)
        except:
            # Fallback: structure the text response
            analysis = {
                "architecture_summary": analysis_text,
                "components": [],
                "relationships": [],
            }

        return analysis

    def _build_analysis_prompt(
        self,
        repo_structure: dict,
        key_files: dict[str, str],
        code_samples: dict[str, str],
        enriched_context: dict = None,
    ) -> str:
        """Build the LLM prompt for architecture analysis.

        Args:
            repo_structure: Repository structure
            key_files: Important files
            code_samples: Code samples
            enriched_context: Enriched context from static analyzers

        Returns:
            Formatted prompt string
        """
        # Get language statistics
        languages = repo_structure.get("languages", {})
        top_languages = sorted(
            languages.items(), key=lambda x: x[1], reverse=True
        )[:5]

        # Analyze directory structure for modules
        directories = repo_structure.get('directories', [])
        main_dirs = [d for d in directories if d.count('/') <= 2 and not d.startswith('.')]

        # Determine scale
        file_count = len(repo_structure.get('files', []))
        is_large = file_count > 500

        prompt = f"""Analyze this codebase and provide a DETAILED, ENTERPRISE-GRADE architecture analysis.

## Repository Overview

**Total Files:** {file_count}
**Total Directories:** {len(directories)}
**Primary Languages:** {', '.join([f"{lang} ({count} files)" for lang, count in top_languages])}
**Scale:** {"Large enterprise codebase" if is_large else "Standard codebase"}

## Directory Structure (Main Modules)

{chr(10).join([f"- {d}" for d in main_dirs[:20]])}

## Key Configuration Files

"""

        # Add key files
        for file_name, content in key_files.items():
            prompt += f"\n### {file_name}\n```\n{content[:800]}...\n```\n"

        prompt += "\n## Sample Code Files\n"

        # Add more code samples for large repos
        sample_count = 15 if is_large else 8
        for file_path, content in list(code_samples.items())[:sample_count]:
            prompt += f"\n### {file_path}\n```\n{content[:400]}...\n```\n"

        # Add enriched context from static analyzers
        if enriched_context:
            prompt += "\n## Static Analysis Insights\n\n"

            if "code_structure" in enriched_context:
                cs = enriched_context["code_structure"]
                prompt += f"""### Code Structure
- **Classes:** {cs.get('total_classes', 0)}
- **Functions:** {cs.get('total_functions', 0)}
- **Inheritance relationships:** {cs.get('inheritance_relationships', 0)}
- **Method calls:** {cs.get('method_call_count', 0)}

"""

            if "dependencies" in enriched_context:
                deps = enriched_context["dependencies"]
                prompt += f"""### Dependencies
- **Modules:** {deps.get('module_count', 0)}
- **Dependencies:** {deps.get('dependency_count', 0)}
- **Has circular dependencies:** {deps.get('has_cycles', False)}
- **Layers detected:** {deps.get('layers_detected', 0)}
- **Central modules:** {', '.join(deps.get('central_modules', [])[:3])}

"""

            if "call_patterns" in enriched_context:
                cp = enriched_context["call_patterns"]
                prompt += f"""### Call Patterns
- **Entry points:** {cp.get('entry_points', 0)}
- **Longest call chain:** {cp.get('longest_chain_length', 0)} functions
- **Hot spots identified:** {len(cp.get('hotspots', []))}

"""

            if "quality_metrics" in enriched_context:
                qm = enriched_context["quality_metrics"]
                prompt += f"""### Quality Metrics
- **Files analyzed:** {qm.get('files_analyzed', 0)}
- **Average maintainability:** {qm.get('average_maintainability', 0):.1f}
- **High complexity files:** {qm.get('high_complexity_files', 0)}

"""

            if "module_organization" in enriched_context:
                mo = enriched_context["module_organization"]
                prompt += f"""### Module Organization
- **Packages:** {mo.get('total_packages', 0)}
- **Features identified:** {mo.get('features_identified', 0)}

"""

        prompt += f"""

## Task

Provide a COMPREHENSIVE, DETAILED architecture analysis. This should be an enterprise-grade understanding of the system.

{"**IMPORTANT**: This is a LARGE codebase. You MUST identify the internal subsystems and modules, not just high-level components. Look at the directory structure to understand module organization." if is_large else ""}

### Focus Areas

1. **Internal Architecture** - Identify major internal subsystems/modules (not just "the app")
   - For large systems: reconciler, scheduler, renderer, core modules, etc.
   - For frameworks: identify the core engine components
   - For apps: identify feature modules, domain services, etc.

2. **Component Interactions** - How do internal components work together?
   - Data flow between subsystems
   - Control flow and orchestration
   - Shared state or communication patterns

3. **Module Hierarchy** - What are the main packages/modules?
   - Core vs supporting modules
   - Internal APIs and boundaries
   - Plugin or extension systems

4. **Technology Stack** - What technologies power each component?

5. **External Integrations** - What external services/APIs are used?

### Expected Detail Level

- **Small codebases** (< 100 files): 5-10 components
- **Medium codebases** (100-500 files): 10-20 components
- **Large codebases** (500+ files): 15-30+ components

**You MUST identify internal subsystems, not just say "React Application" or "Backend Service".**
**Dig into the actual architecture: schedulers, reconcilers, routers, state managers, etc.**

```json
{{
  "architecture_summary": "3-4 sentences describing the overall architecture, internal subsystems, and design approach",
  "architecture_style": "monolith|microservices|event-driven|agent-based|layered|plugin-based|etc",
  "components": [
    {{
      "name": "ComponentName",
      "type": "Core|Module|Service|Engine|Scheduler|Router|Manager|Renderer|API|Database|Frontend|CLI|Worker|External",
      "layer": "presentation|application|domain|infrastructure|external",
      "description": "What this component does, its responsibilities, and why it exists",
      "tech_stack": ["technology1", "technology2"],
      "responsibilities": ["specific responsibility 1", "specific responsibility 2"]
    }}
  ],
  "relationships": [
    {{
      "from": "ComponentName",
      "to": "AnotherComponent",
      "type": "calls|orchestrates|depends_on|stores_in|reads_from|publishes_to|subscribes_to|delegates_to",
      "description": "Specific interaction description"
    }}
  ],
  "key_patterns": ["Architectural patterns like Observer, MVC, Plugin, Event-driven, etc."],
  "entry_points": ["Main entry points like index.js, main() functions, API routes"],
  "external_services": ["External APIs and services"]
}}
```

**Critical Instructions:**

1. **Identify Internal Architecture**: Don't just say "Frontend" - identify the actual modules like "Reconciler", "Scheduler", "Router", "State Manager", etc.

2. **Be Specific**: Use actual module/directory names from the codebase where possible

3. **Show Interactions**: Relationships should show how subsystems actually work together

4. **Match Scale**: Large codebases need 20-30+ components to properly represent the architecture

5. **External Services**: Include as separate External components with layer="external"

6. **Exact Names**: Use EXACT component names in relationships (from/to must match component names)

Return ONLY the JSON, no additional text before or after.
"""

        return prompt
