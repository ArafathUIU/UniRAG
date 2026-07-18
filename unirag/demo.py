"""
Demo script showcasing all analytical patterns of the UniRAG reasoning engine.

Run with: python -m unirag.demo
Or:        python unirag/demo.py
"""

from unirag.analytics.engine import ReasoningEngine


DOC_PATH = r"docs\research\rag-bangladesh-university-chatbot\Bangladesh_University_Knowledge_Base.md"

DEMO_QUERIES = [
    # Direct comparison
    ("direct_comparison", "Compare CSE programs between DU and BUET"),
    ("direct_comparison", "Compare tuition fees at NSU and BRACU"),

    # Best-for evaluation
    ("best_for_evaluation", "Which university is better for AI research?"),
    ("best_for_evaluation", "Best university for studying fashion design in Bangladesh"),

    # Cost-benefit analysis
    ("cost_benefit_analysis", "Analyze the cost-benefit of studying at BRACU vs NSU"),

    # University ranking
    ("university_ranking", "Which university has the strongest research culture?"),
    ("university_ranking", "Rank universities by faculty quality"),

    # Constraint-based suggestion
    ("constraint_suggestion", "Suggest universities based on budget and preferred major"),
    ("constraint_suggestion", "I have a budget of 10 lakh taka, where can I study CSE?"),

    # Cross summarization
    ("cross_summarization", "Summarize admission requirements across universities"),
    ("cross_summarization", "What are the tuition costs at all universities?"),

    # Admission analysis
    ("admission_analysis", "How hard is it to get into DU compared to BUET?"),
    ("admission_analysis", "What GPA do I need for admission to NSU?"),

    # Program difference
    ("program_difference", "Explain differences between BBA and BBS programs"),
    ("program_difference", "What is the difference between CSE and EEE?"),

    # ROI analysis
    ("roi_analysis", "Which university gives the best return on investment for CSE?"),
    ("roi_analysis", "Is it worth paying more for NSU over a public university?"),

    # Strength / weakness
    ("strength_weakness", "What are the pros and cons of studying at DU?"),
    ("strength_weakness", "Strengths and weaknesses of BRAC University"),

    # Student life
    ("student_life_analysis", "Which university has the best campus life?"),
    ("student_life_analysis", "Compare student clubs and activities across universities"),

    # Faculty analysis
    ("faculty_analysis", "Which university has the best faculty in computer science?"),
    ("faculty_analysis", "Compare faculty qualifications at DU and BUET"),

    # Research culture
    ("research_culture", "Where can I do the best PhD in Bangladesh?"),
    ("research_culture", "Compare research output of DU and BUET"),

    # Edge cases
    ("edge", "What is the admission process at UIU?"),
    ("edge", "Tell me about scholarships at DIU"),
]


def run_demo():
    engine = ReasoningEngine(DOC_PATH)

    print("=" * 72)
    print("  UniRAG -- Analytical Reasoning Engine Demo")
    print("  Pattern: Simulated responses (no LLM API required)")
    print("=" * 72)

    # First show all available patterns
    print("\n\n## Available Analytical Patterns\n")

    last_pattern = None
    for pattern_name, query in DEMO_QUERIES:
        if pattern_name != last_pattern:
            print(f"\n{'=' * 72}")
            print(f"  PATTERN: {pattern_name}")
            print(f"{'=' * 72}")
            last_pattern = pattern_name

        print(f"\n>>> {query}")
        result = engine.simulate(query)
        print(result.response)
        print()

    # Full interactive mode summary
    print("\n" + "=" * 72)
    print("  To explore interactively:  python -m unirag")
    print("  To query directly:          python -m unirag \"your query here\"")
    print("=" * 72)


if __name__ == "__main__":
    run_demo()
