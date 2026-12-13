# Emotion Detection in Online Social Networks: A Multi-Label Learning Approach

A Django social network with three integrated NLP models:

1. **Multi-label emotion detection** on posts (one or more of 27 emotions plus neutral, each with a score).
2. **Comment sentiment analysis** (Positive / Negative / Neutral) with a Chart.js bar chart under every post.
3. **Cyberbullying detection** on posts, an *advisory* flag that administrators review. Posts are never deleted automatically.

Users register, add friends, post (with optional image), like or dislike, and comment. Administrators monitor posts, flagged content and users.

## Repository layout

```
Social_Network_AI/       Training notebook, inference module, saved models, metrics and figures
Social_Network_Django/   Web application (accounts, friends, posts, administration, ai_services)
```

## Results (held-out test sets, trained on the full training data)

| Task | Dataset | Model | Test result |
|------|---------|-------|-------------|
| Emotion (28 labels, multi-label) | GoEmotions (simplified, official splits) | Binary Relevance + Linear SVM, per-label thresholds | micro-F1 0.544, macro-F1 0.461, subset accuracy 0.305, Hamming loss 0.045 |
| Sentiment (3 classes) | TweetEval - sentiment (official splits) | Calibrated Linear SVM | accuracy 0.601, macro-F1 0.576 |
| Cyberbullying (binary) | Cyberbullying Tweets (de-duplicated, stratified 70/15/15 split) | Logistic Regression, threshold 0.57 | precision 0.962, recall 0.853, F1 0.904 |

Model comparisons (Naive Bayes, Logistic Regression, SVM, Random Forest; Binary Relevance, Classifier Chains, Label Powerset) are in `Social_Network_AI/outputs/metrics/`. Scores from different tasks use different datasets and are not comparable with each other.

## Quick start (Windows PowerShell)

```powershell
# 1. Web application
cd Social_Network_Django
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py -m pip install scikit-learn==1.9.1     # version the shipped models were trained with
py manage.py migrate
py manage.py register_models
py manage.py create_admin                 # prompts for a password; none is stored in code
py manage.py runserver
```

Open http://127.0.0.1:8000/ . The administrator signs in at http://127.0.0.1:8000/manage/login/ . Pages load Bootstrap and Chart.js from a CDN, so the browser needs internet access.

Run the tests with `py manage.py test`.

## Re-training the models

1. Get the data: `python download_datasets.py` (separate downloader kit) and place the `downloaded_datasets/` folder next to the notebook. Datasets are not included in this repository.
2. Open `Social_Network_AI/Social_Network_AI_Model_Training.ipynb`, set `QUICK_RUN = False`, and run all cells (about 5-10 minutes on a laptop CPU).
3. Copy `Social_Network_AI/models/{emotion,sentiment,cyberbullying}` into `Social_Network_Django/ml_artifacts/`, then run `py manage.py register_models`.

See `Social_Network_AI/README.md` and `Social_Network_Django/README.md` for details.

## Datasets

| Task | Source | Notes |
|------|--------|-------|
| Emotion | [GoEmotions](https://huggingface.co/datasets/google-research-datasets/go_emotions) | Multi-label; official train/validation/test splits |
| Sentiment | [TweetEval (sentiment)](https://huggingface.co/datasets/cardiffnlp/tweet_eval) | Genuine three-class labels. Sentiment140 has no neutral class, so no neutral labels are generated |
| Cyberbullying | Cyberbullying Tweets (Kaggle / Hugging Face mirror) | Six source categories mapped to binary: `not_cyberbullying` = 0, all others = 1 |

Check each dataset's licence before redistributing it. The TweetEval card lists its licence as unknown.

## Limitations

- Sentiment accuracy is about 60%, and the model misses many Negative comments.
- The cyberbullying dataset is about 83% "bullying" after de-duplication, so in a real network (mostly benign posts) the flag will produce more false alarms than the test precision suggests. Treat it as a prompt for human review, not proof of abuse.
- Emotion scores come from a linear SVM mapped to 0-1 and rank emotions but are not calibrated probabilities.
- Images are stored but not analysed. The models analyse text only.
- Models are scikit-learn TF-IDF baselines. BERT/RoBERTa fine-tuning is included in the notebook (`RUN_TRANSFORMERS = True`) but was not run for these results.

## Tech stack

Python, Django, SQLite, scikit-learn, NLTK, TF-IDF, joblib, Matplotlib, Seaborn, Bootstrap 5, Chart.js.
