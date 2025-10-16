# hybrid_chat.py
import json
import time
import asyncio
from typing import List
from openai import AsyncOpenAI
from pinecone import Pinecone, ServerlessSpec
from neo4j import AsyncGraphDatabase
import config
from colors import (
    Colors,
    Style,
    bold,
    colorize,
    separator,
    success,
    warning,
    info,
    highlight,
)
from prompts import get_system_prompt, get_user_prompt

# -----------------------------
# Config
# -----------------------------
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"
TOP_K = 5

INDEX_NAME = config.PINECONE_INDEX_NAME

# -----------------------------
# Initialize clients
# -----------------------------
client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
pc = Pinecone(api_key=config.PINECONE_API_KEY)

# Connect to Pinecone index
# Fix: Use list comprehension to get index names (v3+ compatible)
existing_indexes = [index.name for index in pc.list_indexes()]

if INDEX_NAME not in existing_indexes:
    print(f"Creating serverless index: {INDEX_NAME}")
    pc.create_index(
        name=INDEX_NAME,
        dimension=config.PINECONE_VECTOR_DIM,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="gcp",  # Fixed: Changed from "aws" to match region
            region="us-east1",  # Fixed: Proper GCP region format
        ),
    )
    # Wait for index to be ready
    print("Waiting for index to be ready...")
    while not pc.describe_index(INDEX_NAME).status["ready"]:
        time.sleep(1)
    print("Index is ready!")

index = pc.Index(INDEX_NAME)

# Connect to Neo4j (Async)
driver = AsyncGraphDatabase.driver(
    config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
)


# -----------------------------
# Helper functions
# -----------------------------
async def embed_text(text: str) -> List[float]:
    """Get embedding for a text string (async)."""
    resp = await client.embeddings.create(model=EMBED_MODEL, input=[text])
    return resp.data[0].embedding


async def pinecone_query(query_text: str, top_k=TOP_K):
    """Query Pinecone index using embedding (async)."""
    # Get embedding asynchronously
    vec = await embed_text(query_text)

    # Pinecone doesn't have async support, so run in thread pool
    res = await asyncio.to_thread(
        index.query,
        vector=vec,
        top_k=top_k,
        include_metadata=True,
        include_values=False,
    )

    print("\n" + separator("=", 80, Colors.BRIGHT_MAGENTA))
    print(bold(colorize("📍 PINECONE RETRIEVAL RESULTS", Style.PINECONE)))
    print(separator("=", 80, Colors.BRIGHT_MAGENTA))
    print(
        f"{colorize('Query:', Colors.BRIGHT_CYAN)} {colorize(query_text, Colors.WHITE)}"
    )
    print(
        f"{colorize('Total matches found:', Colors.BRIGHT_CYAN)} {colorize(str(len(res['matches'])), Style.SCORE)}\n"
    )

    for i, match in enumerate(res["matches"], 1):
        meta = match.get("metadata", {})
        score = match.get("score", 0)

        # Color score based on value
        if score > 0.7:
            score_color = Colors.BRIGHT_GREEN
        elif score > 0.5:
            score_color = Colors.BRIGHT_YELLOW
        else:
            score_color = Colors.BRIGHT_RED

        print(f"\n{colorize(f'[Match {i}]', Colors.BRIGHT_YELLOW)}")
        print(f"  {colorize('ID:', Colors.CYAN)} {colorize(match['id'], Style.ID)}")
        print(
            f"  {colorize('Score:', Colors.CYAN)} {colorize(f'{score:.4f}', score_color)}"
        )
        print(
            f"  {colorize('Name:', Colors.CYAN)} {colorize(meta.get('name', 'N/A'), Style.NAME)}"
        )
        print(
            f"  {colorize('Type:', Colors.CYAN)} {colorize(meta.get('type', 'N/A'), Colors.BRIGHT_WHITE)}"
        )
        print(
            f"  {colorize('Region:', Colors.CYAN)} {colorize(meta.get('region', 'N/A'), Colors.BRIGHT_BLUE)}"
        )

        tags = meta.get("tags", [])
        if tags:
            tags_str = ", ".join([colorize(tag, Style.TAG) for tag in tags])
            print(f"  {colorize('Tags:', Colors.CYAN)} {tags_str}")

        if meta.get("description"):
            desc = (
                meta["description"][:150] + "..."
                if len(meta.get("description", "")) > 150
                else meta.get("description", "")
            )
            print(
                f"  {colorize('Description:', Colors.CYAN)} {colorize(desc, Colors.WHITE)}"
            )

    print("\n" + separator("=", 80, Colors.BRIGHT_MAGENTA) + "\n")
    return res["matches"]


