"""Test archmap on Polymarket agents repository."""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.insert(0, 'backend')

from app.scanners.repo_scanner import RepositoryScanner
from app.analyzers.llm_analyzer import LLMAnalyzer
from app.formatters.mermaid_formatter import MermaidFormatter


async def test_polymarket():
    """Analyze the Polymarket agents repository."""
    print("🔍 Analyzing Polymarket agents repository...")
    print()

    scanner = RepositoryScanner()
    analyzer = LLMAnalyzer()
    formatter = MermaidFormatter()

    repo_url = "https://github.com/polymarket/agents"

    try:
        # Step 1: Clone repository
        print("📥 Cloning repository...")
        repo_path = await scanner.clone_repository(repo_url)
        print(f"   Cloned to: {repo_path}")
        print()

        # Step 2: Scan structure
        print("📁 Scanning repository structure...")
        repo_structure = await scanner.scan_structure(repo_path)
        print(f"   Found {len(repo_structure['files'])} files")
        print(f"   Total size: {repo_structure['total_size'] / 1024 / 1024:.2f} MB")
        print(f"   Languages: {dict(list(repo_structure['languages'].items())[:10])}")
        print()

        # Step 3: Read key files
        print("📄 Reading key files...")
        key_files = await scanner.read_key_files(repo_path)
        print(f"   Read {len(key_files)} key files: {list(key_files.keys())}")
        print()

        # Step 4: Get code samples
        print("💻 Extracting code samples...")
        code_samples = await scanner.get_code_samples(repo_path, max_files=20)
        print(f"   Analyzed {len(code_samples)} code files")
        print()

        # Step 5: Analyze with LLM
        print("🤖 Analyzing architecture with LLM...")
        analysis = await analyzer.analyze_architecture(
            repo_structure,
            key_files,
            code_samples
        )
        print("   ✓ Analysis complete")
        print()

        print("=" * 70)
        print("ARCHITECTURE SUMMARY")
        print("=" * 70)
        print(analysis.get("architecture_summary", "N/A"))
        print()

        print(f"Components: {len(analysis.get('components', []))}")
        for comp in analysis.get("components", []):
            print(f"  - {comp['name']} ({comp['type']}): {comp.get('description', '')[:60]}...")
        print()

        print(f"Relationships: {len(analysis.get('relationships', []))}")
        for rel in analysis.get("relationships", []):
            print(f"  - {rel['from']} → {rel['to']} ({rel['type']})")
        print()

        if "key_patterns" in analysis:
            print(f"Key Patterns: {', '.join(analysis['key_patterns'])}")
            print()

        if "deployment_model" in analysis:
            print(f"Deployment Model: {analysis['deployment_model']}")
            print()

        # Step 6: Generate Mermaid diagram
        print("🎨 Generating Mermaid diagram...")
        diagram = formatter.format(analysis)
        print()

        print("=" * 70)
        print("MERMAID DIAGRAM")
        print("=" * 70)
        print(diagram)
        print()

        # Save to file
        output_file = Path("polymarket_architecture.mmd")
        output_file.write_text(diagram)
        print(f"✓ Saved diagram to: {output_file}")

        # Cleanup
        scanner.cleanup(repo_path)

        return diagram, analysis

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        try:
            scanner.cleanup(repo_path)
        except:
            pass
        raise


if __name__ == "__main__":
    try:
        diagram, analysis = asyncio.run(test_polymarket())
    except Exception as e:
        print(f"❌ Failed: {e}")
        sys.exit(1)
