"""Builds 02_classification.ipynb (Unit II). Run once; then open the notebook.

.venv/bin/python ml/notebooks/build_02.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace ml/notebooks/02_classification.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 02 · Classification with scikit-learn (Unit II)
**Model 1: Will the student forget this problem today?**

If we know which due problems a student is likely to forget, the app can put them **first**
in today's list, and the student saves them before they fade.
""")

md("""
## 1. Overview of classification
Classification = predict a **category** (here 2 classes: `1 = forgot`, `0 = remembered or partly`).
The model learns from 89k past revisions and outputs a **probability** of forgetting.

Every model below is a scikit-learn **Pipeline**: `preprocessing -> model`, so scaling and
encoding are learned on the training data only.
""")
code("""
import sys, time, warnings
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
import features as F
from sklearn.pipeline import make_pipeline
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
                             confusion_matrix, ConfusionMatrixDisplay, RocCurveDisplay, classification_report)

sns.set_theme(style="whitegrid", palette="deep")
df = F.forget_features(F.load("reviews"))
train, test = F.group_split(df)
cols = F.FORGET_NUM + F.FORGET_BIN + F.FORGET_CAT
X_train, y_train = train[cols], train[F.FORGET_TARGET]
X_test, y_test = test[cols], test[F.FORGET_TARGET]
print(f"train {X_train.shape} | test {X_test.shape} | forget rate train {y_train.mean():.3f}, test {y_test.mean():.3f}")
""")

md("""
## 2. Evaluation metrics (in our words)
| Term | Meaning here |
|---|---|
| **TP** | we said "will forget" and they forgot ✅ |
| **FN** | we said "safe" but they forgot ❌ (worst: the problem fades) |
| **FP** | we said "will forget" but they remembered (small cost: one extra early revision) |
| **Accuracy** | share of all predictions that are right |
| **Precision** | of all "will forget" warnings, how many were right |
| **Recall** | of all real forgets, how many we caught |
| **F1** | balance of precision and recall |
| **ROC-AUC** | how well the model ranks risky above safe (0.5 = coin toss, 1.0 = perfect) |

**Recall matters most for us**: a missed forget costs more than an extra revision.
""")
code("""
results, fitted = [], {}

def evaluate(name, model, X_tr=X_train, y_tr=y_train):
    t0 = time.time()
    model.fit(X_tr, y_tr)
    secs = time.time() - t0
    pred = model.predict(X_test)
    score = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X_test)
    row = {"model": name, "accuracy": accuracy_score(y_test, pred), "precision": precision_score(y_test, pred),
           "recall": recall_score(y_test, pred), "f1": f1_score(y_test, pred),
           "roc_auc": roc_auc_score(y_test, score), "train_sec": secs}
    results[:] = [r for r in results if r["model"] != name] + [row]
    fitted[name] = (model, score)
    return pd.DataFrame([row]).round(3)
""")

md("""
## 3. Baselines (is ML even needed?)
1. **Dummy**: always says "remembered". High accuracy, zero recall. This is why accuracy alone lies.
2. **Simple rule**: "will forget if the revision is late (`overdue_ratio > 1.5`) or the box is 0".
A real model must beat both.
""")
code("""
from sklearn.dummy import DummyClassifier
display(evaluate("Dummy (always remember)", DummyClassifier(strategy="most_frequent")))

rule_pred = ((X_test.overdue_ratio > 1.5) | (X_test.box_before == 0)).astype(int)
rule = {"model": "Simple rule", "accuracy": accuracy_score(y_test, rule_pred), "precision": precision_score(y_test, rule_pred),
        "recall": recall_score(y_test, rule_pred), "f1": f1_score(y_test, rule_pred),
        "roc_auc": roc_auc_score(y_test, rule_pred), "train_sec": 0.0}
results.append(rule)
pd.DataFrame([rule]).round(3)
""")

md("""
## 4. Perceptron
The simplest neural unit: a weighted sum of features; if it is above 0, say "forgot".
It learns by nudging the weights after every mistake. It gives no probability, only a score.
""")
code("""
from sklearn.linear_model import Perceptron, SGDClassifier
evaluate("Perceptron", make_pipeline(F.forget_preprocessor(), Perceptron(class_weight="balanced", random_state=42)))
""")
md("""
The plain perceptron is the weakest linear model here. It only stops changing when every
row is right, which never happens (the classes overlap), so its weights keep jumping and
the final weights depend on the last few rows it saw.
**Fix: the averaged perceptron** keeps the average of all the weights it went through.
""")
code("""
evaluate("Averaged Perceptron", make_pipeline(F.forget_preprocessor(),
         SGDClassifier(loss="perceptron", average=True, class_weight="balanced", random_state=42)))
""")

