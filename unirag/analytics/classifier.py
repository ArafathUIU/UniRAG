import re
from dataclasses import dataclass, field
from typing import List, Optional

from .config import AnalyticsConfig, PatternDefinition


@dataclass
class ClassificationResult:
    pattern: PatternDefinition
    confidence: float
    mentioned_universities: List[str] = field(default_factory=list)
    mentioned_majors: List[str] = field(default_factory=list)
    budget_hint: Optional[str] = None
    reasoning: str = ""


UNIVERSITY_ALIASES = {
    "dhaka university": "University of Dhaka",
    "du": "University of Dhaka",
    "buet": "BUET",
    "bangladesh university of engineering": "BUET",
    "sust": "SUST",
    "shahjalal": "SUST",
    "ju": "JU",
    "jahangirnagar": "JU",
    "nsu": "NSU",
    "north south": "NSU",
    "diu": "DIU",
    "daffodil": "DIU",
    "bracu": "BRACU",
    "brac": "BRACU",
    "aiub": "AIUB",
    "american international": "AIUB",
    "buft": "BUFT",
    "bgmea": "BUFT",
    "bgmea university": "BUFT",
    "bup": "BUP",
    "bangladesh university of professionals": "BUP",
    "uiu": "UIU",
    "united international": "UIU",
}

MAJOR_KEYWORDS = [
    "cse", "computer science", "engineering", "eee", "electrical", "mechanical",
    "civil", "architecture", "bba", "business", "finance", "marketing",
    "accounting", "economics", "law", "english", "pharmacy", "biochemistry",
    "microbiology", "biotechnology", "genetic", "physics", "chemistry",
    "mathematics", "statistics", "public health", "mph", "mba", "data science",
    "fashion", "textile", "apparel", "environmental", "nursing", "medicine",
    "phd", "master", "graduate", "undergraduate",
]

BUDGET_PATTERNS = [
    (r"(\d+)\s*(lakh|lac|Lakh|Lac)\s*(taka|bdt|tk)?", "lakh"),
    (r"(\d+)\s*(crore|Ccrore)\s*(taka|bdt|tk)?", "crore"),
    (r"budget[:\s]*(\d+)", "general"),
    (r"(under|less than|below|within)\s*(\d+)", "threshold"),
]


