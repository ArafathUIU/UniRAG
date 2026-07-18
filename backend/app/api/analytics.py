import sys
from pathlib import Path

from fastapi import APIRouter

from app.models.api import ChatRequest
from app.generation.chain import GenerationChain
from app.generation.streaming import sse_stream
from app.retrieval.search import RetrievalPipeline
from app.retrieval.reranker import Reranker
from app.ingestion.embedder import Embedder

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from unirag.analytics import ReasoningEngine, AnalyticsConfig

router = APIRouter()

KB_PATH = Path(__file__).resolve().parents[3] / "docs" / "research" / "rag-bangladesh-university-chatbot" / "Bangladesh_University_Knowledge_Base.md"

analytics_engine = ReasoningEngine(
    doc_path=str(KB_PATH),
    config=AnalyticsConfig.default(),
)

embedder = Embedder()
reranker = Reranker()
retriever = RetrievalPipeline(embedder=embedder, reranker=reranker)
chain = GenerationChain(retriever=retriever)


@router.post("/chat/analyze")
async def analyze_chat(request: ChatRequest):
    result = analytics_engine.analyze(request.message)
    return {
        "query": result.query,
        "classification": {
            "pattern": result.classification.pattern.name,
            "label": result.classification.pattern.label,
            "confidence": result.classification.confidence,
            "universities": result.classification.mentioned_universities,
        },
        "response": result.response or "[LLM response would appear here]",
        "chunks_retrieved": len(result.retrieved_chunks),
    }


@router.get("/analytics/patterns")
async def list_patterns():
    return {"patterns": analytics_engine.list_available_patterns()}


@router.post("/analytics/classify")
async def classify_query(query: str):
    result = analytics_engine.classifier.classify(query)
    return {
        "pattern": result.pattern.name,
        "confidence": result.confidence,
        "universities": result.mentioned_universities,
        "majors": result.mentioned_majors,
        "reasoning": result.reasoning,
    }
