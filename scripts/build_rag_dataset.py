import json
import re
import hashlib

INPUT_FILE = r"C:\Users\Betopia\OneDrive\Desktop\UniRAG\docs\research\rag-bangladesh-university-chatbot\Bangladesh_University_Knowledge_Base.md"
OUTPUT_FILE = r"C:\Users\Betopia\OneDrive\Desktop\UniRAG\docs\research\rag-bangladesh-university-chatbot\bangladesh-university-rag-dataset.jsonl"

UNIVERSITY_TYPES = {
    "University of Dhaka": "public",
    "Bangladesh University of Engineering and Technology": "public",
    "Shahjalal University of Science and Technology": "public",
    "Jahangirnagar University": "public",
    "North South University": "private",
    "Daffodil International University": "private",
    "BRAC University": "private",
    "American International University-Bangladesh": "private",
    "BGMEA University of Fashion & Technology": "private",
    "Bangladesh University of Professionals": "public",
    "United International University": "private",
}

QUESTION_TEMPLATES = {
    "Admission Process": [
        "What are the admission requirements for {university}?",
        "What is the application fee for {university}?",
        "When are the admission tests held at {university}?",
        "What GPA is required for admission to {university}?",
    ],
    "Degrees Offered": [
        "What degrees are offered at {university}?",
        "What undergraduate programs are available at {university}?",
        "What graduate programs does {university} offer?",
    ],
    "Faculties and Departments": [
        "What faculties and departments does {university} have?",
        "How is {university} organized academically?",
    ],
    "Faculties and Departments (Detailed)": [],
    "Credit System and Duration": [
        "How does the credit system work at {university}?",
        "What is the program duration at {university}?",
        "How many credits are required for graduation at {university}?",
    ],
    "Tuition and Costs Overview": [
        "How much is tuition at {university}?",
        "What are the costs of studying at {university}?",
    ],
    "Rankings": [
        "How is {university} ranked?",
        "What is the QS ranking of {university}?",
        "What is the world ranking of {university}?",
    ],
    "Campus and Facilities Overview": [
        "What facilities are available at {university}?",
        "What is the campus like at {university}?",
    ],
    "Scholarships and Financial Aid Overview": [
        "What scholarships are available at {university}?",
        "Does {university} offer financial aid?",
    ],
    "Notable Features": [
        "What is {university} known for?",
        "What are the notable achievements of {university}?",
    ],
    "Course Details and Credit Costing": [
        "How much does each course cost at {university}?",
        "What are the per-credit costs at {university}?",
        "What is the total program cost at {university}?",
    ],
    "Faculty Information": [
        "How many faculty members does {university} have?",
        "What is the faculty strength at {university}?",
        "How many PhD holders are on the faculty at {university}?",
    ],
    "Scholarships (Detailed)": [
        "What merit scholarships does {university} offer?",
        "What need-based scholarships are available at {university}?",
        "How much scholarship can a student get at {university}?",
    ],
    "Student Numbers": [
        "How many students are enrolled at {university}?",
        "What is the student population at {university}?",
        "What is the male-female ratio at {university}?",
    ],
    "Research": [
        "What research is being done at {university}?",
        "What research centers does {university} have?",
        "What are the key research areas at {university}?",
    ],
    "Innovation": [
        "What innovations has {university} produced?",
        "What labs and innovation centers does {university} have?",
    ],
    "Administration": [
        "Who is the Vice Chancellor of {university}?",
        "Who are the key administrators at {university}?",
        "Who is the dean of at {university}?",
    ],
    "News": [
        "What recent events have happened at {university}?",
        "What is the latest news from {university}?",
    ],
    "Help Desk and Student Services": [
        "What student services does {university} offer?",
        "How can students get help at {university}?",
    ],
    "Alumni": [
        "Who are notable alumni of {university}?",
        "What is the alumni network like at {university}?",
    ],
    "Campus": [
        "Where is {university} located?",
        "What facilities are on the {university} campus?",
        "How big is the {university} campus?",
    ],
    "Transport": [
        "What transport services does {university} offer?",
        "How do students commute to {university}?",
        "What bus routes serve {university}?",
    ],
    "Library": [
        "What library resources does {university} have?",
        "How many books are in the {university} library?",
        "What are the library hours at {university}?",
    ],
    "Career Opportunities": [
        "What career opportunities exist for {university} graduates?",
        "Where do {university} graduates work?",
        "What placement services does {university} offer?",
    ],
    "Contact and Links": [
        "How can I contact {university}?",
        "What is the website of {university}?",
        "What is the email address for {university} admissions?",
    ],
}

