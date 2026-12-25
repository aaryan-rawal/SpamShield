# SpamShield

[Try the live demo](https://spamshield-spamshield-ai.onrender.com/) · [Evaluation report](model/train_meta.json) · [Deployment guide](SECURITY-SETUP.md)

SpamShield classifies SMS messages as **Spam** or **Ham** (legitimate). On a held-out set of 1,014 messages, it caught **113 of 120 spam messages** and flagged **8 of 894 legitimate messages**.

Choose **Spam Sample** or **Ham Sample** to try the classifier without sharing a private message. The first prediction may take a few seconds while the service loads the model.

## How a prediction works

1. The browser sends the message to a Flask endpoint. The server accepts up to 2,000 characters.
2. [NLP preprocessing](ml/prep.py) replaces URLs, phone numbers and monetary amounts with tokens. NLTK tags parts of speech and lemmatizes words while retaining spam cues such as “free” and “urgent”.
3. A fitted TF-IDF vectorizer encodes single words and adjacent word pairs. Logistic regression predicts the label and returns a confidence score.
4. The interface highlights phrases from a [separate keyword list](app/pred.py). These highlights are reading aids. They do not measure how much each word influenced the model.

## Evaluation

The [cached SMS dataset](data/spam_cache.csv) contained 5,574 records. The [training pipeline](ml/train.py) removed 403 exact duplicates, 9 messages that became empty and 95 additional duplicates after normalization. It split the remaining **5,067 messages** into 4,053 training and 1,014 test examples using a stratified split with seed 42.

### Choosing the model

Only 120 of the 1,014 test messages were spam. To balance false alarms against missed spam, the selection criterion was mean spam F1 across five stratified folds of the training data. Each fold fitted its own TF-IDF vocabulary and weights using only its training portion.

| Classifier | Mean validation accuracy | Mean spam F1 |
| --- | ---: | ---: |
| Complement Naive Bayes | 97.61% | 90.27% |
| Linear SVM | 98.67% | 94.27% |
| **Logistic regression** | **98.67%** | **94.29%** |

Logistic regression narrowly led on spam F1. The pipeline refitted it on all 4,053 training examples before evaluating the held-out set.

### Held-out results

| Accuracy | Spam precision | Spam recall | Spam F1 |
| ---: | ---: | ---: | ---: |
| **98.52%** | **93.39%** | **94.17%** | **93.78%** |

| Actual class | Predicted Ham | Predicted Spam |
| --- | ---: | ---: |
| Ham | 886 | 8 |
| Spam | 7 | 113 |

[View the confusion matrix](confusion_matrix.png)

These results describe one split of this SMS dataset. Performance on newer scams, other languages and email has not been measured. A Ham label cannot establish that a link is safe.

## Run locally

The repository includes the trained classifier and vectorizer. Use a trusted checkout because loading Python pickle files can execute code.

### Windows PowerShell

```powershell
git clone https://github.com/aaryan-rawal/SpamShield.git
Set-Location SpamShield
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.app
```

Open [localhost on port 5000](http://127.0.0.1:5000/). The first launch needs internet access to download missing NLTK resources. Local runs use in-memory rate limits when Redis is unset.

### Tests and model verification

Run these commands from the repository root in a separate PowerShell window.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m ml.eval
```

The [tests](tests/test_security.py) cover sample predictions, request validation, private routes and throttling. The [evaluation script](ml/eval.py) checks the cleaned dataset fingerprint, recomputes held-out metrics and compares them with the saved report.

To retrain locally, run `python -m ml.train` using the virtual environment. This overwrites the classifier, vectorizer and metadata. Deploy the three files together after verifying the new results.

## HTTP API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/` | Open the web application |
| POST | `/predict` | Classify a JSON message |
| GET | `/api/model-info` | Inspect training metadata and evaluation results |
| GET | `/health` | Check whether the Flask process responds |

Example request from PowerShell with the local server running

```powershell
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:5000/predict' -ContentType 'application/json' -Body '{"message":"Are we meeting at the library tomorrow evening?"}'
```

Example response

```json
{
  "label": "Ham",
  "confidence": 98.32,
  "keywords": []
}
```

Confidence is the model score for this individual prediction, expressed as a percentage. Invalid messages return HTTP 400, oversized inputs 413, unsupported content types 415 and rate-limited requests 429.

## Privacy and deployment

- Flask processes the submitted text without writing message history to disk. The browser keeps the last 20 previews of up to 60 characters each in tab session storage. Use **Clear history** and clear the message field before sharing a device.
- The web service exposes no public history or retraining route.
- Gunicorn runs the Flask app on Render. Production requires a private `REDIS_URL` for prediction counters. Limits are 20 requests per minute and 100 per hour per observed IP. Proxy configuration determines which client address the app sees.
- See [deployment and security settings](SECURITY-SETUP.md) for build commands, Redis configuration and trusted proxy settings.

<details>
<summary>Earlier interface screenshots</summary>

[Spam result](screenshots/Screenshot%202026-05-04%20114820.png) · [Ham result](screenshots/Screenshot%202026-05-04%20114832.png) · [Light mode](screenshots/Screenshot%202026-05-04%20114901.png) · [Empty state](screenshots/Screenshot%202026-05-04%20114924.png)

</details>

## Team

B.Tech project at GLA University, Mathura (2025–26)

Aaryan Rawal · Aditya Kumar · Aryan Prakash · Ram Prakash Pandey