async def fetch_single_node_context(nid: str, idx: int):
    """Fetch context for a single node (async helper with own session)."""
    q = (
        "MATCH (n:Entity {id:$nid})-[r]-(m:Entity) "
        "RETURN type(r) AS rel, labels(m) AS labels, m.id AS id, "
        "m.name AS name, m.type AS type, m.description AS description "
        "LIMIT 10"
    )

    # Each task gets its own session for parallel execution
    async with driver.session() as session:
        result = await session.run(q, nid=nid)
        records = await result.data()

        node_facts = []
        for r in records:
            fact = {
                "source": nid,
                "rel": r["rel"],
                "target_id": r["id"],
                "target_name": r["name"],
                "target_desc": (r["description"] or "")[:400],
                "labels": r["labels"],
            }
            node_facts.append(fact)

    # Return both the facts and metadata for later printing
    return {"nid": nid, "idx": idx, "facts": node_facts}


async def fetch_graph_context(node_ids: List[str], neighborhood_depth=1):
    """Fetch neighboring nodes from Neo4j in parallel (async)."""
    print("\n" + separator("=", 80, Colors.BRIGHT_GREEN))
    print(bold(colorize("🔗 NEO4J GRAPH RETRIEVAL (PARALLEL)", Style.NEO4J)))
    print(separator("=", 80, Colors.BRIGHT_GREEN))
    print(
        f"{colorize('Fetching graph context for', Colors.BRIGHT_CYAN)} {colorize(str(len(node_ids)), Style.SCORE)} {colorize('node(s) in parallel', Colors.BRIGHT_CYAN)}\n"
    )

    # Create tasks for all node queries to run in parallel
    # Each task creates its own session for true parallel execution
    tasks = [fetch_single_node_context(nid, idx) for idx, nid in enumerate(node_ids, 1)]

    # Execute all queries concurrently (returns list of dicts with nid, idx, facts)
    results = await asyncio.gather(*tasks)

    # Now print results in order (after all queries complete) to avoid interleaved output
    all_facts = []
    for result in results:
        nid = result["nid"]
        idx = result["idx"]
        node_facts = result["facts"]

        print(
            f"\n{colorize(f'[Source Node {idx}:', Colors.BRIGHT_YELLOW)} {colorize(nid, Style.ID)}{colorize(']', Colors.BRIGHT_YELLOW)}"
        )

        if node_facts:
            print(
                f"  {colorize('Connected nodes:', Colors.CYAN)} {colorize(str(len(node_facts)), Style.SCORE)}"
            )
            for i, fact in enumerate(node_facts, 1):
                source = colorize(fact["source"], Style.ID)
                rel = colorize(fact["rel"], Colors.BRIGHT_MAGENTA)
                target_id = colorize(fact["target_id"], Style.ID)
                target_name = colorize(fact["target_name"], Style.NAME)
                print(
                    f"  {colorize('└─', Colors.BRIGHT_BLACK)} {colorize(f'[{i}]', Colors.BRIGHT_YELLOW)} {source} {colorize('--[', Colors.WHITE)}{rel}{colorize(']-->', Colors.WHITE)} {target_id} ({target_name})"
                )
            all_facts.extend(node_facts)
        else:
            print(f"  {warning('⚠️  No connections found for this node')}")

    print(
        f"\n{colorize('📊 Total graph facts retrieved:', Colors.BRIGHT_CYAN)} {colorize(str(len(all_facts)), Style.SCORE)}"
    )
    print(separator("=", 80, Colors.BRIGHT_GREEN) + "\n")
    return all_facts


def build_prompt(user_query, pinecone_matches, graph_facts):
    """Build a chat prompt combining vector DB matches and graph facts."""
    vec_context = []
    for m in pinecone_matches:
        meta = m["metadata"]
        score = m.get("score", None)
        snippet = f"- id: {m['id']}, name: {meta.get('name','')}, type: {meta.get('type','')}, score: {score}"
        if meta.get("city"):
            snippet += f", city: {meta.get('city')}"
        vec_context.append(snippet)

    graph_context = [
        f"- ({f['source']}) -[{f['rel']}]-> ({f['target_id']}) {f['target_name']}: {f['target_desc']}"
        for f in graph_facts
    ]

    prompt = [
        {"role": "system", "content": get_system_prompt()},
        {
            "role": "user",
            "content": get_user_prompt(
                user_query=user_query,
                vec_context=vec_context,
                graph_context=graph_context,
            ),
        },
    ]
    return prompt


