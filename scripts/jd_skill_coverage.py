#!/usr/bin/env python3
"""
Deterministic Tiered ATS JD Skill Extractor & Coverage Verifier for ats-resume-tailor.

Classifies technical skills from a Job Description into two tiers:
  - Tier 1 (Core / Prominent / Must-Have):
      Skills in the Job Title, in Required / Must-Have / Minimum / Priority Qualifications,
      or mentioned >= 2 times in the core JD body (outside Preferred / Bonus sections).
      -> HARD GATE A: 100% of Tier-1 skills MUST appear specifically inside the resume's
         `Technical Skills` section (front-loaded for ATS & recruiter scans).
  - Tier 2 (Secondary / Preferred / Nice-to-Have):
      Skills appearing only in Preferred / Good-to-Have / Bonus sections or mentioned once
      as supporting ecosystem tools.
      -> HARD GATE B: Overall JD skill coverage across (Tier 1 + Tier 2) MUST be >= 80.0%
         (configurable via `min_coverage_pct`), prioritizing prominent skills first.

Also outputs `bridged_ramp_up_skills` (split by Tier 1 vs Tier 2 priority) so the candidate
gets a prioritized 1-Week Interview Prep Plan for any newly added learnable skills.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Iterable

SKILL_TAXONOMY: list[tuple[str, str]] = [
    # Programming Languages
    ("Java", r"\bJava(?:\s*(?:8|11|17|21))?\b(?!\s*Script)"),
    ("Python", r"\bPython(?:\s*3(?:\.\d+)?)?\b"),
    ("JavaScript", r"\bJavaScript(?:\s*\(ES6\+\)|\s*ES6\+)?\b|\bECMAScript\b"),
    ("TypeScript", r"\bTypeScript\b"),
    ("SQL", r"\bSQL\b(?!\s*Server|\s*ite)"),
    ("Go", r"\bGolang\b|\bGo\s+programming\b|\bGo\s+language\b|\bin\s+Go\b"),
    ("C", r"\bC\s*/\s*C\+\+|\bEmbedded\s+C\b|(?-i:\bC\b)(?:\s*,\s*C\+\+|\s+programming|\s+language|\s+and\s+C\+\+)"),
    ("C++", r"\bC\+\+(?:11|14|17|20|23)?(?![A-Za-z0-9_+])"),
    ("C#", r"\bC#(?![A-Za-z0-9_+#])|\bC-Sharp\b"),
    ("Rust", r"(?-i:\bRust\b)|\bRust\s+(?:programming|language|crates?|Tokio)\b"),
    ("Kotlin", r"\bKotlin\b"),
    ("Scala", r"\bScala\b"),
    ("Ruby", r"\bRuby\b(?!\s+on\s+Rails)"),
    ("PHP", r"\bPHP\b"),
    ("Swift", r"(?-i:\bSwift\b)(?!\s+(?:action|resolution|response|pace|delivery|transition))|\bSwiftUI\b"),
    ("Dart", r"(?-i:\bDart\b)|\bDart\s*/\s*Flutter\b"),
    ("Bash / Shell", r"\bBash\b|\bShell\s+[Ss]cript(?:ing|s)?\b|\bUnix\s+shell\b|\bLinux\s+shell\b"),
    ("Groovy", r"\bGroovy\b"),
    ("HTML5", r"\bHTML5?\b|\bCascading\s+Style\s+Sheets?\b"),
    ("CSS3", r"\bCSS3?\b"),

    # Backend & API Frameworks
    ("Spring Boot", r"\bSpring\s*Boot\b|\bspringboot\b"),
    ("Spring Framework", r"\bSpring\s+(?:Framework|MVC|Security|Cloud|Data)\b"),
    ("Hibernate / JPA", r"\bHibernate\b|\bJPA\b|\bSpring\s+Data\s+JPA\b"),
    ("Node.js", r"\bNode\.?js\b"),
    ("Express.js", r"\bExpress\.?js\b"),
    ("FastAPI", r"\bFastAPI\b"),
    ("Django", r"\bDjango\b"),
    ("Flask", r"\bFlask\b"),
    (".NET", r"\bASP\.NET\b|(?<![A-Za-z0-9_])\.NET(?:\s*(?:Core|Framework|\d+))?\b"),
    ("Ruby on Rails", r"\bRuby\s+on\s+Rails\b|\bRails\b"),
    ("REST APIs", r"\bRESTful\b|\bREST\s+(?:APIs?|Web\s+Services?|Services?|Endpoints?|Integrations?|Architecture|Clients?)\b|(?-i:\bREST\b)"),
    ("GraphQL", r"\bGraphQL\b"),
    ("gRPC", r"\bgRPC\b|\bProtocol\s+Buffers\b|\bProtobuf\b"),
    ("WebSockets", r"\bWebSockets?\b"),
    ("Microservices", r"\bMicro-?services?\b"),
    ("OpenAPI / Swagger", r"\bOpenAPI\b|\bSwagger\b"),
    ("JSON", r"\bJSON\b"),
    ("YAML", r"\bYAML\b"),

    # Frontend & Mobile
    ("React", r"\bReact(?:\.?js|\s+JS)?\b(?!\s*Native|\s*Flow)"),
    ("React Native", r"\bReact\s+Native\b"),
    ("Next.js", r"\bNext\.?js\b"),
    ("Redux", r"\bRedux(?:\s+Toolkit)?\b"),
    ("Angular", r"\bAngular(?:JS)?\b"),
    ("Vue.js", r"\bVue(?:\.?js)?\b"),
    ("Svelte", r"\bSvelte\b"),
    ("Tailwind CSS", r"\bTailwind(?:\s*CSS)?\b"),
    ("Vite", r"\bVite\b"),
    ("Webpack", r"\bWebpack\b"),
    ("Flutter", r"\bFlutter\b"),

    # Databases, Caching & Data Platforms
    ("PostgreSQL", r"\bPostgreSQL\b|\bPostgres\b"),
    ("MySQL", r"\bMySQL\b|\bMy\s+SQL\b"),
    ("SQLite", r"\bSQLite\b"),
    ("Oracle DB", r"\bOracle\s+(?:Database|DB|SQL|PL/SQL)\b|\bPL/SQL\b"),
    ("SQL Server", r"\bSQL\s+Server\b|\bMSSQL\b|\bT-SQL\b"),
    ("NoSQL", r"\bNoSQL\b|\bnon-relational\s+databases?\b"),
    ("MongoDB", r"\bMongoDB\b"),
    ("Redis", r"\bRedis\b"),
    ("DynamoDB", r"\bDynamoDB\b"),
    ("Cassandra", r"\bCassandra\b"),
    ("Elasticsearch", r"\bElastic\s*search\b|\bOpenSearch\b|\bELK\b"),
    ("Snowflake", r"\bSnowflake\b"),
    ("Databricks", r"\bDatabricks\b"),
    ("BigQuery", r"\bBigQuery\b"),
    ("Apache Spark", r"\bApache\s+Spark\b|\bPySpark\b|(?-i:\bSpark\b)(?!\s+(?:curiosity|innovation|ideas|creativity|interest|conversations?))"),
    ("Metabase", r"\bMetabase\b"),
    ("Tableau / Power BI", r"\bTableau\b|\bPower\s*BI\b"),

    # Messaging, Streaming & Event-Driven
    ("Apache Kafka", r"\b(?:Apache\s+)?Kafka\b"),
    ("RabbitMQ", r"\bRabbitMQ\b|\bActiveMQ\b"),
    ("AWS SQS / SNS", r"\bSQS\b|\bSNS\b"),

    # Cloud, Containers, CI/CD & DevOps
    ("AWS", r"\bAWS\b|\bAmazon\s+Web\s+Services\b"),
    ("Azure", r"\bMicrosoft\s+Azure\b|\bAzure\b"),
    ("GCP", r"\bGCP\b|\bGoogle\s+Cloud(?:\s+Platform)?\b"),
    ("Docker", r"\bDocker(?:\s+Compose)?\b|\bContainerization\b|\bContainers?\b"),
    ("Kubernetes", r"\bKubernetes\b|\bK8s\b|\bEKS\b|\bGKE\b|\bAKS\b"),
    ("Terraform", r"\bTerraform\b|\bInfrastructure\s+as\s+Code\b|\bIaC\b"),
    ("Ansible", r"\bAnsible\b"),
    ("Helm", r"\bHelm\s+[Cc]harts?\b|(?-i:\bHelm\b)(?!\s+of\b)"),
    ("Jenkins", r"\bJenkins\b"),
    ("GitHub Actions", r"\bGitHub\s+Actions\b"),
    ("GitLab CI", r"\bGitLab\s+CI(?:/CD)?\b"),
    ("ArgoCD", r"\bArgo\s*CD\b"),
    ("CI/CD", r"\bCI\s*/\s*CD\b|\bContinuous\s+Integration\b|\bContinuous\s+Delivery\b|\bContinuous\s+Deployment\b"),
    ("Linux", r"\bLinux\b|\bUnix\b"),
    ("Git", r"\bGit\b|\bGitHub\b|\bVersion\s+Control\b"),
    ("Prometheus", r"\bPrometheus\b"),
    ("Grafana", r"\bGrafana\b"),
    ("Splunk / Datadog", r"\bSplunk\b|\bDatadog\b|\bNew\s*Relic\b"),
    ("OpenTelemetry", r"\bOpenTelemetry\b"),
    ("Observability / Logging", r"\bObservability\b|\bMonitoring\b"),

    # AI, GenAI, LLMs & ML
    ("Generative AI / LLMs", r"\bGenerative\s+AI\b|\bGenAI\b|\bLLMs?\b|\bLarge\s+Language\s+Models?\b"),
    ("AI Agents", r"\bAI\s+[Aa]gents?\b|\bAgentic\b|\bAgent\s+[Ww]orkflows?\b"),
    ("Prompt Engineering", r"\bPrompt\s+Engineering\b|\bContext\s+Engineering\b"),
    ("RAG", r"\bRAG\b|\bRetrieval[- ]Augmented\s+Generation\b"),
    ("LangChain / LangGraph", r"\bLangChain\b|\bLangGraph\b"),
    ("Vector Databases / FAISS", r"\bFAISS\b|\bPinecone\b|\bWeaviate\b|\bChromaDB\b|\bMilvus\b|\bpgvector\b|\bVector\s+Database\b"),
    ("MCP", r"\bMCP\b|\bModel\s+Context\s+Protocol\b"),
    ("PyTorch", r"\bPyTorch\b"),
    ("TensorFlow", r"\bTensorFlow\b"),
    ("scikit-learn", r"\bscikit-learn\b|\bsklearn\b"),
    ("pandas / NumPy", r"\bpandas\b|\bNumPy\b"),
    ("AI Coding Assistants", r"\bClaude\s+Code\b|\bGitHub\s+Copilot\b|\bCopilot\b|\bCursor\b|\bCodex\b"),

    # Testing & Quality
    ("JUnit", r"\bJUnit\b"),
    ("Mockito", r"\bMockito\b"),
    ("Playwright", r"\bPlaywright\b"),
    ("Selenium / Cypress", r"\bSelenium\b|\bCypress\b"),
    ("pytest", r"\bpytest\b"),
    ("Jest / Vitest", r"\bJest\b|\bVitest\b|\bMocha\b"),
    ("Unit / Integration Testing", r"\bUnit\s+[Tt]est(?:ing|s)?\b|\bIntegration\s+[Tt]est(?:ing|s)?\b"),
    ("TDD", r"\bTDD\b|\bTest[- ]Driven\s+Development\b"),

    # Security, Auth & Core CS / Methodologies
    ("OAuth 2.0 / JWT", r"\bOAuth\s*2?(?:\.0)?\b|\bJWT\b|\bOIDC\b|\bSAML\b"),
    ("Data Structures & Algorithms", r"\bData\s+Structures?\b|\bAlgorithms?\b|\bDSA\b"),
    ("OOP & Design Patterns", r"\bObject[- ]Oriented\b|\bOOP\b|\bDesign\s+Patterns?\b|\bSOLID\b"),
    ("Distributed Systems", r"\bDistributed\s+Systems?\b|\bDistributed\s+Computing\b"),
    ("Operating Systems", r"\bOperating\s+Systems\b|\bOS\s+(?:internals|fundamentals|concepts|architecture|kernels?)\b"),
    ("Computer Networks", r"\bComputer\s+Networks?\b|\bNetwork\s+Fundamentals\b|\bTCP/IP\b"),
    ("Concurrency / Multithreading", r"\bMulti-?thread(?:ing|ed)\b|\bConcurrency\b|\bConcurrent\s+Programming\b|\bOptimistic\s+Locking\b"),
    ("Agile / Scrum / SDLC", r"\bAgile\b|\bScrum\b|\bSDLC\b"),
]

COMPILED_TAXONOMY: list[tuple[str, re.Pattern[str]]] = [
    (name, re.compile(pat, re.I)) for name, pat in SKILL_TAXONOMY
]

FOOTER_SPLIT_RE = re.compile(
    r"(?:Equal\s+Opportunity\s+Employer|is\s+proud\s+to\s+be\s+an\s+equal\s+opportunity|"
    r"Applicant\s+and\s+Candidate\s+Privacy\s+Policy|Recruitment\s+Fraud\s+Alert)",
    re.I,
)

PREFERRED_SECTION_SPLIT_RE = re.compile(
    r"\b(?:Preferred\s+Qualifications?|Preferred\s+Skills?|Preferred\s+Experience|"
    r"Good[- ]to[- ][Hh]ave(?:\s+[Ss]kills?)?|Nice[- ]to[- ][Hh]ave(?:\s+[Ss]kills?)?|"
    r"Bonus\s+Skills?|Bonus\s+Qualifications?|Ways\s+to\s+stand\s+out|"
    r"It\s+would\s+be\s+great\s+if\s+you|Other\s+Skills|Desirable\s+Skills?)\s*[:\n]",
    re.I,
)

MUST_HAVE_SECTION_RE = re.compile(
    r"\b(?:Minimum\s+Qualifications?|Must[- ][Hh]ave(?:\s+[Ss]kills?)?|Required\s+Skills?|"
    r"Basic\s+Qualifications?|Key\s+Qualifications?|Priority\s+Skills?|"
    r"Skills\s+and\s+Experience\s+We\s+Are\s+Looking\s+For|What\s+we\s+need\s+to\s+see)\s*[:\n](.{0,2600})",
    re.I | re.S,
)


def clean_jd_for_skills(jd_text: str) -> str:
    if not jd_text:
        return ""
    # Only trim EEO/privacy footer if the match occurs in the trailing 30% of the JD;
    # some companies place an EEO sentence near the top "About Us" intro BEFORE technical qualifications!
    cutoff_floor = int(len(jd_text) * 0.70)
    for m in FOOTER_SPLIT_RE.finditer(jd_text):
        if m.start() >= cutoff_floor:
            return jd_text[: m.start()]
    return jd_text


def extract_taxonomy_skills(text: str) -> list[str]:
    return [name for name, rx in COMPILED_TAXONOMY if rx.search(text)]


def count_skill_mentions(skill_label: str, text: str) -> int:
    for name, rx in COMPILED_TAXONOMY:
        if name.lower() == skill_label.lower():
            return len(rx.findall(text))
    return len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(skill_label)}(?![A-Za-z0-9])", text, re.I))


def _strip_policy_blockquotes(md_text: str) -> str:
    """Strip `> ...` policy callout blocks from candidate_profile.md so policy examples aren't mistaken for baseline skills."""
    return "\n".join(ln for ln in md_text.splitlines() if not ln.lstrip().startswith(">"))


