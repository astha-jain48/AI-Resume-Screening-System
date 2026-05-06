# src/preprocess.py

import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

def create_resume_text(df):
    df.fillna("", inplace=True)

    df["Resume"] = (
        df["Skills"].astype(str) + " " +
        df["Education_Level"].astype(str) + " " +
        df["Field_of_Study"].astype(str) + " " +
        df["Current_Job_Title"].astype(str) + " " +
        df["Previous_Job_Titles"].astype(str) + " " +
        df["Experience_Years"].astype(str)
    )

    return df


def clean_text(text):
    text = text.lower()
    text = re.sub(r'\n', ' ', text)
    text = re.sub(r'[^a-zA-Z ]', '', text)
    text = re.sub(r'\s+', ' ', text)

    # remove stopwords
    text = " ".join([
        word for word in text.split()
        if word not in ENGLISH_STOP_WORDS
    ])

    return text.strip()


def apply_cleaning(df):
    df["Resume"] = df["Resume"].apply(clean_text)
    return df