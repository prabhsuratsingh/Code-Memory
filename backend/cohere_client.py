import os
from typing import List
from dotenv import load_dotenv
import cohere

load_dotenv()

COHERE_API_KEY = os.getenv("COHERE_API_KEY")
EMBED_MODEL = os.getenv("COHERE_EMBED_MODEL", "embed-english-v3.0")
GEN_MODEL = os.getenv("COHERE_GEN_MODEL", "command-a-03-2025")

co = cohere.ClientV2(api_key=COHERE_API_KEY)


def embed_text(texts: List[str]) -> List[List[float]]:
    resp = co.embed(
        model=EMBED_MODEL,
        texts=texts,
        input_type="search_document"
    )

    return resp.embeddings.float_


def summarize_commit(diff: str, commit_message: str) -> str:
    prompt = f"""
You are an assistant that writes concise, high-level summaries of git commits.

Commit message:
{commit_message}

Diff:
{diff}

Write a 2–3 sentence summary that focuses on the purpose and behavior change, 
not low-level line edits. Don't mention filenames unless important.
"""
    resp = co.chat(
        model=GEN_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
        temperature=0.4
    )

    return resp.message.content[0].text


def infer_reason(diff: str, commit_message: str) -> str:
    prompt = f"""
You are an assistant that infers the developer's motivation behind code changes.

Commit message:
{commit_message}

Diff:
{diff}

Explain WHY this change was made in 2–3 short bullet points.
Focus on the underlying problem, bug, or goal being addressed.
"""
    resp = co.chat(
        model=GEN_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=220,
        temperature=0.5
    )
    return resp.message.content[0].text


def answer_query(query: str, contexts: List[str]) -> str:
    context_block = "\n\n---\n\n".join(contexts)
    prompt = f"""
You are an assistant helping a developer understand the history of a codebase.

User question:
{query}

You have access to several "code memories" – summaries of past commits and their reasons:

{context_block}

Based on these memories, answer the user's question by:
1. Explaining the reasoning behind relevant changes
2. Referencing specific commits when helpful (by hash prefix if available)
3. Connecting patterns across commits

If you are unsure or there is not enough information, say so clearly.
Keep the answer under 300 words.
"""
    resp = co.chat(
        model=GEN_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=350,
        temperature=0.4
    )
    return resp.message.content[0].text
