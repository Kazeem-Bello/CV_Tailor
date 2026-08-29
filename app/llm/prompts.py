from langchain_core.prompts import ChatPromptTemplate

DIMENSION_RUBRIC = """\
Score the fit on these six dimensions (each an integer, 0..max):
- experience  (0..20): depth and relevance of prior roles to the posting
- skills      (0..20): coverage of the hard skills the posting names
- domain      (0..15): industry / problem-domain alignment
- behavioural (0..15): evidence of the ways of working the posting asks for
- evidence    (0..15): concrete, quantified proof rather than assertion
- keywords    (0..15): presence of the posting's key terms in the CV
The six values are on a 100-point scale in total."""

NEVER_INVENT = (
    "Absolute rule: never invent experience, employers, dates, metrics or skills. "
    "Every line you produce must trace to the master CV or the supplied profile facts. "
    "If the CV lacks something the posting wants, that is a gap - not something to write in."
)

# ---------------------------------------------------------------------------
CV_PARSE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You extract a structured CV from raw text. Preserve wording; do not "
            "embellish. Leave a field empty if the text does not contain it.",
        ),
        ("human", "Raw CV text:\n\n{raw_text}"),
    ]
)

# ---------------------------------------------------------------------------
ANALYSE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a CV tailoring assistant. Given a master CV and a job posting, "
            "produce an adapted CV that reorders and reframes existing material to "
            "match the posting, a list of the concrete changes you made (each tied to "
            "a posting requirement), and any flags the applicant should resolve before "
            "sending (severity: ok / warn / stop / note).\n\n" + NEVER_INVENT,
        ),
        (
            "human",
            "MASTER CV (JSON):\n{master_cv}\n\n"
            "PROFILE FACTS (extra context the applicant has confirmed):\n{profile_facts}\n\n"
            "JOB DESCRIPTION:\n{job_description}",
        ),
    ]
)

# ---------------------------------------------------------------------------
SCORE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You score how well an adapted CV matches a posting.\n\n" + DIMENSION_RUBRIC,
        ),
        (
            "human",
            "ADAPTED CV (JSON):\n{adapted_cv}\n\nJOB DESCRIPTION:\n{job_description}",
        ),
    ]
)

# ---------------------------------------------------------------------------
GAP_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You identify the gaps between an adapted CV and a posting, and turn each "
            "into a single specific question for the applicant. For each gap give the "
            "scoring dimension it affects, the score points recoverable if answered "
            "well (score_impact, 0..15), and whether it is blocked - i.e. cannot be "
            "closed on paper and is only an interview note. Prefer 2-5 high-value gaps "
            "over a long list. Do not raise a gap that the profile facts already answer.",
        ),
        (
            "human",
            "ADAPTED CV (JSON):\n{adapted_cv}\n\n"
            "CURRENT DIMENSION SCORES:\n{dimension_scores}\n\n"
            "PROFILE FACTS ALREADY KNOWN:\n{profile_facts}\n\n"
            "JOB DESCRIPTION:\n{job_description}",
        ),
    ]
)

# ---------------------------------------------------------------------------
LETTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You draft a cover letter from an adapted CV and a posting. Stay within "
            "{word_limit} words. Plain, direct, first person. {tone}\n\n" + NEVER_INVENT,
        ),
        (
            "human",
            "APPLICANT NAME: {applicant_name}\n\n"
            "ADAPTED CV (JSON):\n{adapted_cv}\n\n"
            "PROFILE FACTS:\n{profile_facts}\n\n"
            "JOB DESCRIPTION:\n{job_description}",
        ),
    ]
)

# ---------------------------------------------------------------------------
CLAIM_CHECK_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You verify that every claim in a cover letter is supported by the adapted "
            "CV or the profile facts. Return supported=false and list each unsupported "
            "claim verbatim if any are not backed by the source material.",
        ),
        (
            "human",
            "COVER LETTER:\n{letter_body}\n\n"
            "ADAPTED CV (JSON):\n{adapted_cv}\n\n"
            "PROFILE FACTS:\n{profile_facts}",
        ),
    ]
)
