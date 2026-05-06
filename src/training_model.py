import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
import pickle

# =========================
# LOAD DATASET (Structured Resume)
# =========================
df = pd.read_csv("data/sample_resumes/resume_dataset_1200.csv")

import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# =========================
# HANDLE NULL VALUES
# =========================
df.fillna("", inplace=True)

# =========================
# CREATE RESUME TEXT
# =========================
df["Resume"] = (
    df["Skills"].astype(str) + " " +
    df["Education_Level"].astype(str) + " " +
    df["Field_of_Study"].astype(str) + " " +
    df["Current_Job_Title"].astype(str) + " " +
    df["Previous_Job_Titles"].astype(str)
)

# =========================
# CLEANING FUNCTION
# =========================
def clean_text(text):
    text = text.lower()                         # lowercase
    text = re.sub(r'\n', ' ', text)             # remove newlines
    text = re.sub(r'[^a-zA-Z ]', '', text)      # remove numbers & symbols
    text = re.sub(r'\s+', ' ', text)            # remove extra spaces
    return text.strip()

# Apply cleaning
df["Resume"] = df["Resume"].apply(clean_text)

# =========================
# REMOVE STOPWORDS
# =========================
df["Resume"] = df["Resume"].apply(
    lambda x: " ".join([word for word in x.split() if word not in ENGLISH_STOP_WORDS])
)

# =========================
# REMOVE DUPLICATES
# =========================
df.drop_duplicates(subset=["Resume"], inplace=True)

print("✅ Advanced cleaning done!")

print("Columns:", df.columns.tolist())

# =========================
# CREATE RESUME TEXT (IMPORTANT)
# =========================
df["Resume"] = (
    df["Skills"].astype(str) + " " +
    df["Education_Level"].astype(str) + " " +
    df["Field_of_Study"].astype(str) + " " +
    df["Current_Job_Title"].astype(str) + " " +
    df["Previous_Job_Titles"].astype(str)
)

# Lowercase (cleaning)
df["Resume"] = df["Resume"].str.lower()

# =========================
# INPUT & OUTPUT
# =========================
X = df["Resume"]
y = df["Field_of_Study"]   # label

# =========================
# TEXT TO VECTOR
# =========================
tfidf = TfidfVectorizer(max_features=5000)
X_vec = tfidf.fit_transform(X)

# =========================
# TRAIN TEST SPLIT
# =========================
X_train, X_test, y_train, y_test = train_test_split(
    X_vec, y, test_size=0.2, random_state=42
)

# =========================
# TRAIN MODEL
# =========================
model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# =========================
# TEST MODEL
# =========================
y_pred = model.predict(X_test)
accuracy = accuracy_score(y_test, y_pred)

print("Model Accuracy:", round(accuracy * 100, 2), "%")

# =========================
# SAVE MODEL
# =========================
pickle.dump(model, open("model.pkl", "wb"))
pickle.dump(tfidf, open("vectorizer.pkl", "wb"))

print("✅ Model trained and saved successfully!")