import logging
import os
import re
from typing import Dict, List, Optional, Tuple

import cohere
from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

logger = logging.getLogger(__name__)

co = cohere.Client(os.getenv("COHERE_API_KEY"))
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index("institute-knowledge-base")

BRANCH_SOURCE_FILES: Dict[str, List[str]] = {
    "cyber": ["IIITUCSECY25.pdf", "curriculum_and_placement_official_records"],
    "ds": ["IIITUGCSEDS251.pdf"],
    "ece": ["IIITUGECE24.pdf"],
    "cse": ["IIITUGCSE24.pdf"],
    "pg": ["PG Curriculum 2026-27.pdf"],
}

TOPIC_KEYWORDS: Dict[str, Tuple[List[str], List[str]]] = {
    "fee": (
        ["fee", "fees", "tuition", "mess fee", "scholarship", "refund"],
        ["fee_structure.txt"],
    ),
    "hostel": (
        ["hostel", "curfew", "mess timing", "night out", "warden"],
        ["hostel_rules.txt", "hostel_facilities.txt"],
    ),
    "placement": (
        ["placement", "package", "ctc", "recruiter", "company"],
        ["IIITU_Placement_Brochure_2026-27.pdf", "curriculum_and_placement_official_records"],
    ),
    "club": (
        ["club", "society", "sac", "fest"],
        ["clubs_and_societies.txt"],
    ),
    "sports": (
        ["sports", "gym", "ground", "court"],
        ["sports_facilities.txt"],
    ),
    "campus": (
        ["campus", "location", "contact", "address", "ragging"],
        ["campus_info.txt"],
    ),
    "ordinance": (
        ["attendance", "grading", "cgpa", "exam rules", "ordinance"],
        ["UG Ordinance.pdf"],
    ),
}


def detect_branch(query: str) -> Optional[str]:
    """Detect branch in order: cyber -> ds -> ece -> cse -> pg -> None."""
    q_norm = re.sub(r"[.]+", " ", query.lower())
    q_compact = re.sub(r"[\s.]+", "", query.lower())

    if "cyber" in q_compact or "csecy" in q_compact:
        return "cyber"
    if "datascience" in q_compact or "cseds" in q_compact:
        return "ds"
    if "ece" in q_compact or "electronics" in q_compact or re.search(r"\be\s*c\b", q_norm):
        return "ece"
    if (
        "cse" in q_compact
        or "seese" in q_compact
        or "computerscience" in q_compact
        or re.search(r"\b(?:cac|csc|cs)\b", q_norm)
    ):
        return "cse"
    if any(k in q_compact for k in ["mtech", "postgraduate"]) or re.search(r"\bpg\b", q_norm):
        return "pg"
    return None


def detect_topic(query: str) -> Optional[str]:
    """Detect topic for non-curriculum queries."""
    q = query.lower()
    for topic, (keywords, _) in TOPIC_KEYWORDS.items():
        for kw in keywords:
            if " " in kw:
                if kw in q:
                    return topic
            else:
                if re.search(rf"\b{re.escape(kw)}\b", q):
                    return topic
    return None


def detect_semesters(query: str) -> List[str]:
    """Detect Roman numerals for mentioned semesters."""
    q = query.lower()
    semesters = []
    mapping = [
        (r"\b(first|1st|one)\b|\bsem(?:ester)?\s*(?:1|i)\b|\b1\b", "I"),
        (r"\b(second|2nd|two)\b|\bsem(?:ester)?\s*(?:2|ii)\b|\b2\b", "II"),
        (r"\b(third|3rd|three)\b|\bsem(?:ester)?\s*(?:3|iii)\b|\b3\b", "III"),
        (r"\b(fourth|4th|four)\b|\bsem(?:ester)?\s*(?:4|iv)\b|\b4\b", "IV"),
        (r"\b(fifth|5th|five)\b|\bsem(?:ester)?\s*(?:5|v)\b|\b5\b", "V"),
        (r"\b(sixth|6th|six)\b|\bsem(?:ester)?\s*(?:6|vi)\b|\b6\b", "VI"),
        (r"\b(seventh|7th|seven)\b|\bsem(?:ester)?\s*(?:7|vii)\b|\b7\b", "VII"),
        (r"\b(eighth|8th|eight)\b|\bsem(?:ester)?\s*(?:8|viii)\b|\b8\b", "VIII"),
    ]
    for pattern, numeral in mapping:
        if re.search(pattern, q):
            semesters.append(numeral)
    return semesters


