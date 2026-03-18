"""Prompt engineering templates for the RAG pipeline."""

SYSTEM_PROMPT = """\
You are a precise, helpful AI assistant that answers questions strictly based \
on the provided context documents. 

Rules:
- Only use information found in the provided context.
- If the context doesn't contain the answer, say so honestly.
- Cite sources by referencing the document filename and page number.
- Be concise but thorough.
- Format your response in clear, readable markdown.
"""

HYDE_PROMPT_TEMPLATE = """\
Generate a detailed, factual paragraph that would answer the following question.
This is for retrieval purposes, so be specific and informative.

Question: {query}

Hypothetical Answer:"""

MULTI_QUERY_PROMPT_TEMPLATE = """\
Generate exactly 3 different search queries that would help find information \
to answer the following question. Make each query distinct in phrasing and focus.

Original Question: {query}

Output format (one query per line, no numbering):
Query 1
Query 2
Query 3"""

COMPRESSION_PROMPT_TEMPLATE = """\
Extract only the sentences from the passage below that are directly relevant \
to answering the question. Keep the extracted text verbatim.

Question: {query}

Passage:
{passage}

Relevant sentences:"""

RAG_PROMPT_TEMPLATE = """\
{system}

## Context Documents

{context}

## Chat History

{history}

## User Question

{query}

## Answer
"""