def extract_technical_skills_section_text(spec_or_pdf: dict | str) -> str:
    """Extract ONLY the Technical Skills section text so Tier-1 presence in Technical Skills is verified strictly."""
    if isinstance(spec_or_pdf, dict):
        return "\n".join(
            f"{sk.get('category', '')}: {sk.get('items', '')}" for sk in spec_or_pdf.get("skills", [])
        )
    txt = str(spec_or_pdf)
    m = re.search(
        r"Technical\s+Skills\s*\n(.+?)(?:\n\s*(?:Education|Certifications|Experience|Projects)\b|\Z)",
        txt,
        re.I | re.S,
    )
    return m.group(1) if m else txt


def skill_matches_text(skill_label: str, target_text: str) -> bool:
    for name, rx in COMPILED_TAXONOMY:
        if name.lower() == skill_label.strip().lower():
            return bool(rx.search(target_text))
    alts = [a.strip() for a in re.split(r"\s*/\s*|\s+or\s+", skill_label) if a.strip()]
    for alt in alts:
        for name, rx in COMPILED_TAXONOMY:
            if name.lower() == alt.lower() and rx.search(target_text):
                return True
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(alt)}(?![A-Za-z0-9])", target_text, re.I):
            return True
    return False


def _collapse_competing_alternatives(jd_text: str, detected: list[str]) -> list[str]:
    """Collapse explicit '(e.g. Angular, React, or Vue)' OR-lists so matching the chosen framework counts cleanly."""
    choice_families = [
        (
            r"(?:e\.g\.?,?|such\s+as|like|including)?\s*(?:React|Angular|Vue)[^.\n]{0,45}\b(?:or|and/or|/)\b[^.\n]{0,35}(?:React|Angular|Vue|Svelte)",
            {"React", "Angular", "Vue.js", "Svelte"},
        ),
        (
            r"\b(?:AWS|Amazon\s+Web\s+Services|GCP|Google\s+Cloud|Azure)[^.\n]{0,45}\b(?:or|and/or|/)\b[^.\n]{0,35}(?:AWS|GCP|Google\s+Cloud|Azure)",
            {"AWS", "Azure", "GCP"},
        ),
        (
            r"(?:e\.g\.?,?|such\s+as|like|one\s+or\s+more[^:\n]{0,30}:?)\s*(?:Java|Python|C\+\+|Go|Golang|Ruby|Scala|Kotlin|C#|Node\.?js)[^.\n]{0,55}\b(?:or|/)\b[^.\n]{0,35}(?:Java|Python|C\+\+|Go|Golang|Ruby|Scala|Kotlin|C#|Node\.?js)",
            {"Java", "Python", "C++", "Go", "Ruby", "Scala", "Kotlin", "C#", "Node.js"},
        ),
        (
            r"\b(?:TensorFlow|PyTorch|scikit-learn|Keras)[^.\n]{0,45}\b(?:or|/)\b[^.\n]{0,35}(?:TensorFlow|PyTorch|scikit-learn|Keras)",
            {"TensorFlow", "PyTorch", "scikit-learn"},
        ),
        (
            r"\b(?:Jenkins|GitHub\s+Actions|GitLab\s+CI|CircleCI|Bamboo|Azure\s+DevOps)[^.\n]{0,55}\b(?:or|e\.g\.|/)\b[^.\n]{0,45}(?:Jenkins|GitHub\s+Actions|GitLab\s+CI|CircleCI|Bamboo)",
            {"Jenkins", "GitHub Actions", "GitLab CI"},
        ),
        (
            r"\b(?:Jest|Mocha|Vitest|Playwright|Cypress|Selenium|JUnit)[^.\n]{0,50}\b(?:or|such\s+as|/)\b[^.\n]{0,40}(?:Jest|Mocha|Vitest|Playwright|Cypress|Selenium|JUnit)",
            {"Jest / Vitest", "Selenium / Cypress", "Playwright", "JUnit"},
        ),
    ]
    remaining = list(detected)
    collapsed: list[str] = []
    for pat, fam in choice_families:
        present = [s for s in remaining if s in fam]
        if len(present) >= 2 and re.search(pat, jd_text, re.I):
            remaining = [s for s in remaining if s not in fam]
            collapsed.append(" / ".join(present))
    return remaining + collapsed


