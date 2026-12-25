# SpamShield security update
Extract this patch over the existing SpamShield repository. Keep the rest of the project, including the trained model and vectorizer. Restart the server after updating. The old history.csv is ignored and left untouched. Remove it privately if you no longer need those records.
## Local check on Windows
Run these commands from the project root with your existing virtual environment. Use a fresh shell with no production Redis variables for local tests.
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m app.app
```
Open http://127.0.0.1:5000 in two independently opened tabs. Analyse a message in one tab and refresh it. The other tab should stay empty. A duplicated tab or a browser restoring a closed session may retain previews. Use Clear history and clear the input on a shared computer.
## Public deployment
Use the project root as the working directory. Use Python 3.12 with the bundled scikit-learn 1.8.0 model. Only load trusted model files. Set REDIS_URL as a private environment variable on the host. Use a private Redis connection or a TLS URL from the provider. Never commit credentials.
Use these build and start commands respectively.
```sh
python -m pip install -r requirements.txt && python -m nltk.downloader -d ./nltk_data stopwords wordnet punkt_tab averaged_perceptron_tagger_eng
```
```sh
NLTK_DATA="$PWD/nltk_data" gunicorn --workers 1 --threads 2 --timeout 120 --bind 0.0.0.0:$PORT wsgi:app
```
Use /health for a process check. Verify a sample classification separately. Redis stores rate counters keyed by client IP. Local development without Redis uses process memory. Production refuses to start without REDIS_URL. The prediction quota is 20 per minute and 100 per hour per observed IP. Leave TRUSTED_PROXY_HOPS at its default of 0 for direct traffic. For a reverse proxy, confirm how many trusted proxies append the client address and restrict direct access before setting the count. Otherwise visitors may share a quota or supply a false address.
## Data handling
Predictions send the message to Flask for processing. Keep request-body logging off at the hosting provider and any monitoring services. The app keeps up to 20 previews of 60 characters in session storage. There is no server history or public retraining endpoint. To retrain offline run python -m ml.train and python -m ml.eval in a trusted local copy, then publish the matching model, vectorizer and metadata together and restart the service.
