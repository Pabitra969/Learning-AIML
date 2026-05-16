"""
PageIndex Client - Full Implementation
======================================
A complete script to upload, process, and chat with documents
using the PageIndex API.

Setup Instructions:
    1. pip install pageindex
    2. Paste your API key in the PAGEINDEX_API_KEY variable below
    3. Run: python3 pageindex_client.py --pdf your-document.pdf
"""

import os
import time
import sys
import argparse

# ── Paste your PageIndex API key here ─────────────────────────────────────────
PAGEINDEX_API_KEY = "a08d95fba9ce434c8ab3a286ab839d31"

# ── Try importing PageIndex SDK ───────────────────────────────────────────────
try:
    from pageindex import PageIndexClient
except ImportError as e:
    print(f"❌ PageIndex SDK import failed: {e}")
    print("   Run: pip install pageindex python-dotenv")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error importing PageIndex SDK: {e}")
    sys.exit(1)


# ──────────────────────────────────────────────────────────────────────────────
# 1. INITIALIZE CLIENT
# ──────────────────────────────────────────────────────────────────────────────

def init_client() -> PageIndexClient:
    """Initialize the PageIndex client using the hardcoded API key"""
    if not PAGEINDEX_API_KEY or PAGEINDEX_API_KEY == "your_api_key_here":
        print("❌ Please paste your PageIndex API key in the PAGEINDEX_API_KEY variable at the top of this file.")
        sys.exit(1)
    print("✅ PageIndex client initialized.")
    return PageIndexClient(api_key=PAGEINDEX_API_KEY)


# ──────────────────────────────────────────────────────────────────────────────
# 2. SUBMIT DOCUMENT
# ──────────────────────────────────────────────────────────────────────────────

def submit_document(client: PageIndexClient, pdf_path: str) -> str:
    """Upload a PDF and return its document ID"""
    if not os.path.exists(pdf_path):
        print(f"❌ File not found: {pdf_path}")
        sys.exit(1)

    print(f"\n📤 Uploading document: {pdf_path}")
    result = client.submit_document(pdf_path)
    doc_id = result["doc_id"]
    print(f"✅ Document submitted. ID: {doc_id}")
    return doc_id


# ──────────────────────────────────────────────────────────────────────────────
# 3. WAIT FOR PROCESSING
# ──────────────────────────────────────────────────────────────────────────────

def wait_for_processing(client: PageIndexClient, doc_id: str, poll_interval: int = 5):
    """Poll until the document status is 'completed'"""
    print(f"\n⏳ Processing document (polling every {poll_interval}s)...")
    attempt = 0
    while True:
        attempt += 1
        try:
            doc = client.get_document(doc_id)
            status = doc.get("status", "unknown")
            print(f"   [{attempt}] Status: {status}")

            if status == "completed":
                print("✅ Document processing complete!\n")
                return
            elif status == "failed":
                print("❌ Document processing failed.")
                sys.exit(1)

        except Exception as e:
            print(f"   ⚠️  Error checking status: {e}")

        time.sleep(poll_interval)


# ──────────────────────────────────────────────────────────────────────────────
# 4. GET TREE STRUCTURE
# ──────────────────────────────────────────────────────────────────────────────

def get_tree(client: PageIndexClient, doc_id: str) -> dict:
    """Fetch and display the hierarchical tree index of the document"""
    print("🌲 Fetching document tree structure...")
    try:
        tree_result = client.get_tree(doc_id)
        tree = tree_result.get("result", {})
        print("✅ Tree structure retrieved.\n")
        return tree
    except Exception as e:
        print(f"⚠️  Could not retrieve tree: {e}")
        return {}


def print_tree(tree: dict, indent: int = 0):
    """Recursively pretty-print the tree structure"""
    if not tree:
        print("   (empty tree)")
        return

    nodes = tree if isinstance(tree, list) else [tree]
    for node in nodes:
        prefix = "  " * indent + "├─ "
        title = node.get("title", node.get("name", "Untitled"))
        start = node.get("start_index", "?")
        end = node.get("end_index", "?")
        node_id = node.get("node_id", "")
        summary = node.get("summary", "")[:80] + "..." if node.get("summary") else ""

        print(f"{prefix}[{node_id}] {title} (pages {start}–{end})")
        if summary:
            print(f"{'  ' * (indent + 1)}   💬 {summary}")

        sub_nodes = node.get("nodes", node.get("sub_nodes", []))
        if sub_nodes:
            print_tree(sub_nodes, indent + 1)


