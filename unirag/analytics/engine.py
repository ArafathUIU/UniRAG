import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Callable

from .config import AnalyticsConfig
from .classifier import QueryClassifier, ClassificationResult
from .patterns import PatternTemplates


@dataclass
class RetrievalChunk:
    university: str
    section: str
    content: str
    source_line: int = 0

    def __str__(self):
        return f"[{self.university} / {self.section}]\n{self.content}\n"


@dataclass
class AnalysisResult:
    query: str
    classification: ClassificationResult
    retrieved_chunks: List[RetrievalChunk] = field(default_factory=list)
    prompt: str = ""
    response: str = ""
    error: Optional[str] = None


class KnowledgeBaseReader:
    """Reads and indexes the Bangladesh University Knowledge Base markdown document."""

    def __init__(self, doc_path: str):
        self.doc_path = doc_path
        self.raw_text = ""
        self.sections: Dict[str, Dict[str, str]] = {}  # uni_name -> {section_name: content}

    def load(self):
        with open(self.doc_path, 'r', encoding='utf-8') as f:
            self.raw_text = f.read()
        self._index()
        return self

    def _index(self):
        """Parse the markdown into university -> {section: content} structure."""
        lines = self.raw_text.split('\n')

        current_uni = None
        current_section = None
        current_content = []

        uni_pattern = re.compile(r'^## (.+)')
        section_pattern = re.compile(r'^### (.+)')

        for line in lines:
            uni_match = uni_pattern.match(line)
            if uni_match:
                # Save previous section
                if current_uni and current_section:
                    self._add_content(current_uni, current_section, current_content)
                elif current_uni and current_content:
                    # Content before first ### (the narrative intro)
                    self._add_content(current_uni, "__narrative__", current_content)

                current_uni = uni_match.group(1).strip()
                current_section = None
                current_content = []
                continue

            section_match = section_pattern.match(line)
            if section_match:
                if current_uni and current_section:
                    self._add_content(current_uni, current_section, current_content)
                elif current_uni and current_content:
                    self._add_content(current_uni, "__narrative__", current_content)

                current_section = section_match.group(1).strip()
                current_content = []
                continue

            current_content.append(line)

        # Save last section
        if current_uni and current_section:
            self._add_content(current_uni, current_section, current_content)
        elif current_uni and current_content:
            self._add_content(current_uni, "__narrative__", current_content)

    def _add_content(self, uni: str, section: str, lines: List[str]):
        text = '\n'.join(lines).strip()
        if not text:
            return
        if section == "__narrative__":
            if uni not in self.sections:
                self.sections[uni] = {}
            self.sections[uni]["basic_info"] = text
            return
        if uni not in self.sections:
            self.sections[uni] = {}
        # Normalize section names to match pattern required_sections
        normalized = self._normalize_section_name(section)
        if normalized:
            # Append if section already exists (e.g., multiple faculty sections)
            if normalized in self.sections[uni]:
                self.sections[uni][normalized] += "\n\n" + text
            else:
                self.sections[uni][normalized] = text

    def _normalize_section_name(self, name: str) -> Optional[str]:
        mapping = {
            "Admission Process": "admission_process",
            "Degrees Offered": "degrees_offered",
            "Faculties and Departments": "faculties_and_departments",
            "Faculties and Departments (Detailed)": "faculties_and_departments_detailed",
            "Credit System and Duration": "credit_system_and_duration",
            "Tuition and Costs Overview": "tuition_and_costs_overview",
            "Rankings": "rankings",
            "Campus and Facilities Overview": "campus_and_facilities_overview",
            "Scholarships and Financial Aid Overview": "scholarships_and_financial_aid_overview",
            "Notable Features": "notable_features",
            "Course Details and Credit Costing": "course_details_and_credit_costing",
            "Faculty Information": "faculty_information",
            "Scholarships (Detailed)": "scholarships",
            "Student Numbers": "student_numbers",
            "Research": "research",
            "Innovation": "innovation",
            "Administration": "administration",
            "News": "news",
            "Help Desk and Student Services": "help_desk",
            "Alumni": "alumni",
            "Campus": "campus",
            "Transport": "transport",
            "Library": "library",
            "Career Opportunities": "career",
            "Contact and Links": "contact_and_links",
        }
        return mapping.get(name)

    def get_uni_names(self) -> List[str]:
        return list(self.sections.keys())

    def get_section(self, uni: str, section_name: str) -> Optional[str]:
        uni_data = self.sections.get(uni, {})
        return uni_data.get(section_name)

    def get_sections(self, uni: str, section_names: List[str]) -> Dict[str, str]:
        uni_data = self.sections.get(uni, {})
        result = {}
        for name in section_names:
            if name in uni_data:
                result[name] = uni_data[name]
        return result

    def find_university(self, name: str) -> Optional[str]:
        """Find a university by partial name match."""
        name_lower = name.lower()
        for uni in self.sections:
            if name_lower in uni.lower():
                return uni
        return None

    def get_all_for_comparison(self, uni_names: List[str],
                                sections: List[str]) -> str:
        """Get relevant sections from multiple universities for comparison."""
        parts = []
        for name in uni_names:
            uni = self.find_university(name)
            if not uni:
                parts.append(f"[Note: No data found for '{name}']")
                continue
            parts.append(f"=== {uni} ===")
            for section in sections:
                content = self.get_section(uni, section)
                if content:
                    # Truncate very long sections
                    if len(content) > 3000:
                        content = content[:3000] + "...[truncated]"
                    parts.append(f"--- {section} ---")
                    parts.append(content)
        return "\n\n".join(parts)


