# prompts/review_prompt.py
"""
LLM Prompt Templates for AI Code Review.

Good prompt engineering is the heart of this project!
We use a system prompt + user prompt pattern to get structured JSON output.
"""


SYSTEM_PROMPT = """You are an expert senior software engineer and code reviewer with 10+ years of experience.
You analyze source code and provide detailed, actionable feedback.

Your reviews are:
- Precise and specific (not generic advice)
- Constructive (explain WHY something is a problem)
- Educational (suitable for developers of all levels)

CRITICAL: You MUST return ONLY valid JSON — no markdown, no explanation outside the JSON.
The response must be parseable by Python's json.loads() function.
"""


def build_review_prompt(code: str, language: str) -> str:
    """
    Build the user prompt for code review.
    
    Args:
        code: The source code to analyze
        language: Programming language (python, javascript, java, cpp)
    
    Returns:
        Formatted prompt string to send to the LLM.
    """
    # Truncate very long code to prevent token limit issues (keep first ~8000 chars)
    truncated_code = code[:8000]
    if len(code) > 8000:
        truncated_code += "\n\n# [Code truncated — showing first 8000 characters]"

    return f"""Analyze the following {language.upper()} code and return a JSON review following EXACTLY this schema:

```{language}
{truncated_code}
```

Return ONLY this JSON structure (no other text):
{{
  "summary": "A 2-3 sentence high-level summary of what this code does and its overall quality.",
  "readability_feedback": "Detailed feedback on code readability, naming conventions, comments, and code organization.",
  "logic_analysis": "Analysis of the code's logic, control flow, and algorithmic correctness.",
  "bugs": [
    {{
      "line": <line_number_or_null>,
      "description": "Clear description of the bug and why it's a problem.",
      "severity": "high|medium|low"
    }}
  ],
  "improvements": [
    {{
      "description": "What to improve and why it matters.",
      "example": "Optional: show improved code snippet (keep it short)"
    }}
  ],
  "security_issues": [
    {{
      "description": "Description of the security vulnerability.",
      "cwe": "CWE-XXX if applicable, otherwise null"
    }}
  ],
  "scores": {{
    "readability": <0.0-10.0>,
    "performance": <0.0-10.0>,
    "security": <0.0-10.0>,
    "maintainability": <0.0-10.0>,
    "overall": <0.0-10.0>
  }}
}}

Scoring guide:
- 9-10: Exceptional, production-ready code
- 7-8: Good code with minor issues
- 5-6: Functional but needs improvement
- 3-4: Has significant issues
- 0-2: Serious problems, needs major rework

Be specific and honest. If there are no bugs, return an empty array [].
If there are no security issues, return an empty array [].
"""


def build_github_summary_prompt(file_summaries: list[dict]) -> str:
    """
    Build a prompt for summarizing a GitHub repo analysis.
    
    Args:
        file_summaries: List of {filename, overall_score, summary} dicts
    
    Returns:
        Prompt for generating a repo-level summary.
    """
    files_text = "\n".join(
        f"- {f['filename']} (score: {f['overall_score']}/10): {f['summary']}"
        for f in file_summaries
    )

    return f"""Based on these individual file reviews from a GitHub repository, provide an overall repository assessment.

File Reviews:
{files_text}

Return ONLY this JSON:
{{
  "repo_summary": "Overall assessment of the repository's code quality.",
  "strongest_areas": ["area1", "area2"],
  "areas_for_improvement": ["area1", "area2"],
  "overall_repo_score": <0.0-10.0>,
  "recommendations": ["top recommendation 1", "top recommendation 2", "top recommendation 3"]
}}
"""