def classify_tiered_jd_skills(
    jd_text: str,
    role_title: str = "",
    explicit_tier1: Iterable[str] | None = None,
    explicit_tier2: Iterable[str] | None = None,
) -> tuple[list[str], list[str]]:
    """
    Split JD skills into:
      - tier1_skills (prominent / must-have / title / repeated >=2x in core JD)
      - tier2_skills (preferred / nice-to-have / single-mention secondary tools)
    """
    if explicit_tier1 is not None or explicit_tier2 is not None:
        t1 = []
        seen = set()
        for s in (explicit_tier1 or []):
            sc = str(s).strip()
            if sc and sc.lower() not in seen:
                seen.add(sc.lower())
                t1.append(sc)
        t2 = []
        for s in (explicit_tier2 or []):
            sc = str(s).strip()
            if sc and sc.lower() not in seen:
                seen.add(sc.lower())
                t2.append(sc)
        return t1, t2

    cleaned = clean_jd_for_skills(jd_text)
    split_parts = PREFERRED_SECTION_SPLIT_RE.split(cleaned, maxsplit=1)
    core_jd = split_parts[0]

    must_have_blobs = [m.group(1) for m in MUST_HAVE_SECTION_RE.finditer(core_jd)]
    must_have_zone = "\n".join([role_title] + must_have_blobs)

    all_detected = _collapse_competing_alternatives(cleaned, extract_taxonomy_skills(cleaned))
    t1_list: list[str] = []
    t2_list: list[str] = []

    for sk in all_detected:
        # Check if skill (or any member of an OR-group) is in title / must-have block or >=2x in core_jd
        alts = [a.strip() for a in sk.split(" / ")]
        in_must_have = any(skill_matches_text(a, must_have_zone) for a in alts)
        core_mentions = sum(count_skill_mentions(a, core_jd) for a in alts)
        if in_must_have or core_mentions >= 2:
            t1_list.append(sk)
        else:
            t2_list.append(sk)

    # Boilerplate JD Domain Inference:
    # Many enterprise ATS templates (e.g., Qualcomm Associate Engineer, Honeywell Advanced SWE,
    # Salesforce AMTS, Amazon SDE-I) omit explicit tool lists in generic HR prose (yielding <=3 tokens
    # and a misleading '1/1 = 100%' or '2/2 = 100%' pass). Infer mandatory domain-archetype Tier-1 skills!
    if len(t1_list) + len(t2_list) <= 3:
        archetype_context = f"{role_title}\n{cleaned}"
        inferred_t1: list[str] = []
        if re.search(
            r"\b(?:embedded\s+(?:and\s+cloud\s+edge\s+)?software|system-level\s+software|Compute\s+WoS\s+Platform|"
            r"firmware|hardware,\s*architecture|device\s+drivers?|kernel|Qualcomm|Arm\b|silicon|SoC)\b",
            archetype_context,
            re.I,
        ):
            inferred_t1 = ["C", "C++", "Python", "Linux", "Operating Systems", "Data Structures & Algorithms"]
        elif re.search(
            r"\b(?:AI\s+Engineer|Machine\s+Learning|Generative\s+AI|GenAI|LLM|Prompt\s+Engineering|AI\s+Developer|Data\s+Scientist)\b",
            archetype_context,
            re.I,
        ):
            inferred_t1 = ["Python", "SQL", "Generative AI / LLMs", "Prompt Engineering", "REST APIs", "Git"]
        elif re.search(r"\b(?:Front[- ]?End|UI\s+Engineer|Web\s+Developer)\b", role_title, re.I):
            inferred_t1 = ["JavaScript", "TypeScript", "React", "HTML5", "CSS3", "REST APIs", "Git"]
        elif re.search(r"\b(?:Full[- ]?Stack)\b", archetype_context, re.I):
            inferred_t1 = [
                "Java / Python / Node.js",
                "JavaScript",
                "React",
                "REST APIs",
                "SQL",
                "Unit / Integration Testing",
                "Git",
            ]
        else:
            inferred_t1 = [
                "Java / Python / C++",
                "Data Structures & Algorithms",
                "OOP & Design Patterns",
                "REST APIs",
                "SQL",
                "Unit / Integration Testing",
                "Git",
            ]
        for inferred in inferred_t1:
            if inferred.lower() not in {x.lower() for x in t1_list}:
                t1_list.append(inferred)
        t2_list = [x for x in t2_list if x.lower() not in {y.lower() for y in t1_list}]

    # Fallback: if JD had no headings and every skill appeared once, treat skills in core_jd as Tier 1 if <=6, else top repeated/core
    if not t1_list and t2_list:
        core_only = [sk for sk in t2_list if skill_matches_text(sk, core_jd)]
        t1_list = core_only[: min(6, len(core_only))]
        t1_set = {x.lower() for x in t1_list}
        t2_list = [sk for sk in t2_list if sk.lower() not in t1_set]

    return t1_list, t2_list