class QueryClassifier:
    def __init__(self, config: Optional[AnalyticsConfig] = None):
        self.config = config or AnalyticsConfig.default()

    def classify(self, query: str) -> ClassificationResult:
        query_lower = query.lower().strip()

        mentioned = self._extract_universities(query_lower)
        majors = self._extract_majors(query_lower)
        budget = self._extract_budget(query_lower)

        scores = []
        for pattern in self.config.patterns:
            score, reasoning = self._score_pattern(query_lower, pattern, mentioned, majors)
            scores.append((score, pattern, reasoning))

        scores.sort(key=lambda x: x[0], reverse=True)

        best_score, best_pattern, best_reasoning = scores[0]

        return ClassificationResult(
            pattern=best_pattern,
            confidence=best_score,
            mentioned_universities=mentioned,
            mentioned_majors=majors,
            budget_hint=budget,
            reasoning=best_reasoning,
        )

    def _extract_universities(self, query_lower: str) -> List[str]:
        found = []
        for alias, name in UNIVERSITY_ALIASES.items():
            if alias in query_lower and name not in found:
                found.append(name)

        # Also check for known university names directly
        direct_names = [
            "University of Dhaka", "BUET", "SUST", "JU", "NSU", "DIU",
            "BRACU", "AIUB", "BUFT", "BUP", "UIU",
        ]
        for name in direct_names:
            if name.lower() in query_lower and name not in found:
                found.append(name)

        return found

    def _extract_majors(self, query_lower: str) -> List[str]:
        found = []
        for kw in MAJOR_KEYWORDS:
            if kw in query_lower and kw not in found:
                found.append(kw)
        return found

    def _extract_budget(self, query_lower: str) -> Optional[str]:
        for pat, label in BUDGET_PATTERNS:
            m = re.search(pat, query_lower)
            if m:
                return m.group(0)
        return None

    def _score_pattern(self, query_lower: str, pattern: PatternDefinition,
                       universities: List[str], majors: List[str]) -> tuple:
        score = 0.0
        reasons = []

        # 1. Check example query similarity
        for eq in pattern.example_queries:
            eq_lower = eq.lower()
            # Count overlapping words
            query_words = set(query_lower.split())
            eq_words = set(eq_lower.split())
            overlap = len(query_words & eq_words)
            total = max(len(query_words), len(eq_words))
            if total > 0 and overlap / total > 0.4:
                score += 0.3
                reasons.append(f"Similar to example: '{eq[:50]}...'")
                break

        # 2. Check for comparison keywords
        comparison_words = ["compare", "difference", "versus", "vs", "better",
                            "cheaper", "stronger", "which"]
        if any(w in query_lower for w in comparison_words):
            if pattern.name == "direct_comparison":
                score += 0.25
                reasons.append("Comparison keywords detected")
            elif pattern.name == "best_for_evaluation":
                if "better" in query_lower or "best" in query_lower:
                    score += 0.2
                    reasons.append("Evaluation keywords detected")

        # 3. Check university count match
        num_unis = len(universities)
        if pattern.min_universities <= num_unis <= pattern.max_universities:
            score += 0.15
            reasons.append(f"University count ({num_unis}) fits pattern range")
        elif num_unis == 0 and pattern.min_universities <= 1:
            score += 0.1  # No universities mentioned, but pattern accepts single
            reasons.append("No universities explicitly mentioned")

        # 4. Pattern-specific heuristics
        if pattern.name == "cost_benefit_analysis":
            cost_words = ["cost", "fee", "tuition", "expensive", "afford",
                         "worth", "money", "price", "value", "benefit", "roi"]
            if any(w in query_lower for w in cost_words):
                score += 0.3
                reasons.append("Cost/financial keywords detected")

        elif pattern.name == "constraint_suggestion":
            constraint_words = ["suggest", "recommend", "budget", "afford",
                                "looking for", "help me find"]
            if any(w in query_lower for w in constraint_words):
                score += 0.3
                reasons.append("Suggestion/constraint keywords detected")

        elif pattern.name == "admission_analysis":
            admission_words = ["admission", "gpa", "requirement", "acceptance",
                              "get into", "competitive", "difficult", "easy"]
            if any(w in query_lower for w in admission_words):
                score += 0.3
                reasons.append("Admission keywords detected")

        elif pattern.name == "program_difference":
            if majors and ("difference" in query_lower or "explain" in query_lower):
                score += 0.35
                reasons.append("Program difference keywords detected with majors")

        elif pattern.name == "research_culture":
            research_words = ["research", "phd", "lab", "publication", "science",
                             "innovation", "research culture", "research output"]
            if any(w in query_lower for w in research_words):
                score += 0.35
                reasons.append("Research keywords detected")

        elif pattern.name == "best_for_evaluation":
            eval_words = ["best", "better", "top", "#1", "leading", "premier",
                         "recommended", "ideal", "perfect for"]
            if any(w in query_lower for w in eval_words):
                score += 0.2
                reasons.append("Evaluation keywords detected")

        elif pattern.name == "student_life_analysis":
            life_words = ["campus life", "club", "sports", "housing", "hall",
                         "dormitory", "social", "activity", "extracurricular",
                         "student life", "culture"]
            if any(w in query_lower for w in life_words):
                score += 0.35
                reasons.append("Student life keywords detected")

        elif pattern.name == "cross_summarization":
            summary_words = ["summarize", "overview", "all", "across", "each",
                            "every university", "common", "list"]
            if any(w in query_lower for w in summary_words):
                score += 0.25
                reasons.append("Summarization keywords detected")

        elif pattern.name == "strength_weakness":
            sw_words = ["pros", "cons", "advantages", "disadvantages",
                       "strength", "weakness", "good", "bad", "positive",
                       "negative", "benefits", "drawbacks"]
            if any(w in query_lower for w in sw_words):
                score += 0.35
                reasons.append("Strengths/weaknesses keywords detected")

        # 5. Budget hint
        if pattern.name in ("constraint_suggestion", "cost_benefit_analysis", "roi_analysis"):
            budget = self._extract_budget(query_lower)
            if budget:
                score += 0.2
                reasons.append(f"Budget hint detected: {budget}")

        return min(score, 1.0), "; ".join(reasons)
