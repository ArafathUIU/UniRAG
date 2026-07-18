from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PatternDefinition:
    name: str
    label: str
    description: str
    example_queries: List[str]
    required_sections: List[str]
    min_universities: int
    max_universities: int


@dataclass
class AnalyticsConfig:
    patterns: List[PatternDefinition] = field(default_factory=lambda: _default_patterns())

    @classmethod
    def default(cls):
        return cls(patterns=_default_patterns())

    def get_pattern(self, name: str) -> Optional[PatternDefinition]:
        for p in self.patterns:
            if p.name == name:
                return p
        return None


def _default_patterns() -> List[PatternDefinition]:
    return [
        PatternDefinition(
            name="direct_comparison",
            label="Direct Comparison",
            description="Compare specific aspects between two or more universities side-by-side",
            example_queries=[
                "Compare CSE programs between DU and BUET",
                "Compare tuition fees at NSU and BRACU",
                "How does AIUB's engineering program differ from BUET's?",
                "Compare campus facilities at JU and SUST",
                "Difference between BBA programs at DU and NSU",
            ],
            required_sections=["basic_info", "degrees_offered", "tuition_and_costs_overview",
                              "course_details_and_credit_costing", "faculties_and_departments",
                              "faculty_information", "campus_and_facilities_overview",
                              "rankings", "scholarships_and_financial_aid_overview",
                              "career", "research"],
            min_universities=2,
            max_universities=4,
        ),
        PatternDefinition(
            name="best_for_evaluation",
            label="Best-for Evaluation",
            description="Determine which university is best suited for a specific academic interest, research area, or career goal",
            example_queries=[
                "Which university is better for AI research?",
                "Best university for studying computer science in Bangladesh",
                "Where should I study fashion design?",
                "Which university has the strongest engineering program?",
                "Best place for pharmaceutical sciences",
                "Which university is best for a career in finance?",
            ],
            required_sections=["research", "innovation", "notable_features",
                              "faculties_and_departments", "faculty_information",
                              "rankings", "career", "alumni", "degrees_offered",
                              "tuition_and_costs_overview"],
            min_universities=1,
            max_universities=11,
        ),
        PatternDefinition(
            name="cost_benefit_analysis",
            label="Cost-Benefit Analysis",
            description="Analyze tuition costs, scholarship opportunities, and outcomes to determine value proposition",
            example_queries=[
                "Analyze the cost-benefit of studying at BRACU vs NSU",
                "Is DU worth it compared to private universities?",
                "Compare ROI of engineering degrees across universities",
                "Which private university gives the best value for money?",
                "Cost-benefit analysis of studying at BUFT vs other fashion programs",
            ],
            required_sections=["tuition_and_costs_overview", "course_details_and_credit_costing",
                              "scholarships_and_financial_aid_overview", "scholarships",
                              "career", "rankings", "notable_features", "alumni",
                              "student_numbers"],
            min_universities=2,
            max_universities=5,
        ),
        PatternDefinition(
            name="university_ranking",
            label="University Ranking",
            description="Rank universities on a specific dimension such as research output, faculty quality, or facilities",
            example_queries=[
                "Which university has the strongest research culture?",
                "Rank universities by faculty quality",
                "Which university has the best campus facilities?",
                "Top universities in Bangladesh for research output",
                "Rank private universities by student satisfaction",
            ],
            required_sections=["rankings", "research", "campus_and_facilities_overview",
                              "faculty_information", "student_numbers", "notable_features",
                              "innovation", "alumni"],
            min_universities=3,
            max_universities=11,
        ),
        PatternDefinition(
            name="constraint_suggestion",
            label="Constraint-Based Suggestion",
            description="Suggest universities based on user constraints like budget, preferred major, location, and other preferences",
            example_queries=[
                "Suggest universities based on budget and preferred major",
                "I have a budget of 10 lakh taka, where can I study CSE?",
                "Which universities offer good scholarships for merit students?",
                "I want to study in Dhaka with low tuition fees",
                "Suggest public universities for economics",
            ],
            required_sections=["tuition_and_costs_overview", "scholarships",
                              "degrees_offered", "course_details_and_credit_costing",
                              "admission_process", "rankings", "campus_and_facilities_overview",
                              "transport", "contact_and_links"],
            min_universities=1,
            max_universities=11,
        ),
        PatternDefinition(
            name="cross_summarization",
            label="Cross-Entity Summarization",
            description="Summarize a specific topic or requirement across all or selected universities",
            example_queries=[
                "Summarize admission requirements across universities",
                "What are the common scholarship opportunities across all universities?",
                "Give me an overview of tuition costs at all 11 universities",
                "Compare admission deadlines across universities",
                "What are the different grading systems used?",
            ],
            required_sections=["admission_process", "scholarships_and_financial_aid_overview",
                              "tuition_and_costs_overview", "credit_system_and_duration",
                              "degrees_offered"],
            min_universities=3,
            max_universities=11,
        ),
        PatternDefinition(
            name="admission_analysis",
            label="Admission Analysis",
            description="Analyze admission difficulty, requirements, and probability",
            example_queries=[
                "How hard is it to get into DU compared to BUET?",
                "What GPA do I need for admission to NSU?",
                "Analyze admission competitiveness across public universities",
                "Which university has the easiest admission process?",
                "Compare admission requirements for engineering programs",
            ],
            required_sections=["admission_process", "degrees_offered",
                              "student_numbers", "rankings", "tuition_and_costs_overview"],
            min_universities=1,
            max_universities=5,
        ),
        PatternDefinition(
            name="program_difference",
            label="Program Difference Explanation",
            description="Explain conceptual and curricular differences between degree programs",
            example_queries=[
                "Explain differences between BBA and BBS programs",
                "What is the difference between CSE and EEE?",
                "How does a BA in English differ from an MA in English?",
                "Compare BSc and BEng degrees in Bangladesh",
                "What is the difference between a semester and trimester system?",
            ],
            required_sections=["degrees_offered", "credit_system_and_duration",
                              "course_details_and_credit_costing", "faculties_and_departments",
                              "career"],
            min_universities=1,
            max_universities=4,
        ),
        PatternDefinition(
            name="roi_analysis",
            label="ROI Analysis",
            description="Analyze return on investment by comparing total cost against career outcomes",
            example_queries=[
                "Which university gives the best return on investment for CSE?",
                "Is it worth paying more for NSU over a public university?",
                "Compare starting salaries vs tuition costs across universities",
                "Long-term value of studying at BUET vs a private engineering program",
            ],
            required_sections=["tuition_and_costs_overview", "course_details_and_credit_costing",
                              "scholarships", "career", "alumni", "rankings",
                              "notable_features"],
            min_universities=2,
            max_universities=5,
        ),
        PatternDefinition(
            name="strength_weakness",
            label="Strengths and Weaknesses",
            description="Analyze the pros and cons of specific universities or programs",
            example_queries=[
                "What are the pros and cons of studying at DU?",
                "Strengths and weaknesses of BRAC University",
                "What are the advantages of studying at a public vs private university?",
                "Compare the pros and cons of SUST and JU",
            ],
            required_sections=["notable_features", "rankings", "campus_and_facilities_overview",
                              "tuition_and_costs_overview", "research", "news",
                              "help_desk", "administration"],
            min_universities=1,
            max_universities=3,
        ),
        PatternDefinition(
            name="research_culture",
            label="Research Culture Analysis",
            description="Deep analysis of research environment, output, and opportunities",
            example_queries=[
                "Which university has the strongest research culture?",
                "Compare research output of DU and BUET",
                "Where can I do the best PhD in Bangladesh?",
                "Which universities have the best research labs and facilities?",
                "Analyze research strengths across all universities",
            ],
            required_sections=["research", "innovation", "faculty_information",
                              "rankings", "notable_features", "alumni",
                              "student_numbers", "administration"],
            min_universities=1,
            max_universities=11,
        ),
        PatternDefinition(
            name="faculty_analysis",
            label="Faculty Analysis",
            description="Compare faculty strength, qualifications, and expertise across universities",
            example_queries=[
                "Which university has the best faculty in computer science?",
                "Compare faculty qualifications at DU and BUET",
                "How many PhD holders does each university have?",
                "Which university has the most research-active faculty?",
                "Compare student-to-faculty ratios across universities",
            ],
            required_sections=["faculty_information", "faculties_and_departments",
                              "student_numbers", "research", "innovation",
                              "rankings"],
            min_universities=1,
            max_universities=11,
        ),
        PatternDefinition(
            name="student_life_analysis",
            label="Student Life Analysis",
            description="Compare campus life, clubs, housing, and extracurricular opportunities",
            example_queries=[
                "Which university has the best campus life?",
                "Compare student clubs and activities across universities",
                "Which universities have residential halls?",
                "Best university for extracurricular activities",
                "Compare campus locations and accessibility",
            ],
            required_sections=["campus_and_facilities_overview", "campus",
                              "transport", "library", "news", "help_desk",
                              "notable_features"],
            min_universities=1,
            max_universities=11,
        ),
    ]