def evaluate_jd_skill_coverage(
    jd_text: str,
    resume_spec_or_text: dict | str,
    role_title: str = "",
    explicit_tier1_skills: Iterable[str] | None = None,
    explicit_tier2_skills: Iterable[str] | None = None,
    baseline_profile_text: str = "",
    min_coverage_pct: float = 80.0,
    require_100pct_tier1_in_skills: bool = True,
) -> dict:
    full_resume_text = (
        json.dumps(resume_spec_or_text, ensure_ascii=False)
        if isinstance(resume_spec_or_text, dict)
        else str(resume_spec_or_text)
    )
    skills_section_text = extract_technical_skills_section_text(resume_spec_or_text)

    tier1, tier2 = classify_tiered_jd_skills(
        jd_text=jd_text,
        role_title=role_title,
        explicit_tier1=explicit_tier1_skills,
        explicit_tier2=explicit_tier2_skills,
    )
    all_jd_skills = tier1 + tier2

    if not all_jd_skills:
        return {
            "total_jd_skills": 0,
            "matched_count": 0,
            "coverage_pct": 100.0,
            "min_required_pct": min_coverage_pct,
            "tier1_skills": [],
            "tier1_matched_in_skills_section": [],
            "tier1_missing_from_skills_section": [],
            "tier1_in_skills_pct": 100.0,
            "tier2_skills": [],
            "tier2_matched": [],
            "tier2_missing": [],
            "matched_skills": [],
            "missing_skills": [],
            "bridged_ramp_up_tier1": [],
            "bridged_ramp_up_tier2": [],
            "bridged_ramp_up_skills": [],
            "passes_tier1_gate": True,
            "passes_overall_gate": True,
            "passes_gate": True,
        }

    # Gate A: Tier-1 skills MUST appear specifically inside the `Technical Skills` section!
    t1_in_skills: list[str] = []
    t1_missing_in_skills: list[str] = []
    for sk in tier1:
        if skill_matches_text(sk, skills_section_text):
            t1_in_skills.append(sk)
        else:
            t1_missing_in_skills.append(sk)

    # Gate B: Overall coverage across (Tier 1 + Tier 2) anywhere in the resume (preferring Technical Skills)
    t2_matched: list[str] = []
    t2_missing: list[str] = []
    for sk in tier2:
        if skill_matches_text(sk, full_resume_text):
            t2_matched.append(sk)
        else:
            t2_missing.append(sk)

    t1_any_matched = [sk for sk in tier1 if skill_matches_text(sk, full_resume_text)]
    t1_any_missing = [sk for sk in tier1 if sk not in t1_any_matched]

    matched_all = t1_any_matched + t2_matched
    missing_all = t1_any_missing + t2_missing

    t1_pct = round((len(t1_in_skills) / len(tier1)) * 100.0, 1) if tier1 else 100.0
    cov_pct = round((len(matched_all) / len(all_jd_skills)) * 100.0, 1)

    passes_t1 = (len(t1_missing_in_skills) == 0) if require_100pct_tier1_in_skills else True
    passes_overall = cov_pct >= min_coverage_pct

    bridged_t1: list[str] = []
    bridged_t2: list[str] = []
    if baseline_profile_text:
        clean_baseline = _strip_policy_blockquotes(baseline_profile_text)
        for sk in t1_in_skills:
            if not skill_matches_text(sk, clean_baseline):
                bridged_t1.append(sk)
        for sk in t2_matched:
            if not skill_matches_text(sk, clean_baseline):
                bridged_t2.append(sk)
        # Also include any other taxonomy skill added to Technical Skills not in baseline
        for r_sk in extract_taxonomy_skills(skills_section_text):
            if (
                not skill_matches_text(r_sk, clean_baseline)
                and r_sk not in bridged_t1
                and r_sk not in bridged_t2
            ):
                bridged_t2.append(r_sk)

    return {
        "total_jd_skills": len(all_jd_skills),
        "matched_count": len(matched_all),
        "coverage_pct": cov_pct,
        "min_required_pct": min_coverage_pct,
        "tier1_skills": tier1,
        "tier1_matched_in_skills_section": t1_in_skills,
        "tier1_missing_from_skills_section": t1_missing_in_skills,
        "tier1_in_skills_pct": t1_pct,
        "tier2_skills": tier2,
        "tier2_matched": t2_matched,
        "tier2_missing": t2_missing,
        "matched_skills": matched_all,
        "missing_skills": missing_all,
        "bridged_ramp_up_tier1": bridged_t1,
        "bridged_ramp_up_tier2": bridged_t2,
        "bridged_ramp_up_skills": bridged_t1 + bridged_t2,
        "passes_tier1_gate": passes_t1,
        "passes_overall_gate": passes_overall,
        "passes_gate": passes_t1 and passes_overall,
    }


