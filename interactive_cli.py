#!/usr/bin/env python3
"""
Interactive CLI for Vietnam Travel Assistant
Enhanced command-line interface with real-time query handling
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

from hybrid_chat import (
    pinecone_query,
    fetch_graph_context,
    build_prompt,
    call_chat,
    TOP_K,
)
from colors import (
    Colors,
    Style,
    bold,
    colorize,
    separator,
    success,
    warning,
    error,
    info,
    highlight,
)


class TravelAssistantCLI:
    """Interactive CLI for Vietnam Travel Assistant"""

    def __init__(self):
        self.history: List[Dict] = []
        self.session_start = datetime.now()
        self.query_count = 0

    def display_banner(self):
        """Display welcome banner"""
        print("\n" + separator("=", 80, Colors.BRIGHT_CYAN))
        print(colorize("🌏 " * 20, Colors.BRIGHT_YELLOW))
        print(
            bold(
                colorize(
                    "\n          TRAVEL ASSISTANT - INTERACTIVE CLI",
                    Style.HEADER,
                )
            )
        )
        print(
            colorize(
                "          Hybrid RAG: Pinecone + Neo4j + OpenAI", Colors.BRIGHT_CYAN
            )
        )
        print("\n" + colorize("🌏 " * 20, Colors.BRIGHT_YELLOW))
        print(separator("=", 80, Colors.BRIGHT_CYAN))
        print(f"\n{bold(colorize('📋 Available Commands:', Colors.BRIGHT_MAGENTA))}")
        print(
            f"  • {colorize('Type your travel question', Colors.WHITE)} to get recommendations"
        )
        print(f"  • {colorize('help', Colors.BRIGHT_YELLOW)} - Show available commands")
        print(f"  • {colorize('history', Colors.BRIGHT_YELLOW)} - View query history")
        print(f"  • {colorize('save', Colors.BRIGHT_YELLOW)} - Save session to file")
        print(f"  • {colorize('clear', Colors.BRIGHT_YELLOW)} - Clear screen")
        print(
            f"  • {colorize('stats', Colors.BRIGHT_YELLOW)} - Show session statistics"
        )
        print(
            f"  • {colorize('examples', Colors.BRIGHT_YELLOW)} - Show example queries"
        )
        print(
            f"  • {colorize('exit', Colors.BRIGHT_YELLOW)} or {colorize('quit', Colors.BRIGHT_YELLOW)} - End session"
        )
        print("\n" + colorize("-" * 80, Colors.BRIGHT_BLACK) + "\n")

    def display_help(self):
        """Display help information"""
        print("\n" + "=" * 80)
        print("📚 HELP - Available Commands")
        print("=" * 80)
        print(
            """
Commands:
  help              Show this help message
  history           Display all queries from this session
  save [filename]   Save conversation to JSON file (default: session_TIMESTAMP.json)
  clear             Clear the screen
  stats             Show session statistics
  examples          Show example travel queries
  exit, quit        Exit the application

Query Tips:
  • Be specific: "beach destinations in Central Vietnam"
  • Ask about activities: "what can I do in Hanoi?"
  • Regional queries: "best places in Northern Vietnam"
  • Multi-criteria: "culture and food experiences"
  • Itinerary help: "3-day trip to Hoi An"

