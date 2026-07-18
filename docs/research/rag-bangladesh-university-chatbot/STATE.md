# State: RAG Bangladesh University Chatbot

## Phase status
- fuzzy: done
- source: 0 pages captured
- think: 0 sources processed
- evolve: last check at 0 sources
- gap: not-done
- revisit: last check at 0 sources
- synthesize: not-ready
- cycle: 0

## Current question
What is the optimal architecture and tech stack for a production RAG chatbot serving 10+ Bangladeshi universities, considering the existing KUET RAG system as a baseline, cross-lingual (Bangla/English) requirements, and resource-constrained deployment?

## Question evolution
v1: What is the best architecture, tech stack, and implementation approach for building a production-ready RAG chatbot for Bangladeshi university information?
v2 (after fuzzy): What is the optimal architecture and tech stack for a production RAG chatbot serving 10+ Bangladeshi universities, considering the existing KUET RAG system as a baseline, cross-lingual (Bangla/English) requirements, and resource-constrained deployment?

## Question drift
- detected: yes
- trigger: arxiv 2607.01115 - KUET already built a very similar RAG chatbot for Bangladesh
- signal: There's already a production system at chat.kuet.ac.bd doing exactly this for a single university — so the question shifts from "can it be done" to "how to do it better, at multi-university scale, with comparative intelligence"

## Fault lines
1. Single-university vs multi-university RAG architecture — different chunking, metadata strategies, routing
2. Cloud LLM (OpenAI) vs local LLM (Ollama/SLM) — critical for Bangladesh infrastructure and cost
3. English-only vs Bangla/English bilingual retrieval — cross-lingual embedding models needed
4. Monolith (simpler, cheaper) vs microservices (scalable, complex) — tradeoff at Bangladesh scale
5. Fresh scraped web data vs curated document uploads — web scraping reliability for BD university sites

## Key sources to prioritize
1. KUET RAG paper (arxiv 2607.01115) — most directly relevant, deployed system
2. Markaicode production RAG architecture guides — practical 2026 patterns
3. IBM RAG hallucination analysis — failure mode understanding
4. RAGOps paper (arxiv 2506.03401) — operations framework
5. RAGdb paper (arxiv 2602.22217) — edge/lightweight alternative for BD context

## Parking lot
- The KUET system at chat.kuet.ac.bd is already deployed and public — need to evaluate it
- ChromaDB vs Qdrant vs pgvector tradeoffs for BD-scale (10 unis, moderate document volume)
- Semantic caching can halve inference costs — critical for BD budget-conscious deployments

## Next suggested action
Run Source phase — crawl the top priority URLs starting with the KUET paper
