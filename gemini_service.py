"""Gemini API integration for embeddings and analysis."""
import os
import json
import re
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
_genai = None
_model = None


def _init_gemini():
    """Initialize Gemini client lazily."""
    global _genai, _model
    if _genai is None and GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            _genai = genai
            _model = genai.GenerativeModel('gemini-pro')
        except Exception as e:
            print(f"Failed to initialize Gemini: {e}")
    return _genai, _model


def is_gemini_available() -> bool:
    """Check if Gemini API is configured and available."""
    if not GEMINI_API_KEY:
        return False
    genai, model = _init_gemini()
    return genai is not None and model is not None


def get_text_embedding(text: str) -> Optional[list[float]]:
    """Get embedding for text using Gemini."""
    if not GEMINI_API_KEY:
        return None
    
    genai, _ = _init_gemini()
    if not genai:
        return None
    
    try:
        result = genai.embed_content(
            model="models/embedding-001",
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    except Exception as e:
        print(f"Embedding error: {e}")
        return None


def get_embeddings_batch(texts: list[str]) -> list[Optional[list[float]]]:
    """Get embeddings for multiple texts."""
    return [get_text_embedding(text) for text in texts]


def analyze_cluster(tickets: list[dict], category: str) -> dict:
    """Analyze a cluster of tickets to determine root cause and resolution."""
    if not GEMINI_API_KEY:
        return {
            "root_cause": "API key not configured - unable to analyze",
            "resolution": "Please configure GEMINI_API_KEY in .env file",
            "confidence": 0.0
        }
    
    _, model = _init_gemini()
    if not model:
        return {
            "root_cause": "Gemini model not available",
            "resolution": "Check API configuration",
            "confidence": 0.0
        }
    
    # Build prompt with ticket information
    ticket_summaries = "\n".join([
        f"- [{t['severity']}] {t['title']}: {t['description'][:200]}..."
        for t in tickets[:10]  # Limit to 10 tickets for prompt
    ])
    
    prompt = f"""Analyze these related support tickets from the "{category}" category and provide:
1. The most probable root cause
2. Suggested resolution steps
3. A confidence score (0.0 to 1.0)

Tickets:
{ticket_summaries}

Respond in JSON format:
{{
    "root_cause": "description of root cause",
    "resolution": "step-by-step resolution",
    "confidence": 0.85
}}"""

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Extract JSON from response
        json_match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            return {
                "root_cause": result.get("root_cause", "Unable to determine"),
                "resolution": result.get("resolution", "Unable to determine"),
                "confidence": float(result.get("confidence", 0.5))
            }
    except Exception as e:
        print(f"Analysis error: {e}")
    
    return {
        "root_cause": "Analysis failed - see logs",
        "resolution": "Manual investigation required",
        "confidence": 0.0
    }


def parse_gemini_response(response_text: str) -> dict:
    """Parse Gemini response text to extract structured data."""
    try:
        # Try to find JSON in response
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except json.JSONDecodeError:
        pass
    
    return {
        "root_cause": response_text[:500] if response_text else "No response",
        "resolution": "See root cause analysis",
        "confidence": 0.3
    }