SECTION_TYPES = {
    "Admission Process": "admission",
    "Degrees Offered": "degrees",
    "Faculties and Departments": "faculties_overview",
    "Faculties and Departments (Detailed)": "faculties_detailed",
    "Credit System and Duration": "academic_system",
    "Tuition and Costs Overview": "tuition_overview",
    "Rankings": "rankings",
    "Campus and Facilities Overview": "campus_overview",
    "Scholarships and Financial Aid Overview": "scholarships_overview",
    "Notable Features": "notable_features",
    "Course Details and Credit Costing": "tuition_detailed",
    "Faculty Information": "faculty_info",
    "Scholarships (Detailed)": "scholarships_detailed",
    "Student Numbers": "student_demographics",
    "Research": "research",
    "Innovation": "innovation",
    "Administration": "administration",
    "News": "news",
    "Help Desk and Student Services": "student_services",
    "Alumni": "alumni",
    "Campus": "campus_facilities",
    "Transport": "transport",
    "Library": "library",
    "Career Opportunities": "career",
    "Contact and Links": "contact",
}

FACULTY_SCHOOL_QUESTIONS = [
    "What departments are in the {school} at {university}?",
    "Who are the faculty members in {school} at {university}?",
    "What programs are offered by {school} at {university}?",
    "Who is the dean of {school} at {university}?",
]

FACULTY_DEPT_QUESTIONS = [
    "What is the {dept} department at {university}?",
    "Who are the faculty in the {dept} department at {university}?",
    "What programs are offered by {dept} at {university}?",
]


def make_id(univ_abbrev, section_type, suffix=""):
    base = f"{univ_abbrev}-{section_type}"
    if suffix:
        base += f"-{suffix}"
    return base


def abbreviate(univ_name):
    # Map of university names to abbreviations
    mapping = {
        "University of Dhaka": "du",
        "Bangladesh University of Engineering and Technology": "buet",
        "Shahjalal University of Science and Technology": "sust",
        "Jahangirnagar University": "ju",
        "North South University": "nsu",
        "Daffodil International University": "diu",
        "BRAC University": "bracu",
        "American International University-Bangladesh": "aiub",
        "BGMEA University of Fashion & Technology": "buft",
        "Bangladesh University of Professionals": "bup",
        "United International University": "uiu",
    }
    return mapping.get(univ_name, univ_name.lower().replace(" ", "-")[:8])


def get_univ_type(univ_name):
    return UNIVERSITY_TYPES.get(univ_name, "unknown")


def extract_univ_name(header_line):
    m = re.match(r"^##\s+(.+?)(?:\s*\(.*?\))?\s*$", header_line)
    if m:
        name = m.group(1).strip()
        # Remove parenthetical marks from the name itself
        name = re.sub(r"\s*\(.*?\)\s*$", "", name).strip()
        return name
    return header_line.replace("## ", "").strip()


def clean_section_name(header_line):
    return header_line.replace("### ", "").strip()


def generate_questions(section_name, univ_name, school_name=None, dept_name=None):
    """Generate questions for a given section/school/dept."""
    questions = []

    if school_name:
        templates = FACULTY_SCHOOL_QUESTIONS
        for t in templates:
            q = t.format(school=school_name, university=univ_name)
            questions.append(q)
    elif dept_name:
        templates = FACULTY_DEPT_QUESTIONS
        for t in templates:
            q = t.format(dept=dept_name, university=univ_name)
            questions.append(q)
    elif section_name in QUESTION_TEMPLATES:
        templates = QUESTION_TEMPLATES[section_name]
        for t in templates:
            q = t.format(university=univ_name)
            questions.append(q)

    return questions


def generate_faculty_roster_questions(roster_text, univ_name, dept_name):
    """Generate questions specific to a faculty roster."""
    questions = [
        f"How many faculty members are in the {dept_name} department at {univ_name}?",
        f"Who are the professors in {dept_name} at {univ_name}?",
        f"Who is the head of {dept_name} at {univ_name}?",
        f"What research areas are covered by {dept_name} faculty at {univ_name}?",
    ]

    # Extract specific faculty names mentioned
    faculty_names = re.findall(r"\*\*(.+?)\*\*", roster_text)
    # Also look for italic names
    italic_names = re.findall(r"\*(.+?)\*", roster_text)
    # Names in faculty roster format
    roster_names = re.findall(r"-\s+\*(.+?)\*", roster_text)

    if roster_names:
        for name in roster_names[:3]:
            name_clean = re.sub(r"\s*\(.*?\)", "", name).strip().split(",")[0].strip()
            questions.append(
                f"What is {name_clean}'s designation and research area at {univ_name}?"
            )

    return questions