def search_summary(matches, graph_facts):
    """
    Generate a comprehensive summary of search results.

    Args:
        matches: List of Pinecone matches with metadata
        graph_facts: List of Neo4j graph relationships

    Returns:
        Dictionary with structured summary information
    """
    summary = {
        "total_matches": len(matches),
        "total_graph_connections": len(graph_facts),
        "destinations": [],
        "relationships": [],
        "entities": {},
    }

    # Extract information from Pinecone matches
    for match in matches:
        meta = match.get("metadata", {})
        destination_info = {
            "id": match.get("id"),
            "name": meta.get("name", "N/A"),
            "type": meta.get("type", "N/A"),
            "region": meta.get("region", "N/A"),
            "score": match.get("score", 0),
            "description": meta.get("description", "")[:200],  # First 200 chars
        }
        summary["destinations"].append(destination_info)

    # Extract information from graph facts
    for fact in graph_facts:
        # Add relationship info
        rel_info = {
            "source": fact.get("source"),
            "relationship": fact.get("rel"),
            "target_id": fact.get("target_id"),
            "target_name": fact.get("target_name"),
            "target_description": fact.get("target_desc", "")[:200],
        }
        summary["relationships"].append(rel_info)

        # Track unique entities
        target_id = fact.get("target_id")
        if target_id and target_id not in summary["entities"]:
            summary["entities"][target_id] = {
                "name": fact.get("target_name"),
                "description": fact.get("target_desc", ""),
                "labels": fact.get("labels", []),
            }

    return summary


async def call_chat(prompt_messages):
    """Call OpenAI ChatCompletion (async)."""
    resp = await client.chat.completions.create(
        model=CHAT_MODEL, messages=prompt_messages, max_tokens=600, temperature=0.2
    )
    return resp.choices[0].message.content


# -----------------------------
# Interactive chat
# -----------------------------
async def interactive_chat():
    print("\n" + colorize("🌏 " * 20, Colors.BRIGHT_YELLOW))
    print(bold(colorize("  VIETNAM TRAVEL HYBRID ASSISTANT (ASYNC)", Style.HEADER)))
    print(
        colorize(
            "  Powered by: Pinecone (Vector DB) + Neo4j (Graph DB) + OpenAI",
            Colors.BRIGHT_CYAN,
        )
    )

    print(colorize("🌏 " * 20, Colors.BRIGHT_YELLOW))
    print(
        f"\n{colorize('Type', Colors.WHITE)} {colorize('exit', Colors.BRIGHT_YELLOW)} {colorize('or', Colors.WHITE)} {colorize('quit', Colors.BRIGHT_YELLOW)} {colorize('to end the session.', Colors.WHITE)}\n"
    )

    while True:
        # Use asyncio-friendly input
        query = await asyncio.to_thread(
            input,
            f"\n{colorize('💬 Enter your travel question:', Colors.BRIGHT_CYAN)} ",
        )
        query = query.strip()

        if not query or query.lower() in ("exit", "quit"):
            print(
                f"\n{success('👋 Thank you for using Vietnam Travel Assistant! Safe travels!')}\n"
            )
            break

        # Step 1: Pinecone vector search
        matches = await pinecone_query(query, top_k=TOP_K)
        match_ids = [m["id"] for m in matches]

        # Step 2: Neo4j graph retrieval (runs in parallel for multiple nodes)
        graph_facts = await fetch_graph_context(match_ids)

        # Step 2.5: Generate search summary (optional - for analysis/logging)
        #  summary = search_summary(matches, graph_facts)

        # Step 3: Build prompt
        prompt = build_prompt(query, matches, graph_facts)

        # Step 4: Get AI answer
        print("\n" + separator("=", 80, Colors.BRIGHT_CYAN))
        print(bold(colorize("🤖 AI ASSISTANT RESPONSE", Style.AI)))
        print(separator("=", 80, Colors.BRIGHT_CYAN))
        answer = await call_chat(prompt)
        print(f"\n{colorize(answer, Colors.WHITE)}\n")
        print(separator("=", 80, Colors.BRIGHT_CYAN) + "\n")


if __name__ == "__main__":
    asyncio.run(interactive_chat())
