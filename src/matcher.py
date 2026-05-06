import pickle
from sklearn.metrics.pairwise import cosine_similarity
from src.preprocess import clean_text

# Load vectorizer
tfidf = pickle.load(open("models/vectorizer.pkl", "rb"))

def match_score(resume, jd):
    vec = tfidf.transform([resume, jd])
    score = cosine_similarity(vec[0:1], vec[1:2])
    
    # Clean texts
    clean_resume = clean_text(resume)
    clean_jd = clean_text(jd)
    
    # Extract potential skills from JD (words in JD)
    jd_words = set(clean_jd.split())
    
    # Check matched and missing
    matched_skills = [word for word in jd_words if word in clean_resume]
    missing_skills = [word for word in jd_words if word not in clean_resume]
    
    return score[0][0], matched_skills, missing_skills
if __name__ == "__main__":
    resume = "python developer with machine learning"
    jd = "looking for ML engineer with python"

    print("Match Score:", match_score(resume, jd))