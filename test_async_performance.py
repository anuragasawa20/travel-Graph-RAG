"""
Performance comparison test for async vs sync implementations.
This script demonstrates the speed improvements from parallelization.
"""

import time
import asyncio
from typing import List

# Simulated functions to demonstrate the concept
# (without requiring actual API keys or database connections)


# ============================================================================
# SYNCHRONOUS (SEQUENTIAL) IMPLEMENTATION
# ============================================================================


def sync_fetch_node(node_id: str, delay: float = 0.08) -> dict:
    """Simulate fetching a single node from Neo4j (synchronous)."""
    print(f"  [Sync] Fetching node {node_id}...")
    time.sleep(delay)  # Simulate network delay
    return {
        "node_id": node_id,
        "data": f"Data for {node_id}",
        "connections": ["conn1", "conn2", "conn3"],
    }


def sync_fetch_all_nodes(node_ids: List[str]) -> List[dict]:
    """Fetch all nodes sequentially (old way)."""
    print("\n🔵 SEQUENTIAL (SYNC) APPROACH:")
    start = time.time()

    results = []
    for node_id in node_ids:
        result = sync_fetch_node(node_id)
        results.append(result)

    elapsed = time.time() - start
    print(f"  ✓ Completed in {elapsed:.3f} seconds")
    return results


# ============================================================================
# ASYNCHRONOUS (PARALLEL) IMPLEMENTATION
# ============================================================================


async def async_fetch_node(node_id: str, delay: float = 0.08) -> dict:
    """Simulate fetching a single node from Neo4j (asynchronous)."""
    print(f"  [Async] Fetching node {node_id}...")
    await asyncio.sleep(delay)  # Simulate network delay (non-blocking)
    return {
        "node_id": node_id,
        "data": f"Data for {node_id}",
        "connections": ["conn1", "conn2", "conn3"],
    }


async def async_fetch_all_nodes(node_ids: List[str]) -> List[dict]:
    """Fetch all nodes in parallel using asyncio.gather (new way)."""
    print("\n🟢 PARALLEL (ASYNC) APPROACH:")
    start = time.time()

    # Create tasks for all nodes
    tasks = [async_fetch_node(node_id) for node_id in node_ids]

    # Execute all tasks concurrently
    results = await asyncio.gather(*tasks)

    elapsed = time.time() - start
    print(f"  ✓ Completed in {elapsed:.3f} seconds")
    return results


# ============================================================================
# MAIN TEST
# ============================================================================


async def run_comparison():
    """Run both approaches and compare performance."""

    print("=" * 70)
    print("  ASYNC PARALLELIZATION PERFORMANCE TEST")
    print("=" * 70)
    print("\nSimulating Neo4j graph queries with network latency (80ms per query)")

    # Simulate fetching 5 nodes (like in hybrid_chat.py)
    node_ids = [f"node_{i}" for i in range(1, 6)]
    print(f"\nNodes to fetch: {node_ids}")

    # ========================================================================
    # Test 1: Sequential (Old way)
    # ========================================================================
    sync_results = sync_fetch_all_nodes(node_ids)

    # ========================================================================
    # Test 2: Parallel (New way)
    # ========================================================================
    async_results = await async_fetch_all_nodes(node_ids)

    # ========================================================================
    # Comparison
    # ========================================================================
    print("\n" + "=" * 70)
    print("  RESULTS")
    print("=" * 70)

    # Calculate expected times
    num_nodes = len(node_ids)
    delay_per_node = 0.08  # 80ms

    expected_sync = num_nodes * delay_per_node
    expected_async = delay_per_node  # All run in parallel
    speedup = expected_sync / expected_async

    print(f"\n📊 With {num_nodes} nodes at {delay_per_node*1000}ms each:")
    print(
        f"  Sequential time:  ~{expected_sync:.3f} seconds ({num_nodes} × {delay_per_node*1000}ms)"
    )
    print(f"  Parallel time:    ~{expected_async:.3f} seconds (all concurrent)")
    print(f"  Speedup:          {speedup:.1f}x faster! 🚀")

    print("\n💡 In hybrid_chat.py:")
    print("  - OLD: Each Neo4j query waited for the previous one")
    print("  - NEW: All Neo4j queries run at the same time")
    print("  - Benefit increases with more nodes!")

    print("\n" + "=" * 70)


def run_detailed_comparison():
    """Show detailed breakdown for different node counts."""
    print("\n\n" + "=" * 70)
    print("  DETAILED PERFORMANCE BREAKDOWN")
    print("=" * 70)
    print("\n| Nodes | Sequential | Parallel | Speedup |")
    print("|-------|-----------|----------|---------|")

    delay = 0.08  # 80ms per node

    for num_nodes in [1, 3, 5, 10, 20]:
        seq_time = num_nodes * delay
        par_time = delay
        speedup = seq_time / par_time if par_time > 0 else 1

        print(
            f"| {num_nodes:5d} | {seq_time:8.3f}s | {par_time:7.3f}s | {speedup:6.1f}x |"
        )

    print("\n💡 Key Insight: The more nodes you query, the bigger the benefit!")


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    # Run the comparison
    asyncio.run(run_comparison())

    # Show detailed breakdown
    run_detailed_comparison()

    print("\n" + "=" * 70)
    print("  HOW THIS APPLIES TO hybrid_chat.py")
    print("=" * 70)
    print(
        """
In the real hybrid_chat.py:

BEFORE (Sequential):
  1. Fetch graph for beach #1    → 80ms
  2. Fetch graph for beach #2    → 80ms
  3. Fetch graph for beach #3    → 80ms
  4. Fetch graph for beach #4    → 80ms
  5. Fetch graph for beach #5    → 80ms
  ─────────────────────────────────────
  Total:                           400ms

AFTER (Parallel with asyncio.gather):
  1-5. Fetch ALL 5 beaches at once → 80ms
  ─────────────────────────────────────
  Total:                            80ms  (5x faster! ⚡)

The magic happens in fetch_graph_context():
  - Creates tasks for all nodes: [task1, task2, task3, ...]
  - Executes concurrently: await asyncio.gather(*tasks)
  - Neo4j driver handles concurrent connections efficiently
  - No raw HTTP calls needed - using AsyncGraphDatabase!
"""
    )
    print("=" * 70)

