import os
import logging

import cohere
from dotenv import load_dotenv
from pinecone import Pinecone

load_dotenv()

logger = logging.getLogger(__name__)

co = cohere.Client(os.getenv("COHERE_API_KEY"))
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index = pc.Index("institute-knowledge-base")

_SYNTHESIS_PROMPT = """You are a helpful voice assistant for IIIT Una. \
A student asked: "{query}"

Retrieved information:
---
{context}
---

Provide a CONCISE, spoken answer. Rules:
- Plain spoken English only, no markdown or bullets.
- Say course NAMES, not codes.
- Be brief and direct - max 3-4 sentences.
- State key facts clearly.
Answer:"""


def retrieve_institute_context(query: str, department: str = None) -> str:
    try:
        logger.info(f"RAG query: {query!r} | dept: {department}")

        # FAST MODE: Skip slow synthesis, return formatted chunks directly
        FAST_MODE = True  # Set to False to re-enable synthesis
        
        # 1. Embed query
        embed_response = co.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type="search_query",
        )
        query_vector = embed_response.embeddings[0]

        # 2. Retrieve top-k chunks from Pinecone (increased for better coverage)
        query_results = index.query(
            vector=query_vector, top_k=15, include_metadata=True
        )
        matches = query_results.get("matches", [])
        logger.info(f"Pinecone matches: {len(matches)}")

        if not matches:
            return "I don't have that information. Please check with the academic office."

        retrieved_chunks = [
            match["metadata"]["text"]
            for match in matches
            if "text" in match.get("metadata", {})
        ]
        raw_context = "\n---\n".join(retrieved_chunks)

        # FAST MODE: Return formatted chunks immediately
        if FAST_MODE:
            if not retrieved_chunks:
                return "I don't have that information. Please check with the academic office."
            
            # Check if this is a curriculum/subject list query
            query_lower = query.lower()
            is_curriculum_query = any(word in query_lower for word in ['semester', 'curriculum', 'subjects', 'courses', 'syllabus', 'cover'])
            needs_multiple_semesters = ('and' in query_lower or '&' in query_lower) and 'semester' in query_lower
            is_overview_query = any(word in query_lower for word in ['cover', 'overview', 'about', 'what does'])
            
            # Detect specific branch/program
            branch_keywords = {
                'ece': ['ece', 'electronics', 'communication engineering', 'electronics & communication'],
                'cse_regular': ['cse', 'computer science engineering', 'computer science & engineering'],
                'cse_cyber': ['cybersecurity', 'cyber security', 'cse cy', 'csecycybersecurity'],
                'cse_ds': ['data science', 'cseds', 'cse ds', 'cse (ds)'],
                'pg': ['pg', 'postgraduate', 'm.tech', 'mtech', 'masters'],
            }
            
            detected_branch = None
            for branch, keywords in branch_keywords.items():
                if any(kw in query_lower for kw in keywords):
                    detected_branch = branch
                    break
            
            if is_curriculum_query:
                # For curriculum queries, use top chunks that match the branch
                relevant_chunks = []
                
                # Filter chunks by detected branch
                for chunk in retrieved_chunks[:15]:  # Check top 15
                    chunk_lower = chunk.lower()
                    
                    # Branch filtering
                    branch_match = True
                    if detected_branch:
                        if detected_branch == 'ece':
                            branch_match = 'electronics & communication' in chunk_lower or 'ece)' in chunk_lower or 'iiitugece24' in chunk_lower
                        elif detected_branch == 'cse_regular':
                            # Regular CSE - exclude CY and DS
                            branch_match = ('computer science & engineering (cse)' in chunk_lower or 'iiitugcse24' in chunk_lower) and 'cyber security' not in chunk_lower and 'data science' not in chunk_lower
                        elif detected_branch == 'cse_cyber':
                            branch_match = 'cyber security' in chunk_lower or 'cybersecurity' in chunk_lower or 'iiitucsecy' in chunk_lower
                        elif detected_branch == 'cse_ds':
                            branch_match = 'data science' in chunk_lower or 'iiitugcseds' in chunk_lower
                        elif detected_branch == 'pg':
                            branch_match = 'pg curriculum' in chunk_lower or 'm.tech' in chunk_lower or 'postgraduate' in chunk_lower
                    
                    if not branch_match:
                        continue
                    
                    # Look for semester-specific markers
                    has_semester_info = any(marker in chunk_lower for marker in [
                        'semester i', 'semester ii', 'semester iii', 'semester iv', 'semester v',
                        'semester 1', 'semester 2', 'semester 3', 'semester 4', 'semester 5',
                        's.no.', 'course code', 'course name', 'l t p c'
                    ])
                    if has_semester_info:
                        relevant_chunks.append(chunk)
                
                # Fall back to branch-filtered chunks if no specific semester data
                if not relevant_chunks:
                    for chunk in retrieved_chunks[:10]:
                        chunk_lower = chunk.lower()
                        branch_match = True
                        if detected_branch:
                            if detected_branch == 'ece':
                                branch_match = 'electronics & communication' in chunk_lower or 'ece' in chunk_lower
                            elif detected_branch == 'cse_cyber':
                                branch_match = 'cyber security' in chunk_lower
                            elif detected_branch == 'cse_ds':
                                branch_match = 'data science' in chunk_lower
                            elif detected_branch == 'pg':
                                branch_match = 'pg curriculum' in chunk_lower or 'postgraduate' in chunk_lower
                        if branch_match:
                            relevant_chunks.append(chunk)
                
                # Final fallback
                if not relevant_chunks:
                    relevant_chunks = retrieved_chunks[:3]
                
                # For overview queries, provide a summary from the best chunks
                if is_overview_query:
                    # Use first relevant chunk for overview
                    combined_text = relevant_chunks[0] if relevant_chunks else retrieved_chunks[0]
                    combined_text = combined_text.replace("\n", " ").replace("  ", " ")
                    # Remove LTP notation if user doesn't want it
                    if 'no need' in query_lower or 'not the ltp' in query_lower:
                        combined_text = combined_text.replace("L T P C", "").replace("l t p c", "")
                    combined_text = combined_text.replace("[B.Tech", ". ")
                    combined_text = combined_text.replace("]", ":")
                    final_response = combined_text[:600].strip()
                    logger.info(f"Fast mode overview response ({len(final_response)} chars, branch={detected_branch})")
                    return final_response
                
                # For detailed curriculum queries
                num_chunks = 3 if needs_multiple_semesters else 2
                combined_text = " ".join(relevant_chunks[:num_chunks])
                
                # Clean formatting
                combined_text = combined_text.replace("\n", " ")
                combined_text = combined_text.replace("  ", " ")
                combined_text = combined_text.replace("[B.Tech", ". ")
                combined_text = combined_text.replace("]", ":")
                
                # Remove LTP if requested
                if 'not the ltp' in query_lower or 'just credits' in query_lower:
                    combined_text = combined_text.replace("L T P C", "Credits:")
                    combined_text = combined_text.replace("l t p c", "Credits:")
                
                # Slightly longer for multi-semester queries
                max_len = 850 if needs_multiple_semesters else 600
                final_response = combined_text[:max_len].strip()
                logger.info(f"Fast mode curriculum response ({len(final_response)} chars, multi_sem={needs_multiple_semesters}, branch={detected_branch})")
                return final_response
            
            # For non-curriculum queries, use top chunk only
            clean_chunk = retrieved_chunks[0].replace("\n", " ").replace("  ", " ").strip()
            
            # Limit for voice - keep it short!
            final_response = clean_chunk[:600]
            logger.info(f"Fast mode response ({len(final_response)} chars)")
            return final_response

        # 3. Synthesise concise answer via Cohere (SLOW)
        try:
            synthesis = co.chat(
                model="command-r-08-2024",
                message=_SYNTHESIS_PROMPT.format(query=query, context=raw_context[:4000]),
                temperature=0.2,
                max_tokens=200,  # Shorter responses
            )
            answer = synthesis.text.strip()
            if answer:
                logger.info(f"Synthesised answer ({len(answer)} chars)")
                return answer
        except Exception as synth_err:
            logger.warning(f"Synthesis failed ({synth_err}), falling back to raw context")

        # 4. Fallback: return brief context
        fallback_text = retrieved_chunks[0].replace("\n", " ").replace("  ", " ").strip()
        return fallback_text[:600] if fallback_text else "No information found."

    except Exception as e:
        logger.error(f"Error in RAG retriever: {e}", exc_info=True)
        return f"I'm having trouble accessing the knowledge base right now. Please try again in a moment."