def main():
    parser = argparse.ArgumentParser(description="Verify 100% Tier-1 in Technical Skills + >=80% overall JD skill coverage")
    parser.add_argument("--spec", required=True, help="Path to resume spec JSON")
    parser.add_argument("--jd-file", help="Path to text or JSON file containing jdText")
    parser.add_argument("--jd-index", type=int, default=0, help="Index if --jd-file is a JSON array")
    parser.add_argument("--role-title", default="", help="Target job title for Tier-1 detection")
    parser.add_argument("--tier1-skills", help="Optional comma-separated explicit Tier-1 must-have JD skills")
    parser.add_argument("--tier2-skills", help="Optional comma-separated explicit Tier-2 secondary/preferred JD skills")
    parser.add_argument("--baseline-profile", default="", help="Optional path to candidate_profile.md to flag 1-week ramp-up skills")
    parser.add_argument("--min-coverage", type=float, default=80.0, help="Minimum overall JD skill coverage percentage (default: 80.0)")
    args = parser.parse_args()

    spec_obj = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    jd_text = ""
    role_title = args.role_title
    if args.jd_file:
        raw = Path(args.jd_file).read_text(encoding="utf-8")
        if args.jd_file.endswith(".json"):
            parsed = json.loads(raw)
            if isinstance(parsed, list) and parsed:
                item = parsed[args.jd_index]
                if isinstance(item, dict):
                    jd_text = item.get("jdText", "")
                    role_title = role_title or item.get("title", "") or item.get("role", "")
                else:
                    jd_text = str(item)
            elif isinstance(parsed, dict):
                jd_text = parsed.get("jdText", "")
                role_title = role_title or parsed.get("title", "") or parsed.get("role", "")
        else:
            jd_text = raw

    t1_exp = [x.strip() for x in args.tier1_skills.split(",") if x.strip()] if args.tier1_skills else None
    t2_exp = [x.strip() for x in args.tier2_skills.split(",") if x.strip()] if args.tier2_skills else None
    baseline = (
        Path(args.baseline_profile).read_text(encoding="utf-8")
        if args.baseline_profile and Path(args.baseline_profile).exists()
        else ""
    )

    res = evaluate_jd_skill_coverage(
        jd_text=jd_text,
        resume_spec_or_text=spec_obj,
        role_title=role_title,
        explicit_tier1_skills=t1_exp,
        explicit_tier2_skills=t2_exp,
        baseline_profile_text=baseline,
        min_coverage_pct=args.min_coverage,
    )
    status = "PASS" if res["passes_gate"] else "FAIL"
    print(
        f"[{status}] Tier-1 in Technical Skills: {res['tier1_in_skills_pct']}% "
        f"({len(res['tier1_matched_in_skills_section'])}/{len(res['tier1_skills'])}) | "
        f"Overall JD Skill Coverage: {res['coverage_pct']}% ({res['matched_count']}/{res['total_jd_skills']}, "
        f"Req >= {res['min_required_pct']}%)"
    )
    print(f"  Tier-1 Prominent Skills ({len(res['tier1_skills'])}): {', '.join(res['tier1_skills'])}")
    if res["tier1_missing_from_skills_section"]:
        print(f"  [!] MISSING TIER-1 FROM TECHNICAL SKILLS: {', '.join(res['tier1_missing_from_skills_section'])}")
    if res["tier2_skills"]:
        print(f"  Tier-2 Secondary Skills ({len(res['tier2_matched'])}/{len(res['tier2_skills'])} matched): {', '.join(res['tier2_skills'])}")
    if res["tier2_missing"]:
        print(f"  Omitted Low-Priority Tier-2 ({len(res['tier2_missing'])}): {', '.join(res['tier2_missing'])}")
    if res["bridged_ramp_up_skills"]:
        print(
            f"  1-Week Interview Prep (Bridged Skills — Tier-1 Priority First): "
            f"{', '.join(res['bridged_ramp_up_skills'])}"
        )

    if not res["passes_gate"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