md("""
## 5. Logistic Regression
Like the perceptron, but squashes the score into a probability (0 to 1) with the sigmoid curve.
Easy to read: each weight says how much a feature pushes towards "forgot".
""")
code("""
from sklearn.linear_model import LogisticRegression
logreg = make_pipeline(F.forget_preprocessor(), LogisticRegression(max_iter=2000, class_weight="balanced"))
display(evaluate("Logistic Regression", logreg))

names = logreg[0].get_feature_names_out()
coef = pd.Series(logreg[-1].coef_[0], index=names).sort_values()
pd.concat([coef.head(6), coef.tail(6)]).plot.barh(color=["tab:green"] * 6 + ["tab:red"] * 6,
    title="Logistic weights: green = helps remember, red = pushes to forget")
plt.show()
""")

md("""
## 6. k-Nearest Neighbors (KNN)
To judge a new revision, find the **k most similar past revisions** and take a vote.
No training, but slow at prediction time, and it needs scaled features.
We train it on 20k rows to keep it fast, and pick k by trying a few values.
""")
code("""
from sklearn.neighbors import KNeighborsClassifier
sub = X_train.sample(20000, random_state=42).index
for k in [5, 25, 75]:
    m = make_pipeline(F.forget_preprocessor(), KNeighborsClassifier(n_neighbors=k))
    m.fit(X_train.loc[sub], y_train.loc[sub])
    print(f"k={k:>3}  ROC-AUC = {roc_auc_score(y_test, m.predict_proba(X_test)[:, 1]):.3f}")
""")
code("""
evaluate("KNN (k=75)", make_pipeline(F.forget_preprocessor(), KNeighborsClassifier(n_neighbors=75)),
         X_train.loc[sub], y_train.loc[sub])
""")
md("KNN predicts only 0/1 at the default 0.5 cut, so with an imbalanced label its recall is low. Section 11 fixes this with a better threshold.")

md("""
## 7. Decision Tree
A flowchart of yes/no questions ("is the box 0?", "is it more than 2x late?").
Easy to explain to a student. Too deep = memorises the training data (overfitting), so we limit the depth.
""")
code("""
from sklearn.tree import DecisionTreeClassifier, plot_tree
for depth in [3, 6, 12, None]:
    m = make_pipeline(F.forget_preprocessor(), DecisionTreeClassifier(max_depth=depth, min_samples_leaf=50, class_weight="balanced", random_state=42)).fit(X_train, y_train)
    print(f"depth={str(depth):>4}  train AUC {roc_auc_score(y_train, m.predict_proba(X_train)[:, 1]):.3f}"
          f"  test AUC {roc_auc_score(y_test, m.predict_proba(X_test)[:, 1]):.3f}")
""")
md("""Deeper tree: train AUC goes up, test AUC goes down. That is **overfitting**. We keep depth 6.\n\nWe also set `min_samples_leaf=50`: without it the tree made a tiny leaf from a few midnight revisions and said \"0% risk\" for a problem 23 days late. A leaf needs at least 50 examples to be trusted.""")
code("""
tree = make_pipeline(F.forget_preprocessor(), DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, class_weight="balanced", random_state=42))
display(evaluate("Decision Tree (depth 6)", tree))
plt.figure(figsize=(18, 6))
plot_tree(tree[-1], max_depth=2, feature_names=tree[0].get_feature_names_out(), class_names=["remember", "forgot"],
          filled=True, impurity=False, fontsize=9)
plt.title("Top of the tree (first 3 questions)"); plt.show()
""")

md("""
## 8. Support Vector Machine (SVM)
Finds the boundary with the **widest gap** between the two classes. The RBF kernel lets the
boundary bend. Training time grows fast with rows, so we train on 10k rows.
""")
code("""
from sklearn.svm import SVC
sub10 = X_train.sample(10000, random_state=1).index
evaluate("SVM (RBF)", make_pipeline(F.forget_preprocessor(), SVC(kernel="rbf", C=1.0, class_weight="balanced")),
         X_train.loc[sub10], y_train.loc[sub10])
""")