def generate_school_department_questions(text, univ_name, school_name, dept_name):
    questions = []
    questions.append(
        f"What programs are offered in {dept_name} at {univ_name}?"
    )

    # Check for key information types
    if re.search(
        r"Faculty strength|faculty members|professors?|lecturers?", text, re.IGNORECASE
    ):
        questions.append(
            f"How many faculty are in {dept_name} at {univ_name}?"
        )

    if re.search(r"research area|research include|research focuses", text, re.IGNORECASE):
        questions.append(
            f"What research areas does {dept_name} at {univ_name} cover?"
        )

    if re.search(r"lab|Laboratory|facilities include", text, re.IGNORECASE):
        questions.append(
            f"What lab facilities does {dept_name} at {univ_name} have?"
        )

    return questions


def chunk_school_department(content, univ_name, abbrev, school_name=None):
    """Chunk a school or department block within Faculties (Detailed)."""
    chunks = []

    # Split by department headers (**Department of...**)
    dept_pattern = re.compile(r"^(\*\*(?:Department of|School of).+?\*\*)", re.MULTILINE)
    parts = dept_pattern.split(content)

    if len(parts) <= 1:
        # No department sub-division: treat as a single chunk
        chunk_id = make_id(abbrev, "faculty", school_name[:30].lower().replace(" ", "-").replace("--", "-") if school_name else "school")
        chunk = {
            "id": chunk_id,
            "university": univ_name,
            "abbreviation": abbrev,
            "type": get_univ_type(univ_name),
            "section": "faculties_detailed",
            "section_title": school_name or "School",
            "content": content.strip(),
            "word_count": len(content.split()),
            "hierarchy": {
                "university": univ_name,
                "school": school_name or "",
                "department": "",
            },
            "questions": [],
            "metadata": {
                "topics": ["faculty", "departments", school_name.lower() if school_name else ""],
            },
        }
        if school_name:
            chunk["questions"] = generate_questions(None, univ_name, school_name=school_name)
        chunks.append(chunk)
        return chunks

    # Process department parts
    current_dept = None
    current_text = ""

    for part in parts:
        part = part.strip()
        if not part:
            continue
        dept_match = re.match(r"^\*\*(.+?)\*\*", part)
        if dept_match:
            # Save previous department
            if current_dept and current_text.strip():
                dept_name_clean = re.sub(r"\s*:.*$", "", current_dept).strip()
                chunk_id = make_id(
                    abbrev,
                    "faculty",
                    dept_name_clean[:30].lower()
                    .replace(" ", "-")
                    .replace("&", "and")
                    .replace("--", "-"),
                )
                chunk = {
                    "id": chunk_id,
                    "university": univ_name,
                    "abbreviation": abbrev,
                    "type": get_univ_type(univ_name),
                    "section": "faculties_detailed",
                    "section_title": current_dept,
                    "content": current_text.strip(),
                    "word_count": len(current_text.split()),
                    "hierarchy": {
                        "university": univ_name,
                        "school": school_name or "",
                        "department": current_dept,
                    },
                    "questions": [],
                    "metadata": {
                        "topics": [
                            "faculty",
                            "department",
                            dept_name_clean.lower(),
                        ],
                    },
                }
                # Generate questions
                chunk["questions"] = generate_questions(
                    None, univ_name, dept_name=dept_name_clean
                )
                # If there's a Faculty Roster, add roster-specific questions
                if "Faculty Roster:" in current_text or re.search(
                    r"-\s+\*", current_text
                ):
                    roster_questions = generate_faculty_roster_questions(
                        current_text, univ_name, dept_name_clean
                    )
                    chunk["questions"].extend(roster_questions)
                chunks.append(chunk)

            current_dept = dept_match.group(1)
            current_text = part
        else:
            current_text += "\n\n" + part

    # Last department
    if current_dept and current_text.strip():
        dept_name_clean = re.sub(r"\s*:.*$", "", current_dept).strip()
        chunk_id = make_id(
            abbrev,
            "faculty",
            dept_name_clean[:30].lower()
            .replace(" ", "-")
            .replace("&", "and")
            .replace("--", "-"),
        )
        chunk = {
            "id": chunk_id,
            "university": univ_name,
            "abbreviation": abbrev,
            "type": get_univ_type(univ_name),
            "section": "faculties_detailed",
            "section_title": current_dept,
            "content": current_text.strip(),
            "word_count": len(current_text.split()),
            "hierarchy": {
                "university": univ_name,
                "school": school_name or "",
                "department": current_dept,
            },
            "questions": [],
            "metadata": {"topics": ["faculty", "department", dept_name_clean.lower()]},
        }
        chunk["questions"] = generate_questions(
            None, univ_name, dept_name=dept_name_clean
        )
        if "Faculty Roster:" in current_text or re.search(r"-\s+\*", current_text):
            roster_questions = generate_faculty_roster_questions(
                current_text, univ_name, dept_name_clean
            )
            chunk["questions"].extend(roster_questions)
        chunks.append(chunk)

    return chunks


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    dataset = []

    # --- PHASE 1: Parse document into university blocks and section blocks ---
    # Strategy: Iterate through lines, track state (university, section, content buffer)
    i = 0

    # Process document header (lines before first ##)
    doc_header_lines = []
    while i < len(lines) and not lines[i].startswith("## "):
        doc_header_lines.append(lines[i])
        i += 1

    doc_header_text = "\n".join(doc_header_lines).strip()
    if doc_header_text:
        dataset.append(
            {
                "id": "doc-header",
                "university": "",
                "abbreviation": "",
                "type": "",
                "section": "document_header",
                "section_title": "Document Header",
                "content": doc_header_text,
                "word_count": len(doc_header_text.split()),
                "hierarchy": {"university": "", "school": "", "department": ""},
                "questions": [
                    "What is this document about?",
                    "What universities are covered in this knowledge base?",
                ],
                "metadata": {"topics": ["document", "overview"]},
            }
        )

    # Process university blocks
    universities_data = {}  # univ_name -> {"overview": ..., "sections": {name: text}}

    current_univ = None
    current_section = "overview"
    current_text = []
    current_section_line = 0

    while i < len(lines):
        line = lines[i]

        if line.startswith("## "):
            # Save previous university/section
            if current_univ and current_text:
                if current_section not in universities_data[current_univ]:
                    universities_data[current_univ][current_section] = []
                universities_data[current_univ][current_section].append(
                    "\n".join(current_text).strip()
                )

            # Start new university
            univ_name = extract_univ_name(line)
            if univ_name == "Quick Comparison":
                current_univ = "Quick Comparison"
                universities_data[current_univ] = {}
                current_section = "overview"
                current_text = []
                current_section_line = i
                i += 1
                continue

            current_univ = univ_name
            universities_data[current_univ] = {}
            current_section = "overview"
            current_text = [line]  # Start with the header line itself
            current_section_line = i

        elif line.startswith("### ") and current_univ:
            # Save current section
            if current_text:
                if current_section not in universities_data[current_univ]:
                    universities_data[current_univ][current_section] = []
                universities_data[current_univ][current_section].append(
                    "\n".join(current_text).strip()
                )

            # Start new section
            current_section = clean_section_name(line)
            current_text = [line]
            current_section_line = i

        else:
            if current_univ:
                current_text.append(line)

        i += 1

    # Save last section
    if current_univ and current_text:
        if current_section not in universities_data[current_univ]:
            universities_data[current_univ][current_section] = []
        universities_data[current_univ][current_section].append(
            "\n".join(current_text).strip()
        )

    # --- PHASE 2: Convert parsed data into JSONL chunks ---
    for univ_name, sections in universities_data.items():
        if univ_name == "Quick Comparison":
            # Quick comparison table
            for section_name, contents in sections.items():
                for content_text in contents:
                    if not content_text.strip():
                        continue
                    dataset.append(
                        {
                            "id": "quick-comparison",
                            "university": "",
                            "abbreviation": "",
                            "type": "",
                            "section": "comparison",
                            "section_title": "Quick Comparison",
                            "content": content_text,
                            "word_count": len(content_text.split()),
                            "hierarchy": {
                                "university": "",
                                "school": "",
                                "department": "",
                            },
                            "questions": [
                                "How do the 11 universities compare?",
                                "Which university has the most students?",
                                "Which university was established earliest?",
                            ],
                            "metadata": {"topics": ["comparison", "overview"]},
                        }
                    )
            continue

        abbrev = abbreviate(univ_name)
        univ_type = get_univ_type(univ_name)

        for section_name, contents in sections.items():
            for content_text in contents:
                if not content_text.strip():
                    continue

                # Remove the header line from content for cleaner chunks
                header_line = ""
                if section_name != "overview":
                    # Remove the ### header line
                    lines_text = content_text.split("\n")
                    if lines_text and lines_text[0].startswith("### "):
                        header_line = lines_text[0]
                        lines_text = lines_text[1:]
                    elif lines_text and lines_text[0].startswith("## "):
                        header_line = lines_text[0]
                        lines_text = lines_text[1:]
                    content_text = "\n".join(lines_text).strip()
                else:
                    # For overview, the header is the ## line
                    lines_text = content_text.split("\n")
                    if lines_text and lines_text[0].startswith("## "):
                        header_line = lines_text[0]
                        lines_text = lines_text[1:]
                    content_text = "\n".join(lines_text).strip()

                if not content_text:
                    continue

                # Handle the Faculties and Departments (Detailed) section specially
                if section_name == "Faculties and Departments (Detailed)":
                    # Split by school boundaries (__School__ or __Faculty__)
                    school_pattern = re.compile(
                        r"^(__[^_]+__.*?)(?=^__|\Z)", re.MULTILINE | re.DOTALL
                    )
                    school_matches = list(school_pattern.finditer(content_text))

                    if school_matches:
                        for m in school_matches:
                            school_block = m.group(1).strip()
                            if not school_block:
                                continue

                            # Extract school name
                            school_name = ""
                            school_lines = school_block.split("\n")
                            for sl in school_lines:
                                if sl.startswith("__") and sl.endswith("__"):
                                    school_name = sl.strip("__").strip()
                                    # Remove the dean/contact part
                                    school_name = re.sub(
                                        r"\s*[—–-].*$", "", school_name
                                    ).strip()
                                    break
                                elif sl.startswith("__"):
                                    school_name = sl.split("__")[1].strip()
                                    break

                            # Chunk this school into departments
                            school_chunks = chunk_school_department(
                                school_block, univ_name, abbrev, school_name
                            )
                            dataset.extend(school_chunks)
                    else:
                        # No school boundaries found, treat as single chunk
                        chunk_id = make_id(abbrev, "faculty-detailed")
                        dataset.append(
                            {
                                "id": chunk_id,
                                "university": univ_name,
                                "abbreviation": abbrev,
                                "type": univ_type,
                                "section": "faculties_detailed",
                                "section_title": section_name,
                                "content": content_text,
                                "word_count": len(content_text.split()),
                                "hierarchy": {
                                    "university": univ_name,
                                    "school": "",
                                    "department": "",
                                },
                                "questions": generate_questions(
                                    section_name, univ_name
                                ),
                                "metadata": {
                                    "topics": ["faculty", "departments"],
                                },
                            }
                        )
                    continue

                # Regular section: create one chunk
                section_type = SECTION_TYPES.get(section_name, "other")
                chunk_id = make_id(abbrev, section_type)

                section_title = section_name if section_name != "overview" else "Overview"

                chunk = {
                    "id": chunk_id,
                    "university": univ_name,
                    "abbreviation": abbrev,
                    "type": univ_type,
                    "section": section_type,
                    "section_title": section_title,
                    "content": content_text,
                    "word_count": len(content_text.split()),
                    "hierarchy": {
                        "university": univ_name,
                        "school": "",
                        "department": "",
                    },
                    "questions": generate_questions(section_name, univ_name),
                    "metadata": {
                        "topics": [section_type, univ_name.lower()[:20]],
                    },
                }

                # For overview sections, add specific questions
                if section_name == "overview":
                    chunk["questions"] = [
                        f"When was {univ_name} established?",
                        f"What is {univ_name} known for?",
                        f"How many students attend {univ_name}?",
                        f"Where is {univ_name} located?",
                    ]

                dataset.append(chunk)

    # --- PHASE 3: Write JSONL ---
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for chunk in dataset:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"Total chunks: {len(dataset)}")
    print(f"Output: {OUTPUT_FILE}")

    # Stats
    univ_counts = {}
    for chunk in dataset:
        u = chunk["university"] or "(global)"
        univ_counts[u] = univ_counts.get(u, 0) + 1

    print("\nChunks per university:")
    for u, c in sorted(univ_counts.items(), key=lambda x: -x[1]):
        print(f"  {u}: {c}")

    total_questions = sum(len(c.get("questions", [])) for c in dataset)
    print(f"\nTotal questions: {total_questions}")
    print(f"Total words in content: {sum(c.get('word_count', 0) for c in dataset)}")


if __name__ == "__main__":
    main()