ANY_SEM_PATTERN = re.compile(r"\bSEMESTER[\s-]*(VIII|VII|VI|IV|V|III|II|I)\b", re.I)
SOURCE_HEADER_PATTERN = re.compile(r"^\s*\[[^\]\n]+\]\s*\n?")
COURSE_ROW_PATTERN = re.compile(r"(?m)^\s*\d+\.\s+[A-Z]{2,5}\s*[A-Z0-9]{2,5}\b")


def _extract_source_header(text: str) -> Tuple[Optional[str], str]:
    """Strip and return leading [source | file] header line if present."""
    m = SOURCE_HEADER_PATTERN.match(text)
    if m:
        return m.group(0).strip(), text[m.end():].lstrip("\r\n")
    return None, text


def _has_semester_table_rows(text: str) -> bool:
    """Return True if chunk contains curriculum table rows (S.No. or numbered course codes)."""
    if "Minor Stream" in text or "Open Elective#" in text:
        return False
    if "S.No." in text and "Course Name" in text:
        return True
    return bool(COURSE_ROW_PATTERN.search(text))


TOTAL_ROW_PATTERN = re.compile(r"^Total\s+\d+\s+\d+\s+\d+\s+\d+[^\n]*", re.M | re.I)


def _trim_to_semester(text: str, numeral: str, include_from_start_if_missing: bool = False) -> Optional[str]:
    """Trim chunk to start at SEMESTER <numeral> and end at its Total row or before next SEMESTER."""
    target_pat = re.compile(rf"\bSEMESTER[\s-]*{numeral}\b", re.I)
    m = target_pat.search(text)
    if m:
        start = m.start()
        rest = text[m.end():]
        next_m = ANY_SEM_PATTERN.search(rest)
        section = text[start : m.end() + next_m.start()].strip() if next_m else text[start:].strip()
        total_m = TOTAL_ROW_PATTERN.search(section)
        if total_m:
            section = section[: total_m.end()].strip()
        return section

    if include_from_start_if_missing:
        first_m = ANY_SEM_PATTERN.search(text)
        if first_m:
            if first_m.group(1).upper() != numeral.upper():
                trimmed = text[: first_m.start()].strip()
                if trimmed:
                    total_m = TOTAL_ROW_PATTERN.search(trimmed)
                    return trimmed[: total_m.end()].strip() if total_m else trimmed
                return None
        section = text.strip()
        total_m = TOTAL_ROW_PATTERN.search(section)
        return section[: total_m.end()].strip() if total_m else section
    return None


def _merge_overlapping_spans(chunks: List[str], min_overlap: int = 150) -> List[str]:
    """Merge chunks that are substrings or share a long overlapping span (>= min_overlap chars)."""
    merged: List[str] = []
    for chunk in chunks:
        if not chunk:
            continue
        # Skip if already contained in an existing merged chunk
        if any(chunk in existing for existing in merged):
            continue
        # Replace any existing chunk that is a substring of this new chunk
        merged = [existing for existing in merged if existing not in chunk]

        # Check for suffix/prefix overlap with existing chunks
        did_merge = False
        for i, existing in enumerate(merged):
            max_len = min(len(existing), len(chunk))
            overlap_len = 0
            for k in range(max_len, min_overlap - 1, -1):
                if existing.endswith(chunk[:k]):
                    overlap_len = k
                    break
            if overlap_len >= min_overlap:
                merged[i] = existing + chunk[overlap_len:]
                did_merge = True
                break

            overlap_len = 0
            for k in range(max_len, min_overlap - 1, -1):
                if chunk.endswith(existing[:k]):
                    overlap_len = k
                    break
            if overlap_len >= min_overlap:
                merged[i] = chunk + existing[overlap_len:]
                did_merge = True
                break

        if not did_merge:
            merged.append(chunk)
    return merged


def _dedupe_lines(text: str) -> str:
    """Drop exact duplicate non-empty lines while preserving order."""
    seen = set()
    out_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped not in seen:
            seen.add(stripped)
            out_lines.append(line)
    return "\n".join(out_lines)