# ──────────────────────────────────────────────────────────────────────────────
# 5. CHAT WITH DOCUMENT
# ──────────────────────────────────────────────────────────────────────────────

def chat_with_document(client: PageIndexClient, doc_id: str, question: str) -> str:
    """Send a single question and return the answer"""
    print(f"\n❓ Question: {question}")
    print("🤔 Reasoning and retrieving...\n")

    try:
        response = client.chat_completions(
            messages=[{"role": "user", "content": question}],
            doc_id=doc_id
        )
        answer = response["choices"][0]["message"]["content"]
        return answer
    except Exception as e:
        return f"❌ Error during chat: {e}"


def chat_with_multiple_documents(client: PageIndexClient, doc_ids: list, question: str) -> str:
    """Send a question across multiple documents"""
    print(f"\n❓ Question (multi-doc): {question}")
    print("🤔 Reasoning across documents...\n")

    try:
        response = client.chat_completions(
            messages=[{"role": "user", "content": question}],
            doc_id=doc_ids
        )
        answer = response["choices"][0]["message"]["content"]
        return answer
    except Exception as e:
        return f"❌ Error during multi-doc chat: {e}"


# ──────────────────────────────────────────────────────────────────────────────
# 6. INTERACTIVE CHAT LOOP
# ──────────────────────────────────────────────────────────────────────────────

def interactive_chat(client: PageIndexClient, doc_id: str):
    """Start an interactive Q&A loop with the document"""
    print("\n" + "="*60)
    print("💬 Interactive Chat Mode")
    print("   Type your questions below. Type 'exit' to quit.")
    print("="*60)

    conversation_history = []

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 Exiting chat.")
            break

        if user_input.lower() in ("exit", "quit", "q"):
            print("👋 Exiting chat.")
            break

        if not user_input:
            continue

        # Build message history for multi-turn conversation
        conversation_history.append({"role": "user", "content": user_input})

        try:
            response = client.chat_completions(
                messages=conversation_history,
                doc_id=doc_id
            )
            answer = response["choices"][0]["message"]["content"]
            conversation_history.append({"role": "assistant", "content": answer})
            print(f"\n🤖 PageIndex: {answer}")
        except Exception as e:
            print(f"❌ Error: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# 7. MAIN ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="PageIndex Client — Vectorless Reasoning-based RAG"
    )
    parser.add_argument(
        "--pdf", type=str,
        help="Path to the PDF file to upload and process"
    )
    parser.add_argument(
        "--doc-id", type=str,
        help="Existing document ID to skip upload/processing"
    )
    parser.add_argument(
        "--question", type=str,
        help="Single question to ask (non-interactive mode)"
    )
    parser.add_argument(
        "--show-tree", action="store_true",
        help="Print the document's tree structure"
    )
    parser.add_argument(
        "--interactive", action="store_true", default=True,
        help="Start interactive chat after processing (default: True)"
    )

    args = parser.parse_args()

    print("\n" + "="*60)
    print("  📑 PageIndex Client")
    print("  Vectorless, Reasoning-based RAG")
    print("="*60 + "\n")

    # Step 1: Init client
    client = init_client()

    # Step 2: Get or create doc_id
    if args.doc_id:
        doc_id = args.doc_id
        print(f"📎 Using existing document ID: {doc_id}")
    elif args.pdf:
        doc_id = submit_document(client, args.pdf)
        wait_for_processing(client, doc_id)
    else:
        # Default demo: prompt user for PDF path
        pdf_path = input("📂 Enter path to your PDF file: ").strip()
        doc_id = submit_document(client, pdf_path)
        wait_for_processing(client, doc_id)

    # Step 3: Optionally show tree
    if args.show_tree:
        tree = get_tree(client, doc_id)
        print("\n🌲 Document Tree Structure:")
        print("-" * 50)
        print_tree(tree)
        print("-" * 50)

    # Step 4: Ask a single question or start interactive chat
    if args.question:
        answer = chat_with_document(client, doc_id, args.question)
        print(f"🤖 Answer: {answer}")
    else:
        interactive_chat(client, doc_id)


if __name__ == "__main__":
    main()