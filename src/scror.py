# src/scorer.py

def skill_match(resume, jd):
    resume_words = set(resume.split())
    jd_words = set(jd.split())

    match = resume_words.intersection(jd_words)
    return len(match)