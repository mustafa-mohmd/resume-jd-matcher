from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

client = Groq(
    api_key = os.getenv("GROQ_API_KEY")
)
MODEL = "llama-3.3-70b-versatile"

def analyze(
        resume,
        job,
        retrieved_chunks
):
    context = "\n".join(retrieved_chunks)
    prompt = f"""
You are an experienced technical recruiter

Resume:
{resume}

Job Description:
{job}

Relevent Resume Sections:
{context}

Provide:

1. Match Score (0-100)
2. Strengths
3. Missing Skills
4. Resume Improvements
5. Interview Topics
6. Final Hiring Recommendation
"""
    response = client.generate(
        model = MODEL,
        message = [
            {
                "role": "user",
                "context": prompt
            }
        ],
        temperature = 0.3,
        max_tokens = 1000
    )
    return response.choices[0].message.content
