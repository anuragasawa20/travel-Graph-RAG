#!/usr/bin/env python3
"""
Launcher script for Vietnam Travel Assistant
Provides easy access to different CLI modes
"""

import sys
import argparse
from pathlib import Path


def print_banner():
    """Print application banner"""
    print("\n" + "=" * 80)
    print("🌏 " * 20)
    print("\n          VIETNAM TRAVEL ASSISTANT - LAUNCHER")
    print("          Hybrid RAG System: Pinecone + Neo4j + OpenAI")
    print("\n" + "🌏 " * 20)
    print("=" * 80 + "\n")


def run_interactive_cli():
    """Run the interactive CLI"""
    from interactive_cli import main

    main()


def run_simple_chat():
    """Run the simple chat interface"""
    from hybrid_chat import interactive_chat

    interactive_chat()


def run_quick_test():
    """Run quick test"""
    from quick_test import run_test, TEST_QUERIES

    print("\n🧪 Running Quick Test...\n")
    print("Available test queries:")
    for i, query in enumerate(TEST_QUERIES):
        print(f"  [{i}] {query}")

    try:
        idx = int(input("\nSelect query index (0-{}): ".format(len(TEST_QUERIES) - 1)))
        if 0 <= idx < len(TEST_QUERIES):
            run_test(TEST_QUERIES[idx])
        else:
            print(f"❌ Invalid index. Please choose 0-{len(TEST_QUERIES)-1}")
    except ValueError:
        print("❌ Invalid input. Using first query...")
        run_test(TEST_QUERIES[0])


def run_data_setup():
    """Run data setup and upload"""
    print("\n📤 Data Setup and Upload\n")
    print("This will:")
    print("  1. Upload data to Pinecone vector database")
    print("  2. Load data into Neo4j graph database")
    print()

    confirm = input("Continue? (y/n): ").strip().lower()
    if confirm not in ["y", "yes"]:
        print("❌ Cancelled")
        return

    print("\nStep 1: Uploading to Pinecone...")
    try:
        import pinecone_upload

        print("✅ Pinecone upload complete")
    except Exception as e:
        print(f"❌ Pinecone upload failed: {e}")
        return

    print("\nStep 2: Loading to Neo4j...")
    try:
        import load_to_neo4j

        print("✅ Neo4j load complete")
    except Exception as e:
        print(f"❌ Neo4j load failed: {e}")
        return

    print("\n✅ Data setup complete!")


def run_visualize():
    """Run graph visualization"""
    print("\n📊 Graph Visualization\n")
    try:
        import visualize_graph

        print("✅ Visualization complete")
    except Exception as e:
        print(f"❌ Visualization failed: {e}")


def check_setup():
    """Check if environment is properly set up"""
    print("\n🔍 Checking Setup...\n")

    issues = []

    # Check config
    try:
        import config

        print("✅ Config file loaded")

        # Check API keys
        if not config.OPENAI_API_KEY or config.OPENAI_API_KEY == "your-openai-api-key":
            issues.append("⚠️  OpenAI API key not configured")
        else:
            print("✅ OpenAI API key configured")

        if (
            not config.PINECONE_API_KEY
            or config.PINECONE_API_KEY == "your-pinecone-api-key"
        ):
            issues.append("⚠️  Pinecone API key not configured")
        else:
            print("✅ Pinecone API key configured")

        if not config.NEO4J_URI or config.NEO4J_URI == "bolt://localhost:7687":
            print("⚠️  Using default Neo4j URI (bolt://localhost:7687)")
        else:
            print("✅ Neo4j URI configured")

    except ImportError:
        issues.append("❌ Config file not found")

    # Check dependencies
    required_packages = [
        "openai",
        "pinecone",
        "neo4j",
    ]

    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} installed")
        except ImportError:
            issues.append(f"❌ {package} not installed")

    # Check data file
    data_file = Path("vietnam_travel_dataset.json")
    if data_file.exists():
        print(f"✅ Dataset found ({data_file})")
    else:
        issues.append(f"❌ Dataset not found ({data_file})")

    # Summary
    print("\n" + "-" * 80)
    if issues:
        print("\n⚠️  Issues found:")
        for issue in issues:
            print(f"  {issue}")
        print("\nPlease fix these issues before running the application.")
        print("See INSTALL_INSTRUCTIONS.md for setup help.\n")
        return False
    else:
        print("\n✅ All checks passed! System is ready to use.\n")
        return True


def show_menu():
    """Show interactive menu"""
    print_banner()

    print("📋 Select Mode:\n")
    print("  1. 🚀 Interactive CLI (Enhanced interface with history, save, stats)")
    print("  2. 💬 Simple Chat (Basic chat interface)")
    print("  3. 🧪 Quick Test (Run predefined test queries)")
    print("  4. 📤 Data Setup (Upload to Pinecone + Neo4j)")
    print("  5. 📊 Visualize Graph (Generate graph visualization)")
    print("  6. 🔍 Check Setup (Verify environment configuration)")
    print("  7. ❌ Exit")
    print()


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Vietnam Travel Assistant - Launcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                    # Interactive menu
  python run.py --cli             # Run interactive CLI
  python run.py --chat            # Run simple chat
  python run.py --test            # Run quick test
  python run.py --setup           # Run data setup
  python run.py --visualize       # Visualize graph
  python run.py --check           # Check setup
        """,
    )

    parser.add_argument("--cli", action="store_true", help="Run interactive CLI")
    parser.add_argument("--chat", action="store_true", help="Run simple chat")
    parser.add_argument("--test", action="store_true", help="Run quick test")
    parser.add_argument("--setup", action="store_true", help="Run data setup")
    parser.add_argument("--visualize", action="store_true", help="Visualize graph")
    parser.add_argument("--check", action="store_true", help="Check setup")

    args = parser.parse_args()

    # Direct mode flags
    if args.cli:
        run_interactive_cli()
        return
    elif args.chat:
        run_simple_chat()
        return
    elif args.test:
        run_quick_test()
        return
    elif args.setup:
        run_data_setup()
        return
    elif args.visualize:
        run_visualize()
        return
    elif args.check:
        check_setup()
        return

    # Interactive menu
    while True:
        show_menu()

        try:
            choice = input("Enter choice (1-7): ").strip()

            if choice == "1":
                run_interactive_cli()
                break
            elif choice == "2":
                run_simple_chat()
                break
            elif choice == "3":
                run_quick_test()
                break
            elif choice == "4":
                run_data_setup()
                break
            elif choice == "5":
                run_visualize()
                break
            elif choice == "6":
                check_setup()
                input("\nPress Enter to continue...")
            elif choice == "7":
                print("\n👋 Goodbye!\n")
                break
            else:
                print("\n❌ Invalid choice. Please select 1-7.\n")
                input("Press Enter to continue...")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
            import traceback

            traceback.print_exc()
            input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