The system will:
  1. Search vector database (Pinecone) for semantic matches
  2. Fetch relationships from graph database (Neo4j)
  3. Generate AI-powered recommendations with citations
        """
        )
        print("=" * 80 + "\n")

    def display_examples(self):
        """Display example queries"""
        print("\n" + "=" * 80)
        print("💡 EXAMPLE QUERIES")
        print("=" * 80)
        examples = [
            ("Beach & Nature", "What are the best beach destinations in Vietnam?"),
            ("Culture & History", "I want to explore Vietnamese culture and history"),
            ("Adventure", "Where can I go trekking and see mountains?"),
            ("Food", "What are the best places for Vietnamese street food?"),
            ("Regional", "What can I do in Northern Vietnam?"),
            ("Specific City", "Tell me about Hoi An and what I can do there"),
            ("Multi-day Trip", "Suggest a 5-day itinerary for Central Vietnam"),
            ("Activity-based", "I want to go on a cruise in Vietnam"),
            ("Seasonal", "Where should I visit in Vietnam during February?"),
        ]

        for category, query in examples:
            print(f"\n  [{category}]")
            print(f"  → {query}")

        print("\n" + "=" * 80 + "\n")

    def display_history(self):
        """Display query history"""
        if not self.history:
            print("\n📭 No queries in history yet.\n")
            return

        print("\n" + "=" * 80)
        print("📜 QUERY HISTORY")
        print("=" * 80)

        for i, item in enumerate(self.history, 1):
            print(f"\n[{i}] Query: {item['query']}")
            print(f"    Time: {item['timestamp']}")
            print(f"    Pinecone matches: {item['pinecone_count']}")
            print(f"    Neo4j facts: {item['neo4j_count']}")
            print(f"    Response preview: {item['response'][:100]}...")

        print("\n" + "=" * 80 + "\n")

    def display_stats(self):
        """Display session statistics"""
        session_duration = datetime.now() - self.session_start
        minutes = int(session_duration.total_seconds() / 60)
        seconds = int(session_duration.total_seconds() % 60)

        print("\n" + "=" * 80)
        print("📊 SESSION STATISTICS")
        print("=" * 80)
        print(
            f"\n  Session started: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}"
        )
        print(f"  Duration: {minutes}m {seconds}s")
        print(f"  Total queries: {self.query_count}")

        if self.history:
            total_pinecone = sum(h["pinecone_count"] for h in self.history)
            total_neo4j = sum(h["neo4j_count"] for h in self.history)
            avg_pinecone = total_pinecone / len(self.history)
            avg_neo4j = total_neo4j / len(self.history)

            print(f"\n  Average Pinecone matches per query: {avg_pinecone:.1f}")
            print(f"  Average Neo4j facts per query: {avg_neo4j:.1f}")
            print(f"  Total data retrieved:")
            print(f"    • Pinecone matches: {total_pinecone}")
            print(f"    • Neo4j facts: {total_neo4j}")

        print("\n" + "=" * 80 + "\n")

    def save_session(self, filename: Optional[str] = None):
        """Save session to JSON file"""
        if not self.history:
            print("\n⚠️  No queries to save.\n")
            return

        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"session_{timestamp}.json"

        # Ensure .json extension
        if not filename.endswith(".json"):
            filename += ".json"

        session_data = {
            "session_start": self.session_start.isoformat(),
            "session_end": datetime.now().isoformat(),
            "total_queries": self.query_count,
            "queries": self.history,
        }

        filepath = Path(filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Session saved to: {filepath.absolute()}\n")

    def clear_screen(self):
        """Clear the terminal screen"""
        import os

        os.system("cls" if os.name == "nt" else "clear")
        self.display_banner()

    def process_query(self, query: str):
        """Process a travel query and display results"""
        self.query_count += 1

        print("\n" + colorize("🔍 " * 40, Colors.BRIGHT_YELLOW))
        print(
            bold(
                colorize(f"Processing Query #{self.query_count}: {query}", Style.HEADER)
            )
        )
        print(colorize("🔍 " * 40, Colors.BRIGHT_YELLOW) + "\n")

        try:
            # Step 1: Pinecone vector search
            print(info("⏳ Step 1/4: Searching vector database (Pinecone)..."))
            matches = pinecone_query(query, top_k=TOP_K)
            match_ids = [m["id"] for m in matches]

            # Step 2: Neo4j graph retrieval
            print(info("⏳ Step 2/4: Fetching graph relationships (Neo4j)..."))
            graph_facts = fetch_graph_context(match_ids)

            # Step 3: Build prompt
            print(info("⏳ Step 3/4: Building AI prompt..."))
            prompt = build_prompt(query, matches, graph_facts)

            # Step 4: Get AI answer
            print(info("⏳ Step 4/4: Generating AI response (OpenAI)...\n"))
            print(separator("=", 80, Colors.BRIGHT_CYAN))
            print(bold(colorize("🤖 AI ASSISTANT RESPONSE", Style.AI)))
            print(separator("=", 80, Colors.BRIGHT_CYAN))
            answer = call_chat(prompt)
            print(f"\n{colorize(answer, Colors.WHITE)}\n")
            print(separator("=", 80, Colors.BRIGHT_CYAN) + "\n")

            # Save to history
            self.history.append(
                {
                    "query": query,
                    "timestamp": datetime.now().isoformat(),
                    "pinecone_count": len(matches),
                    "neo4j_count": len(graph_facts),
                    "response": answer,
                    "pinecone_matches": [
                        {
                            "id": m["id"],
                            "score": m.get("score"),
                            "name": m.get("metadata", {}).get("name"),
                        }
                        for m in matches
                    ],
                }
            )

            # Show quick stats
            stats_msg = f"📈 Retrieved: {colorize(str(len(matches)), Style.SCORE)} vector matches, {colorize(str(len(graph_facts)), Style.SCORE)} graph facts"
            print(f"\n{colorize(stats_msg, Colors.BRIGHT_GREEN)}\n")

        except Exception as e:
            print(f"\n{error(f'❌ Error processing query: {str(e)}')}\n")
            import traceback

            traceback.print_exc()

    def handle_command(self, user_input: str) -> bool:
        """Handle special commands. Returns True if should continue, False if should exit"""
        command = user_input.lower().strip()

        # Exit commands
        if command in ["exit", "quit", "q"]:
            return False

        # Help command
        elif command == "help":
            self.display_help()

        # Examples command
        elif command == "examples":
            self.display_examples()

        # History command
        elif command == "history":
            self.display_history()

        # Stats command
        elif command == "stats":
            self.display_stats()

        # Clear command
        elif command == "clear":
            self.clear_screen()

        # Save command
        elif command.startswith("save"):
            parts = command.split(maxsplit=1)
            filename = parts[1] if len(parts) > 1 else None
            self.save_session(filename)

        # Regular query
        else:
            self.process_query(user_input)

        return True

    def run(self):
        """Main CLI loop"""
        self.display_banner()

        try:
            while True:
                try:
                    # Get user input
                    prompt_text = f"{colorize('💬 Your question', Colors.BRIGHT_CYAN)} (or {colorize('help', Colors.BRIGHT_YELLOW)}): "
                    user_input = input(prompt_text).strip()

                    # Skip empty input
                    if not user_input:
                        continue

                    # Handle command or query
                    should_continue = self.handle_command(user_input)

                    if not should_continue:
                        break

                except KeyboardInterrupt:
                    print(
                        "\n\n⚠️  Interrupted. Type 'exit' to quit or continue querying.\n"
                    )
                    continue

        except Exception as e:
            print(f"\n❌ Fatal error: {str(e)}\n")
            import traceback

            traceback.print_exc()

        finally:
            # Exit message
            print("\n" + "=" * 80)
            print("👋 Thank you for using Vietnam Travel Assistant!")

            if self.query_count > 0:
                print(f"\n📊 Session Summary:")
                print(f"   • Total queries: {self.query_count}")
                print(f"   • Duration: {datetime.now() - self.session_start}")

                # Ask to save
                if self.history:
                    save_prompt = (
                        input("\n💾 Save this session? (y/n): ").strip().lower()
                    )
                    if save_prompt in ["y", "yes"]:
                        self.save_session()

            print("\n🌏 Safe travels! 🌏\n")
            print("=" * 80 + "\n")


def main():
    """Entry point for the CLI"""
    cli = TravelAssistantCLI()
    cli.run()


if __name__ == "__main__":
    main()
