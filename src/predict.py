import pickle

# Load model
model = pickle.load(open("models/model.pkl", "rb"))
tfidf = pickle.load(open("models/vectorizer.pkl", "rb"))

def predict_category(resume_text):
    vec = tfidf.transform([resume_text])
    return model.predict(vec)[0]


# Test
if __name__ == "__main__":
    text = "python developer with machine learning skills"
    print("Predicted Category:", predict_category(text))