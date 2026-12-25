import argparse, hashlib, json, pickle, sys
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.svm import LinearSVC
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ml.prep import clean
from ml.data_fetcher import load_dataset, dataset_meta
MODEL = ROOT / "model"
CACHE = ROOT / "data" / "spam_cache.csv"
SEED = 42
def prepare(df):
    df = df[["message", "label"]].copy()
    raw = len(df)
    df["label"] = df.label.replace({"spam": 1, "ham": 0})
    df["label"] = pd.to_numeric(df.label, errors="raise")
    if not df.label.isin([0, 1]).all():
        raise ValueError("Unexpected label")
    df["label"] = df.label.astype(int)
    df = df.drop_duplicates().copy()
    unique = len(df)
    df["text"] = df.message.apply(clean)
    df = df[df.text != ""]
    nonempty = len(df)
    conflicts = df.groupby("text").label.transform("nunique") > 1
    df = df[~conflicts].drop_duplicates("text").sort_values("text").reset_index(drop=True)
    digest = hashlib.sha256(df[["text","label"]].to_csv(index=False,lineterminator="\n").encode()).hexdigest()
    stats = dict(rows=raw, exact_duplicates=raw-unique, empty=unique-nonempty, conflicting_rows=int(conflicts.sum()), normalized_duplicates=nonempty-int(conflicts.sum())-len(df), usable=len(df), cleaned_sha256=digest)
    train, test = train_test_split(df, test_size=0.2, random_state=SEED, stratify=df.label)
    if set(train.text) & set(test.text):
        raise ValueError("Overlapping splits")
    stats.update(train=len(train), test=len(test), test_spam=int(test.label.sum()), seed=SEED)
    return train, test, stats
def models():
    return {"Complement Naive Bayes": ComplementNB(), "Logistic Regression": LogisticRegression(max_iter=1000, random_state=SEED, class_weight="balanced", C=5.0), "Linear SVM": LinearSVC(random_state=SEED, max_iter=3000, class_weight="balanced", C=1.0)}
def vectorizer():
    return TfidfVectorizer(ngram_range=(1,2), max_features=10000, sublinear_tf=True, min_df=2, strip_accents="unicode")
def metrics(y, pred):
    p,r,f,_ = precision_recall_fscore_support(y,pred,average="binary",zero_division=0)
    return {k:float(v) for k,v in zip(("accuracy","spam_precision","spam_recall","spam_f1"),(accuracy_score(y,pred),p,r,f))}
def compare(train):
    scores = {name:[] for name in models()}
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    for a,b in folds.split(train.text,train.label):
        vec = vectorizer()
        x = vec.fit_transform(train.text.iloc[a])
        val = vec.transform(train.text.iloc[b])
        for name,model in models().items():
            model.fit(x,train.label.iloc[a])
            scores[name].append(metrics(train.label.iloc[b],model.predict(val)))
    return {name:{k:sum(row[k] for row in rows)/len(rows) for k in rows[0]} for name,rows in scores.items()}
def evaluate(model,vec,test):
    pred = model.predict(vec.transform(test.text))
    return {**metrics(test.label,pred),"confusion_matrix_ham_spam":confusion_matrix(test.label,pred,labels=[0,1]).tolist()}
def run(force_remote=False):
    if force_remote or not CACHE.exists():
        df = load_dataset(force_remote=force_remote)
        source = dataset_meta().get("source","dataset loader")
    else:
        df = pd.read_csv(CACHE, keep_default_na=False)
        source = "data/spam_cache.csv"
    train,test,stats = prepare(df)
    scores = compare(train)
    winner = max(scores,key=lambda name:scores[name]["spam_f1"])
    vec = vectorizer()
    model = models()[winner].fit(vec.fit_transform(train.text),train.label)
    result = evaluate(model,vec,test)
    meta = dict(trained_at=datetime.now(timezone.utc).isoformat(),best_model=winner,accuracy=round(result["accuracy"]*100,2),all_scores={k:round(v["accuracy"]*100,2) for k,v in scores.items()},dataset_meta=dict(source=source,**stats),selection="5-fold mean spam F1 on training partition",all_scores_scope="Mean validation accuracy (%)",validation=scores,test=result,sklearn=sklearn.__version__)
    MODEL.mkdir(exist_ok=True)
    for name,obj in [("model.pkl",model),("vec.pkl",vec)]:
        (MODEL/name).write_bytes(pickle.dumps(obj))
    report = json.dumps(meta,indent=2)
    (MODEL/"train_meta.json").write_text(report,encoding="utf-8")
    print(report)
    return result["accuracy"]
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force-remote",action="store_true")
    run(parser.parse_args().force_remote)
