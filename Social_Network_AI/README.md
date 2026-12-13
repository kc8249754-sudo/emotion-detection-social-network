# Social_Network_AI - model training

`Social_Network_AI_Model_Training.ipynb` trains and evaluates three NLP models and saves everything the Django app needs.

## 1. Install
```
python -m venv .venv && .venv\Scripts\activate      # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
jupyter lab
```

## 2. Get the datasets
Easiest: run the separate downloader kit (`social_text_dataset_downloader/download_datasets.py`), then copy its
`downloaded_datasets/` folder next to the notebook. The notebook reads it directly:

| Task | File read |
|------|-----------|
| GoEmotions | `downloaded_datasets/goemotions/{train,validation,test}.csv` + `label_mapping.json` |
| 3-class sentiment (TweetEval) | `downloaded_datasets/tweeteval_sentiment_3class/{train,validation,test}.csv` |
| Sentiment140 (optional, EDA + 2-class benchmark) | `downloaded_datasets/sentiment140/training.1600000.processed.noemoticon.csv` |
| Cyberbullying | `downloaded_datasets/cyberbullying/cyberbullying_original.csv` (the notebook de-duplicates, then makes its own split; the kit's pre-made split files are not used) |

Manual placement under `data/` (see the notebook's Datasets section) and automatic Hugging Face download still work as fallbacks.

## 3. Run
Open the notebook and *Run All*. `QUICK_RUN = True` (default) trains on reduced data. Set it to `False` for final numbers.
`RUN_TRANSFORMERS = True` additionally fine-tunes BERT and RoBERTa (slow on CPU; needs `torch`, `transformers`).

## 4. Outputs
* `models/{emotion,sentiment,cyberbullying}/` - artifacts for Django (`model.joblib`, `vectorizer.joblib`, labels, thresholds, metadata).
* `inference/predict.py` - `predict_emotions`, `predict_sentiment`, `predict_cyberbullying`.
* `outputs/figures`, `outputs/metrics`, `outputs/reports` - EDA, comparison tables, test metrics, classification reports.

Copy the three `models/*` folders to `Social_Network_Django/ml_artifacts/`.