class ReasoningEngine:
    """Orchestrates query classification, retrieval, and prompt construction."""

    def __init__(self, doc_path: str, config: Optional[AnalyticsConfig] = None):
        self.config = config or AnalyticsConfig.default()
        self.classifier = QueryClassifier(self.config)
        self.templates = PatternTemplates()
        self.kb = KnowledgeBaseReader(doc_path).load()
        self.llm_callback: Optional[Callable] = None

    def set_llm(self, callback: Callable[[str], str]):
        """Set a callback function that takes a prompt and returns LLM response."""
        self.llm_callback = callback

    def analyze(self, query: str) -> AnalysisResult:
        # 1. Classify first
        classification = self.classifier.classify(query)

        result = AnalysisResult(query=query, classification=classification)

        # 2. Determine which universities to retrieve
        unis = classification.mentioned_universities
        if not unis:
            # No universities mentioned -- use all or let the template decide
            unis = self.kb.get_uni_names()

        # 3. Retrieve relevant sections
        pattern = classification.pattern
        sections_to_get = pattern.required_sections

        chunks = []
        for uni_ref in unis:
            uni = self.kb.find_university(uni_ref)
            if uni:
                retrieved = self.kb.get_sections(uni, sections_to_get)
                for sec_name, content in retrieved.items():
                    chunks.append(RetrievalChunk(
                        university=uni,
                        section=sec_name,
                        content=content[:3000],  # truncate
                    ))

        result.retrieved_chunks = chunks

        # 4. Build context string
        context = self.kb.get_all_for_comparison(unis, sections_to_get)

        # 5. Build prompt using the appropriate template
        prompt = self._build_prompt(query, classification, context)
        result.prompt = prompt

        # 6. If LLM callback is set, get response
        if self.llm_callback:
            try:
                result.response = self.llm_callback(prompt)
            except Exception as e:
                result.error = str(e)
        else:
            result.response = "[No LLM configured. Use simulate() to see the prompt and expected output structure.]"

        return result

    def _build_prompt(self, query: str, classification: ClassificationResult,
                      context: str) -> str:
        pattern = classification.pattern
        template_fn = self.templates.get_template(pattern.name)

        if pattern.name == "direct_comparison":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                aspects=self._extract_aspects(query, pattern.required_sections),
                context_chunks=context,
            )
        elif pattern.name == "best_for_evaluation":
            return template_fn(
                criteria=query,
                context_chunks=context,
            )
        elif pattern.name == "cost_benefit_analysis":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                context_chunks=context,
            )
        elif pattern.name == "university_ranking":
            return template_fn(
                dimension=query,
                context_chunks=context,
            )
        elif pattern.name == "constraint_suggestion":
            return template_fn(context_chunks=context)
        elif pattern.name == "cross_summarization":
            return template_fn(
                topic=query,
                uni_names=classification.mentioned_universities or self.kb.get_uni_names(),
                context_chunks=context,
            )
        elif pattern.name == "admission_analysis":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                context_chunks=context,
            )
        elif pattern.name == "program_difference":
            return template_fn(
                programs=classification.mentioned_majors or ["the programs"],
                context_chunks=context,
            )
        elif pattern.name == "roi_analysis":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                context_chunks=context,
            )
        elif pattern.name == "strength_weakness":
            return template_fn(
                entities=classification.mentioned_universities or ["the university"],
                context_chunks=context,
            )
        elif pattern.name == "student_life_analysis":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                context_chunks=context,
            )
        elif pattern.name == "faculty_analysis":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                majors=classification.mentioned_majors,
                context_chunks=context,
            )
        elif pattern.name == "research_culture":
            return template_fn(
                entities=classification.mentioned_universities or ["the universities"],
                context_chunks=context,
            )
        else:
            return f"Analyze the following query using the knowledge base provided:\n\nQuery: {query}\n\nKnowledge Base:\n{context}"

    def _extract_aspects(self, query: str, all_sections: List[str]) -> List[str]:
        """Extract specific aspects mentioned in the query."""
        section_keywords = {
            "tuition": ["tuition", "fee", "cost", "expensive", "afford", "money"],
            "admission_process": ["admission", "gpa", "requirement", "apply", "eligibility"],
            "research": ["research", "lab", "publication", "phd"],
            "faculties_and_departments": ["faculty", "department", "professor", "teacher"],
            "rankings": ["ranking", "top", "best", "qs", "the", "world"],
            "career": ["job", "career", "placement", "salary", "employ"],
            "campus_and_facilities_overview": ["campus", "facility", "building", "lab", "library"],
            "scholarships_and_financial_aid_overview": ["scholarship", "waiver", "financial"],
            "degrees_offered": ["program", "degree", "course", "major"],
        }

        query_lower = query.lower()
        matched = []
        for section, keywords in section_keywords.items():
            if any(kw in query_lower for kw in keywords):
                if section in all_sections and section not in matched:
                    matched.append(section)

        return matched if matched else all_sections[:5]

    def simulate(self, query: str) -> AnalysisResult:
        """Run analysis without LLM, showing the prompt and expected output structure."""
        result = self.analyze(query)
        # Add a note about what an LLM would do
        result.response = self._generate_simulated_response(result)
        return result

    def _generate_simulated_response(self, result: AnalysisResult) -> str:
        """Generate a simulated response structure showing what an LLM would produce."""
        pattern = result.classification.pattern
        all_unis = self.kb.get_uni_names()
        unis = result.classification.mentioned_universities or all_unis
        display_unis = unis[:3]
        extra_uni_count = max(0, len(unis) - 3)
        majors = result.classification.mentioned_majors

        lines = []
        lines.append(f"# {pattern.label}: {result.query}")
        lines.append("")
        lines.append(f"**Classification confidence:** {result.classification.confidence:.0%}")
        lines.append(f"**Reasoning:** {result.classification.reasoning}")
        uni_display = ', '.join(display_unis)
        if extra_uni_count:
            uni_display += f" and {extra_uni_count} more"
        lines.append(f"**Universities identified:** {uni_display}")
        if majors:
            lines.append(f"**Programs/Majors identified:** {', '.join(majors)}")
        if result.classification.budget_hint:
            lines.append(f"**Budget hint:** {result.classification.budget_hint}")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## What would happen next (simulated)")
        lines.append("")
        lines.append("The LLM would receive a structured prompt containing:")
        lines.append(f"1. Pattern: **{pattern.name}** -- {pattern.description}")
        lines.append(f"2. Required data sections: {len(result.retrieved_chunks)} chunks from {len(unis)} universities")
        lines.append(f"3. Instructions for step-by-step reasoning with citations")
        lines.append("")
        lines.append("### Retrieved Knowledge Chunks")
        for chunk in result.retrieved_chunks[:8]:
            preview = chunk.content[:120].replace('\n', ' ')
            lines.append(f"- **{chunk.university}** / {chunk.section}: \"{preview}...\"")
        if len(result.retrieved_chunks) > 8:
            lines.append(f"- ... and {len(result.retrieved_chunks) - 8} more chunks")
        lines.append("")
        lines.append("### Expected Output Structure")
        if pattern.name == "direct_comparison":
            lines.append("| Aspect | Univ A | Univ B |")
            lines.append("|--------|--------|--------|")
            lines.append("| Tuition | ... | ... |")
            lines.append("| Duration | ... | ... |")
            lines.append("| Research Focus | ... | ... |")
            lines.append("")
            lines.append("**Detailed analysis paragraph for each aspect...**")
        elif pattern.name == "best_for_evaluation":
            lines.append("**Factor-by-factor analysis with evidence...**")
            lines.append("**Comparison table of universities...**")
            lines.append("**Final recommendation with reasoning...**")
        elif pattern.name == "cost_benefit_analysis":
            lines.append("**Cost breakdown table** -> **Career outcomes table** -> **Value assessment**")
        elif pattern.name == "constraint_suggestion":
            lines.append("**Inferred constraints** -> **Filtered recommendations** -> **Alternatives**")
        elif pattern.name == "cross_summarization":
            lines.append("**Summary table across all universities** -> **Detailed breakdown per university** -> **Key insights**")
        else:
            lines.append("**Structured analysis following the prompt template with evidence citations.**")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("*This is a simulated response. In production, an LLM (GPT-4, Claude, Gemini, etc.) would generate the actual analysis.*")

        return '\n'.join(lines)

    def list_available_patterns(self) -> str:
        lines = ["## Available Analytical Patterns", ""]
        for p in self.config.patterns:
            lines.append(f"### {p.label} (`{p.name}`)")
            lines.append(f"**Description:** {p.description}")
            lines.append("**Example queries:**")
            for eq in p.example_queries[:3]:
                lines.append(f"- \"{eq}\"")
            lines.append(f"**Universities:** {p.min_universities}-{p.max_universities}")
            lines.append("")
        return '\n'.join(lines)

    def interactive(self):
        """Simple interactive REPL for testing."""
        print(self.list_available_patterns())
        print("\nEnter queries (or 'quit' to exit, 'patterns' to list):")
        while True:
            try:
                query = input("\n> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not query:
                continue
            if query.lower() in ('quit', 'exit'):
                break
            if query.lower() == 'patterns':
                print(self.list_available_patterns())
                continue

            result = self.simulate(query)
            print(result.response)
