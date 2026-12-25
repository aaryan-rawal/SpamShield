import json, pickle, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ml.train import ROOT, MODEL, CACHE, prepare, evaluate
def run():
    meta = json.loads((MODEL/"train_meta.json").read_text(encoding="utf-8"))
    _,test,stats = prepare(pd.read_csv(CACHE,keep_default_na=False))
    if stats["cleaned_sha256"] != meta["dataset_meta"]["cleaned_sha256"]:
        raise ValueError("Dataset or preprocessing changed. Restore the original cache or retrain.")
    model,vec = [pickle.loads((MODEL/name).read_bytes()) for name in ("model.pkl","vec.pkl")]
    result = evaluate(model,vec,test)
    if result != meta["test"]:
        raise ValueError("Saved model results differ from the evaluation report.")
    ConfusionMatrixDisplay.from_predictions(test.label,model.predict(vec.transform(test.text)),labels=[0,1],display_labels=["Ham","Spam"],cmap="Blues",colorbar=False)
    plt.title(f"SpamShield | {meta['best_model']} | {len(test)} test messages")
    plt.tight_layout()
    plt.savefig(ROOT/"confusion_matrix.png",dpi=150)
    plt.close()
    print(json.dumps(result,indent=2))
if __name__ == "__main__":
    run()
