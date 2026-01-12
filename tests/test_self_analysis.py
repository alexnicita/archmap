"""Test archmap by analyzing its own repository."""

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
from pathlib import Path


async def test_self_analysis():
    """Analyze the archmap repository itself."""
    print("🔍 Analyzing archmap repository...")
    print()

    scanner = RepositoryScanner()
    analyzer = LLMAnalyzer()
    formatter = MermaidFormatter()

    # Use the current directory
    repo_path = Path("/Users/utils/ax/incubations/archmap")

    # Step 1: Scan structure
    print("📁 Scanning repository structure...")
    repo_structure = await scanner.scan_structure(repo_path)
    print(f"   Found {len(repo_structure['files'])} files")
    print(f"   Languages: {dict(list(repo_structure['languages'].items())[:5])}")
    print()

    # Step 2: Read key files
    print("📄 Reading key files...")
    key_files = await scanner.read_key_files(repo_path / "backend")
    print(f"   Read {len(key_files)} key files")
    print()

    # Step 3: Get code samples
    print("💻 Extracting code samples...")
    code_samples = await scanner.get_code_samples(repo_path / "backend", max_files=5)
    print(f"   Analyzed {len(code_samples)} code files")
    print()

    # Step 4: Analyze with LLM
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
        print(f"  - {comp['name']} ({comp['type']})")
    print()

    print(f"Relationships: {len(analysis.get('relationships', []))}")
    for rel in analysis.get("relationships", []):
        print(f"  - {rel['from']} → {rel['to']} ({rel['type']})")
    print()

    # Step 5: Generate Mermaid diagram
    print("🎨 Generating Mermaid diagram...")
    diagram = formatter.format(analysis)
    print()

    print("=" * 70)
    print("MERMAID DIAGRAM")
    print("=" * 70)
    print(diagram)
    print()

    # Save to file
    output_file = repo_path / "architecture.mmd"
    output_file.write_text(diagram)
    print(f"✓ Saved diagram to: {output_file}")

    return diagram


if __name__ == "__main__":
    try:
        diagram = asyncio.run(test_self_analysis())
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