md("""
## 9. Naive Bayes
Uses Bayes' rule and assumes features are independent (they are not, so "naive").
Very fast, a good quick baseline, often weaker when features overlap (box, days late and overdue ratio do).
""")
code("""
from sklearn.naive_bayes import GaussianNB
evaluate("Naive Bayes", make_pipeline(F.forget_preprocessor(), GaussianNB()))
""")

md("## 10. Comparison")
code("""
table = pd.DataFrame(results).set_index("model").round(3).sort_values("roc_auc", ascending=False)
display(table.style.background_gradient(cmap="Greens", subset=["recall", "f1", "roc_auc"]).format(precision=3))
""")
code("""
fig, ax = plt.subplots(figsize=(7, 6))
for name, (model, score) in fitted.items():
    if name.startswith("Dummy"): continue
    RocCurveDisplay.from_predictions(y_test, score, name=name, ax=ax)
ax.plot([0, 1], [0, 1], "k--", lw=1); ax.set_title("ROC curves (higher and more to the left = better)")
plt.show()
""")
code("""
show = [n for n in fitted if not n.startswith("Dummy")]
fig, axes = plt.subplots(2, 3, figsize=(15, 9))
for ax, name in zip(axes.ravel(), show):
    ConfusionMatrixDisplay.from_predictions(y_test, fitted[name][0].predict(X_test), ax=ax, colorbar=False,
                                            display_labels=["remember", "forgot"], cmap="Blues")
    ax.set_title(name)
plt.tight_layout(); plt.show()
""")

md("""
## 11. Choosing the threshold
A model gives a probability. The cut-off (default 0.5) decides "warn or not".
We want to **catch at least 80% of forgets**, then pick the cut that keeps precision as high as possible.
""")
code("""
from sklearn.metrics import precision_recall_curve
best_name = table.drop(index=["Simple rule"], errors="ignore").index[0]
model, score = fitted[best_name]
prec, rec, thr = precision_recall_curve(y_test, score)
i = np.where(rec[:-1] >= 0.80)[0][-1]
print(f"best model: {best_name} | threshold {thr[i]:.2f} -> recall {rec[i]:.2f}, precision {prec[i]:.2f}")

plt.plot(thr, prec[:-1], label="precision"); plt.plot(thr, rec[:-1], label="recall")
plt.axvline(thr[i], ls="--", c="gray"); plt.xlabel("threshold"); plt.legend(); plt.title("Precision vs recall")
plt.show()
print(classification_report(y_test, (score >= thr[i]).astype(int), target_names=["remember", "forgot"]))
""")

md("""
## 12. What the student sees
One test student's due list (`result` = what really happened, the model did not see it), sorted by forget risk. The app shows the riskiest first
with a short reason, so the student saves those problems before they fade.
""")
code("""
risk_all = test.assign(risk=model.predict_proba(test[cols])[:, 1])
g = risk_all.groupby(["student_id", "date"]).agg(n=("risk", "size"), forgets=("forgot", "sum"),
                                                 spread=("risk", lambda r: r.max() - r.min()))
sid, day = g[(g.n >= 5) & (g.forgets >= 1)].spread.idxmax()      # a busy day with mixed risk
due = test[(test.student_id == sid) & (test.date == day)].copy()
due["forget_risk"] = model.predict_proba(due[cols])[:, 1].round(2) if hasattr(model, "predict_proba") else np.nan
due["label"] = np.where(due.forget_risk >= 0.6, "🔴 revise first", np.where(due.forget_risk >= 0.35, "🟡 fading", "🟢 safe"))
due.sort_values("forget_risk", ascending=False)[["problem_id", "box_before", "days_since_last", "overdue_ratio",
                                                  "forget_risk", "label", "result"]]
""")

md("""
## 13. Summary
- 6 classifiers + 2 baselines compared on accuracy, precision, recall, F1 and ROC-AUC.
- Accuracy alone is misleading with imbalance (the dummy shows it).
- Linear models (logistic) and the depth-limited tree do well and are easy to explain;
  KNN and SVM are slow on large data; Naive Bayes is fast but weaker.
- A tuned threshold catches 80% of forgets.

**Next: `03_ensembles_xai.ipynb`**: can a team of models (bagging, boosting, stacking) do better,
and **why** does the model think a student will skip tomorrow (SHAP, LIME)?
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = Path(__file__).with_name("02_classification.ipynb")
nbf.write(nb, out)
print("wrote", out)
