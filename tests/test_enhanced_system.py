"""Test the enhanced analysis system with orchestrator and multiple analyzers."""

import requests
import json
import sys
import os

def test_polymarket_analysis():
    """Test analyzing polymarket agents with enhanced system."""

    print("🔬 Testing Enhanced Analysis System")
    print("=" * 60)
    print("\n📊 Test 1: Polymarket Agents Analysis")
    print("-" * 60)

    # Analyze polymarket agents
    response = requests.post(
        "http://localhost:8000/analyze",
        json={
            "repo_url": "https://github.com/Polymarket/agents",
            "output_format": "mermaid",
        },
        timeout=300,
    )

    if response.status_code == 200:
        result = response.json()

        print(f"✅ Analysis successful!")
        print(f"\n📈 Statistics:")
        print(f"  - Total files: {result['repository']['total_files']}")
        print(f"  - Analyzed files: {result['repository']['analyzed_files']}")
        print(f"  - Components found: {len(result['analysis']['components'])}")
        print(f"  - Relationships found: {len(result['analysis']['relationships'])}")

        # Check if static analysis data is present
        print(f"\n🔍 Static Analysis Check:")
        print(f"  - Message length: {len(result.get('message', ''))}")

        # Save diagram
        with open("tests/examples/polymarket_agents.mmd", "w") as f:
            f.write(result["diagram"]["content"])

        print(f"\n💾 Diagram saved to: tests/examples/polymarket_agents.mmd")

        # Generate render URL
        diagram_encoded = requests.utils.quote(result["diagram"]["content"])
        render_url = f"https://mermaid.ink/img/{diagram_encoded}"
        print(f"\n🖼️  View diagram: {render_url}")

        return True
    else:
        print(f"❌ Analysis failed: {response.status_code}")
        print(f"Error: {response.text}")
        return False


def test_react_analysis():
    """Test analyzing React codebase - the big test."""

    print("\n📊 Test 2: React Codebase Analysis (Large Scale)")
    print("-" * 60)

    response = requests.post(
        "http://localhost:8000/analyze",
        json={
            "repo_url": "https://github.com/facebook/react",
            "output_format": "mermaid",
        },
        timeout=600,  # 10 minutes for large codebase
    )

    if response.status_code == 200:
        result = response.json()

        print(f"✅ Analysis successful!")
        print(f"\n📈 Statistics:")
        print(f"  - Total files: {result['repository']['total_files']}")
        print(f"  - Analyzed files: {result['repository']['analyzed_files']}")
        print(f"  - Components found: {len(result['analysis']['components'])}")
        print(f"  - Relationships found: {len(result['analysis']['relationships'])}")

        # Print component names to verify depth
        print(f"\n🏗️  Component Types Found:")
        component_types = {}
        for comp in result['analysis']['components']:
            comp_type = comp.get('type', 'Unknown')
            component_types[comp_type] = component_types.get(comp_type, 0) + 1

        for comp_type, count in sorted(component_types.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {comp_type}: {count}")

        # Save diagram
        with open("tests/examples/react.mmd", "w") as f:
            f.write(result["diagram"]["content"])

        print(f"\n💾 Diagram saved to: tests/examples/react.mmd")

        # Generate render URL
        diagram_encoded = requests.utils.quote(result["diagram"]["content"])
        render_url = f"https://mermaid.ink/img/{diagram_encoded}"
        print(f"\n🖼️  View diagram: {render_url}")

        return True
    else:
        print(f"❌ Analysis failed: {response.status_code}")
        print(f"Error: {response.text}")
        return False


if __name__ == "__main__":
    # Create examples directory if it doesn't exist
    os.makedirs("tests/examples", exist_ok=True)

    success = True

    # Test 1: Polymarket analysis
    if not test_polymarket_analysis():
        success = False

    # Test 2: React analysis
    if not test_react_analysis():
        success = False

    print("\n" + "=" * 60)
    if success:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed")
        sys.exit(1)