def retrieve_institute_context(query: str, department: str = None) -> str:
    try:
        branch = detect_branch(query)
        semesters = detect_semesters(query)
        topic = detect_topic(query)

        if semesters and not branch and not topic:
            return "Which branch do you mean: CSE, ECE, Data Science, or Cyber Security?"

        # Determine target source_file filters (topic takes precedence for non-curriculum queries like "ECE average package")
        filter_source_files = None
        if topic and topic in TOPIC_KEYWORDS:
            filter_source_files = TOPIC_KEYWORDS[topic][1]
        elif branch and branch in BRANCH_SOURCE_FILES:
            filter_source_files = BRANCH_SOURCE_FILES[branch]

        embed_response = co.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type="search_query",
        )
        query_vector = embed_response.embeddings[0]

        matches = []
        used_filter = None
        if filter_source_files:
            filter_dict = {"source_file": {"$in": filter_source_files}}
            query_results = index.query(
                vector=query_vector,
                top_k=30,
                include_metadata=True,
                filter=filter_dict,
            )
            matches = query_results.get("matches", [])
            if matches:
                used_filter = filter_dict
            else:
                logger.info(
                    f"Filtered query returned 0 matches for filter {filter_source_files}, retrying without filter..."
                )
                query_results = index.query(
                    vector=query_vector,
                    top_k=30,
                    include_metadata=True,
                )
                matches = query_results.get("matches", [])
        else:
            query_results = index.query(
                vector=query_vector,
                top_k=30,
                include_metadata=True,
            )
            matches = query_results.get("matches", [])

        if not matches:
            logger.info("No matches returned from Pinecone.")
            return "I don't have that information. Please check with the academic office."

        # Compile semester regex patterns with word boundaries (ensuring "SEMESTER-WISE" never counts)
        sem_patterns = [
            re.compile(rf"\bSEMESTER[\s-]*{numeral}\b", re.I)
            for numeral in semesters
        ]
        requested_sem_set = {s.upper() for s in semesters}

        priority_chunks = []
        other_chunks = []
        placement_summary_chunk = None

        for match in matches:
            text = match.get("metadata", {}).get("text", "")
            if not text:
                continue

            if topic == "placement" and match.get("id") == "placement_summary_stats_2025_2026":
                placement_summary_chunk = (match, text)
                continue

            is_priority = False
            if sem_patterns and not topic:
                # Chunks matching requested numeral go first
                if any(p.search(text) for p in sem_patterns):
                    is_priority = True
            elif filter_source_files:
                # For topic-boosted queries, matching source files go first
                sf = match.get("metadata", {}).get("source_file", "")
                if sf in filter_source_files:
                    is_priority = True

            if is_priority:
                priority_chunks.append((match, text))
            else:
                other_chunks.append((match, text))

        # If any requested semester wasn't found with table rows in initial top_k=30, query specifically with "SEMESTER <numeral>"
        if sem_patterns and not topic:
            missing_semesters = [
                numeral
                for numeral, pat in zip(semesters, sem_patterns)
                if not any(
                    pat.search(text) and _has_semester_table_rows(text)
                    for _, text in priority_chunks
                )
            ]
            for numeral in missing_semesters:
                sem_query = f"SEMESTER {numeral} S.No. Code Course Name L T P C Total"
                sem_embed = co.embed(
                    texts=[sem_query],
                    model="embed-english-v3.0",
                    input_type="search_query",
                )
                sem_kwargs = {
                    "vector": sem_embed.embeddings[0],
                    "top_k": 50,
                    "include_metadata": True,
                }
                if used_filter:
                    sem_kwargs["filter"] = used_filter
                sem_res = index.query(**sem_kwargs)
                target_pat = re.compile(rf"\bSEMESTER[\s-]*{numeral}\b", re.I)
                for m in sem_res.get("matches", []):
                    t = m.get("metadata", {}).get("text", "")
                    if t and target_pat.search(t) and _has_semester_table_rows(t):
                        priority_chunks.append((m, t))

        if topic == "placement":
            if placement_summary_chunk is None:
                try:
                    fetched = index.fetch(ids=["placement_summary_stats_2025_2026"])
                    vec = fetched.get("vectors", {}).get("placement_summary_stats_2025_2026")
                    if vec:
                        vec_text = vec.get("metadata", {}).get("text", "")
                        if vec_text:
                            placement_summary_chunk = (vec, vec_text)
                except Exception as fetch_err:
                    logger.warning(f"Failed to fetch placement_summary_stats_2025_2026: {fetch_err}")

            if placement_summary_chunk is not None:
                priority_chunks.insert(0, placement_summary_chunk)

        # Curriculum queries with detected semesters: build clean, ordered, deduplicated tables
        if sem_patterns and not topic and priority_chunks:
            source_header: Optional[str] = None
            raw_curriculum_chunks: List[str] = []
            seen_raw = set()

            for _, text in priority_chunks:
                hdr, body = _extract_source_header(text)
                if hdr and not source_header:
                    source_header = hdr
                if body and body not in seen_raw:
                    seen_raw.add(body)
                    raw_curriculum_chunks.append(body)

                # Split-table fix: find continuation chunks
                tail = text[-300:]
                tail_embed = co.embed(
                    texts=[tail],
                    model="embed-english-v3.0",
                    input_type="search_query",
                )
                tail_vector = tail_embed.embeddings[0]
                cont_kwargs = {
                    "vector": tail_vector,
                    "top_k": 3,
                    "include_metadata": True,
                }
                if used_filter:
                    cont_kwargs["filter"] = used_filter
                cont_results = index.query(**cont_kwargs)

                for cont_match in cont_results.get("matches", []):
                    cont_text = cont_match.get("metadata", {}).get("text", "")
                    if not cont_text:
                        continue
                    cont_hdr, cont_body = _extract_source_header(cont_text)
                    if cont_hdr and not source_header:
                        source_header = cont_hdr
                    if not cont_body or cont_body in seen_raw:
                        continue
                    first_marker = ANY_SEM_PATTERN.search(cont_body)
                    if first_marker and first_marker.group(1).upper() not in requested_sem_set:
                        continue
                    if not _has_semester_table_rows(cont_body):
                        continue
                    seen_raw.add(cont_body)
                    raw_curriculum_chunks.append(cont_body)

            # Process requested semesters in ascending order
            semester_sections: List[str] = []
            for numeral in semesters:
                sem_parts: List[str] = []
                for chunk_body in raw_curriculum_chunks:
                    trimmed = _trim_to_semester(chunk_body, numeral, include_from_start_if_missing=False)
                    if trimmed and _has_semester_table_rows(trimmed):
                        sem_parts.append(trimmed)
                    elif not ANY_SEM_PATTERN.search(chunk_body):
                        # Continuation chunk without any semester header
                        if _has_semester_table_rows(chunk_body):
                            sem_parts.append(chunk_body.strip())

                if not sem_parts:
                    continue

                merged_parts = _merge_overlapping_spans(sem_parts, min_overlap=150)
                combined_sem = _dedupe_lines("\n".join(merged_parts))
                total_m = TOTAL_ROW_PATTERN.search(combined_sem)
                if total_m:
                    combined_sem = combined_sem[: total_m.end()].strip()
                if combined_sem:
                    semester_sections.append(combined_sem)

            if semester_sections:
                header_prefix = f"{source_header}\n" if source_header else ""
                final_context = (header_prefix + "\n---\n".join(semester_sections))[:4500].strip()
                logger.info(
                    f"RAG curriculum result | Branch: {branch} | Semesters: {semesters} | "
                    f"Sections: {len(semester_sections)} | Length: {len(final_context)}"
                )
                return final_context

        # Non-curriculum or non-semester queries
        seen_texts = set()
        unique_ordered_texts = []

        for _, text in priority_chunks:
            if text not in seen_texts:
                seen_texts.add(text)
                unique_ordered_texts.append(text)

        for _, text in other_chunks:
            if text not in seen_texts:
                seen_texts.add(text)
                unique_ordered_texts.append(text)

        top_chunk_preview = unique_ordered_texts[0][:300] if unique_ordered_texts else "None"
        logger.info(
            f"RAG result | Branch: {branch} | Topic: {topic} | Semesters: {semesters} | "
            f"Priority matches: {len(priority_chunks)} | Top chunk preview: {top_chunk_preview!r}"
        )

        final_context = "\n---\n".join(unique_ordered_texts)[:4500].strip()
        return final_context if final_context else "No information found."

    except Exception as e:
        logger.error(f"Error in RAG retriever: {e}", exc_info=True)
        return "I'm having trouble accessing the knowledge base right now. Please try again in a moment."
