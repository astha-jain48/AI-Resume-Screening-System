# src/evaluate.py

import pandas as pd
import pickle
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from preprocess import create_resume_text, apply_cleaning

# =========================
# LOAD DATA
# =========================
df = pd.read_csv("data/sample_resumes/resume_dataset_1200.csv")

# Preprocess
df = create_resume_text(df)
df = apply_cleaning(df)

# Input / Output
X = df["Resume"]
y = df["Field_of_Study"]

# =========================
# LOAD MODEL
# =========================
model = pickle.load(open("models/model.pkl", "rb"))
tfidf = pickle.load(open("models/vectorizer.pkl", "rb"))

# =========================
# TRANSFORM DATA
# =========================
X_vec = tfidf.transform(X)

# =========================
# PREDICTION
# =========================
y_pred = model.predict(X_vec)

# =========================
# METRICS
# =========================
print("✅ Evaluation Results\n")

print("Accuracy:", accuracy_score(y, y_pred))

print("\nClassification Report:\n")
print(classification_report(y, y_pred))

print("\nConfusion Matrix:\n")
print(confusion_matrix(y, y_pred))