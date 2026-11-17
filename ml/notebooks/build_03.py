"""Builds 03_ensembles_xai.ipynb (Unit III). Run once; then open the notebook.

.venv/bin/python ml/notebooks/build_03.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace ml/notebooks/03_ensembles_xai.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 03 · Ensembles, Hyperparameter Tuning and Explainable AI (Unit III)
- **Part A**: can a team of models beat our best single model for **Model 1** (will forget)?
- **Part B**: how to find the best settings: grid, random and Bayesian search.
- **Part C**: **Model 2: will the student skip the app tomorrow?** and **why** (SHAP, LIME),
  so we can show the student their own habit, not just a number.
""")
code("""
import sys, time, warnings, logging
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
import features as F
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, f1_score, recall_score, precision_score, accuracy_score

sns.set_theme(style="whitegrid", palette="deep")
df = F.forget_features(F.load("reviews"))
train, test = F.group_split(df)
cols = F.FORGET_NUM + F.FORGET_BIN + F.FORGET_CAT
X_train, y_train, X_test, y_test = train[cols], train.forgot, test[cols], test.forgot
print(X_train.shape, X_test.shape)

results = []
def evaluate(name, model, X_tr=X_train, y_tr=y_train):
    t0 = time.time(); model.fit(X_tr, y_tr); secs = time.time() - t0
    p = model.predict_proba(X_test)[:, 1]; pred = (p >= 0.5).astype(int)
    row = dict(model=name, accuracy=accuracy_score(y_test, pred), precision=precision_score(y_test, pred),
               recall=recall_score(y_test, pred), f1=f1_score(y_test, pred), roc_auc=roc_auc_score(y_test, p), train_sec=secs)
    results[:] = [r for r in results if r["model"] != name] + [row]
    return pd.DataFrame([row]).round(3)
""")

md("""
# Part A · Ensemble methods
## A1. Why can a team reduce error?
If several models make **different** mistakes, a majority vote cancels many of them out.
Example: 3 independent models, each right 70% of the time. The vote is right when at least 2 are right:
""")
code("""
from math import comb
for n in [1, 3, 5, 11, 25]:
    p = sum(comb(n, k) * 0.7**k * 0.3**(n - k) for k in range(n // 2 + 1, n + 1))
    print(f"{n:>2} independent models at 70% -> majority vote right {p:.1%}")
""")
md("""
Real models are not fully independent, so the gain is smaller, but the idea holds.
Error = **bias** (too simple, misses the pattern) + **variance** (too jumpy, changes with the data) + noise.
- **Bagging** mainly cuts **variance** (average many deep, jumpy trees).
- **Boosting** mainly cuts **bias** (each small tree fixes the mistakes of the ones before).
- **Stacking** lets a final model learn **how much to trust** each base model.

Starting point: the best single model from notebook 02.
""")
code("""
from sklearn.tree import DecisionTreeClassifier
evaluate("Single tree (depth 6)", make_pipeline(F.forget_preprocessor(),
         DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, random_state=42)))
evaluate("Single deep tree (no limit)", make_pipeline(F.forget_preprocessor(), DecisionTreeClassifier(random_state=42)))
pd.DataFrame(results).round(3)
""")

md("""
## A2. Bagging
Train many trees, each on a **random bootstrap sample** of the rows, then average.
**Random Forest** = bagging + each split looks at a random subset of features (trees differ even more).
""")
code("""
from sklearn.ensemble import BaggingClassifier, RandomForestClassifier
display(evaluate("Bagging (50 deep trees)", make_pipeline(F.forget_preprocessor(),
        BaggingClassifier(DecisionTreeClassifier(), n_estimators=50, n_jobs=-1, random_state=42))))
display(evaluate("Random Forest", make_pipeline(F.forget_preprocessor(),
        RandomForestClassifier(n_estimators=300, min_samples_leaf=20, n_jobs=-1, random_state=42))))
""")
md("""One deep tree overfits badly (AUC about 0.69). Averaging 50 of them jumps to about 0.84: that is the **variance going down**.
Random Forest adds random feature choice and `min_samples_leaf`, and passes the best single tree.""")

md("""
## A3. Boosting
Trees are trained **one after another**; each new tree focuses on the rows the team still gets wrong.
- **AdaBoost**: gives more weight to the misclassified rows.
- **Gradient Boosting**: each tree predicts the remaining error (the gradient).
- **HistGradientBoosting**: the fast version for large data (bins the numbers first).
""")
code("""
from sklearn.ensemble import AdaBoostClassifier, GradientBoostingClassifier, HistGradientBoostingClassifier
display(evaluate("AdaBoost", make_pipeline(F.forget_preprocessor(), AdaBoostClassifier(n_estimators=200, random_state=42))))
display(evaluate("Gradient Boosting", make_pipeline(F.forget_preprocessor(),
        GradientBoostingClassifier(n_estimators=200, max_depth=3, random_state=42))))
display(evaluate("HistGradientBoosting", make_pipeline(F.forget_preprocessor(),
        HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=42))))
""")

md("""
## A4. Stacking
Base models: logistic regression, a tree and naive Bayes (they make different kinds of mistakes).
A final logistic regression learns from their **cross-validated** predictions how to combine them.
""")
code("""
from sklearn.ensemble import StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
stack = StackingClassifier(
    estimators=[("logreg", LogisticRegression(max_iter=2000)),
                ("tree", DecisionTreeClassifier(max_depth=6, min_samples_leaf=50, random_state=42)),
                ("nb", GaussianNB())],
    final_estimator=LogisticRegression(), cv=5, n_jobs=-1)
display(evaluate("Stacking (LR + tree + NB)", make_pipeline(F.forget_preprocessor(), stack)))
print("how much the final model trusts each base model:",
      {n: round(float(w), 2) for n, w in zip(["logreg", "tree", "nb"], stack.final_estimator_.coef_[0])})
""")

md("## A5. Comparison")
code("""
table = pd.DataFrame(results).set_index("model").sort_values("roc_auc", ascending=False).round(3)
display(table.style.background_gradient(cmap="Greens", subset=["f1", "roc_auc"]).format(precision=3))
ax = table.roc_auc.sort_values().plot.barh(xlim=(table.roc_auc.min() - 0.02, table.roc_auc.max() + 0.01), color="tab:green")
ax.set_title("ROC-AUC: single trees vs ensembles"); plt.show()
""")

md("""
# Part B · Hyperparameter tuning
**Parameters** are learned from data (tree splits). **Hyperparameters** are set by us before training
(number of trees, depth, learning rate). Defaults are rarely best, so we search.

Rules: tune with **cross-validation on the training data only** and split folds **by student**
(GroupKFold), then check the winner once on the test set. To keep it fast we tune on 30k rows.
""")
code("""
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, GroupKFold, cross_val_score
from scipy.stats import loguniform, randint

sub = train.sample(30000, random_state=0)
Xs, ys, groups = sub[cols], sub.forgot, sub.student_id
cv = GroupKFold(n_splits=3)
pipe = make_pipeline(F.forget_preprocessor(), HistGradientBoostingClassifier(random_state=42))
tuning = []
""")
md("## B1. Grid search: try every combination (3 x 3 x 2 = 18 settings x 3 folds)")
code("""
grid = {"histgradientboostingclassifier__learning_rate": [0.03, 0.1, 0.3],
        "histgradientboostingclassifier__max_depth": [3, 6, None],
        "histgradientboostingclassifier__min_samples_leaf": [20, 100]}
t0 = time.time()
gs = GridSearchCV(pipe, grid, cv=cv, scoring="roc_auc", n_jobs=-1).fit(Xs, ys, groups=groups)
tuning.append(dict(method="Grid search", tries=len(gs.cv_results_["params"]), best_cv_auc=gs.best_score_, seconds=time.time() - t0))
print("best:", {k.split("__")[1]: v for k, v in gs.best_params_.items()}, "| CV AUC", round(gs.best_score_, 4))
""")
md("## B2. Random search: try 18 random combinations from wider ranges")
code("""
dist = {"histgradientboostingclassifier__learning_rate": loguniform(0.01, 0.5),
        "histgradientboostingclassifier__max_depth": randint(2, 12),
        "histgradientboostingclassifier__min_samples_leaf": randint(10, 300),
        "histgradientboostingclassifier__l2_regularization": loguniform(1e-4, 10)}
t0 = time.time()
rs = RandomizedSearchCV(pipe, dist, n_iter=18, cv=cv, scoring="roc_auc", n_jobs=-1, random_state=42).fit(Xs, ys, groups=groups)
tuning.append(dict(method="Random search", tries=18, best_cv_auc=rs.best_score_, seconds=time.time() - t0))
print("best:", {k.split("__")[1]: round(float(v), 4) if isinstance(v, float) else int(v) for k, v in rs.best_params_.items()},
      "| CV AUC", round(rs.best_score_, 4))
""")
md("""
## B3. Bayesian optimization (Optuna)
Grid and random search do not learn from earlier tries. Bayesian optimization **does**:
it builds a model of "which settings look promising" and tries those next (Optuna uses TPE).
""")
code("""
import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)

def objective(trial):
    p = make_pipeline(F.forget_preprocessor(), HistGradientBoostingClassifier(
        learning_rate=trial.suggest_float("learning_rate", 0.01, 0.5, log=True),
        max_depth=trial.suggest_int("max_depth", 2, 12),
        min_samples_leaf=trial.suggest_int("min_samples_leaf", 10, 300),
        l2_regularization=trial.suggest_float("l2_regularization", 1e-4, 10, log=True),
        random_state=42))
    return cross_val_score(p, Xs, ys, groups=groups, cv=cv, scoring="roc_auc", n_jobs=-1).mean()

t0 = time.time()
study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
study.optimize(objective, n_trials=18)
tuning.append(dict(method="Bayesian (Optuna)", tries=18, best_cv_auc=study.best_value, seconds=time.time() - t0))
print("best:", {k: round(v, 4) for k, v in study.best_params.items()}, "| CV AUC", round(study.best_value, 4))

vals = [t.value for t in study.trials]
plt.plot(vals, "o", alpha=0.5, label="each try"); plt.plot(np.maximum.accumulate(vals), label="best so far")
plt.xlabel("try"); plt.ylabel("CV ROC-AUC"); plt.legend(); plt.title("Optuna learns where to look"); plt.show()
""")
code("""
display(pd.DataFrame(tuning).set_index("method").round(4))
best = make_pipeline(F.forget_preprocessor(), HistGradientBoostingClassifier(**study.best_params, random_state=42))
evaluate("HistGB tuned (Optuna)", best)
print("final check on the test set:")
pd.DataFrame(results).set_index("model").loc[["HistGradientBoosting", "HistGB tuned (Optuna)"]].round(4)
""")
md("""
All three searches end at almost the same CV score, and the tuned model equals the default on the test set.
That is a real and common result: when the data is clean and the model is strong, defaults are already good.
Bayesian search shines when one try is **expensive** (big data, many hyperparameters), because it wastes fewer tries.
Always compare with the default before celebrating.
""")

md("""
# Part C · Model 2: will the student skip tomorrow? (+ Explainable AI)
One row per student per day, using only what the app knows **at the end of today**
(activity, streak, pending revisions, late night...). Hidden traits like "discipline" are **not** given:
the model must discover habits from behaviour.
""")
code("""
students = F.load("students")
sk = F.skip_features(F.load("daily"), students)
s_train, s_test = F.group_split(sk)
s_cols = F.SKIP_NUM + F.SKIP_BIN + F.SKIP_CAT
Xs_tr, ys_tr, Xs_te, ys_te = s_train[s_cols], s_train.skip_tomorrow, s_test[s_cols], s_test.skip_tomorrow
print(Xs_tr.shape, Xs_te.shape, "| skip rate", round(ys_tr.mean(), 3))

skip_model = make_pipeline(F.skip_preprocessor(), GradientBoostingClassifier(n_estimators=250, max_depth=3,
                           learning_rate=0.05, random_state=42)).fit(Xs_tr, ys_tr)
p_skip = skip_model.predict_proba(Xs_te)[:, 1]
base = roc_auc_score(ys_te, Xs_te.active_last7.rsub(1))
print(f"Model 2 ROC-AUC {roc_auc_score(ys_te, p_skip):.3f}  (simple rule '1 - active share last 7 days': {base:.3f})")
print(f"F1 {f1_score(ys_te, p_skip >= 0.5):.3f} | recall {recall_score(ys_te, p_skip >= 0.5):.3f} | precision {precision_score(ys_te, p_skip >= 0.5):.3f}")
""")
md("""
Skipping depends a lot on mood, exams and luck, so a perfect score is impossible. The model still
beats the simple rule, and what matters more for us is **why**, which comes next.
""")

md("""
## C1. Need for Explainable AI
A boosted model is a **black box**: 250 trees. If we only tell a student "73% chance you skip",
they cannot act on it, and they should not trust it blindly. Explanations let us:
- show the student **which habit** drives the risk (actionable),
- check the model learned **sensible** things (trust), not shortcuts,
- debug and be fair (same quality for every branch).

| | Global interpretability | Local interpretability |
|---|---|---|
| Question | How does the model work **overall**? | Why **this** prediction for **this** student today? |
| Tools here | feature importance, permutation importance, SHAP summary | SHAP waterfall, LIME |
""")

md("## C2. Global: feature importance")
code("""
from sklearn.inspection import permutation_importance
gb = skip_model[-1]; names = skip_model[0].get_feature_names_out()
imp = pd.Series(gb.feature_importances_, index=names).sort_values()

perm = permutation_importance(skip_model, Xs_te, ys_te, scoring="roc_auc", n_repeats=5, random_state=0, n_jobs=-1)
pimp = pd.Series(perm.importances_mean, index=s_cols).sort_values()

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
imp.tail(10).plot.barh(ax=ax[0], title="Built-in importance (how often a feature splits)")
pimp.tail(10).plot.barh(ax=ax[1], color="tab:orange", title="Permutation importance (AUC lost when shuffled)")
plt.tight_layout(); plt.show()
""")
md("Built-in importance is fast but can favour features with many values. Permutation importance works for **any** model.")

md("""
## C3. SHAP (SHapley Additive exPlanations)
From game theory: the prediction is a "prize" shared fairly among the features.
Each feature gets a SHAP value = how much it pushed **this** prediction up (towards skip) or down.
Sum of all SHAP values + the average prediction = the model's output (in log-odds).
""")
code("""
import shap
Xte_enc = pd.DataFrame(skip_model[0].transform(Xs_te), columns=names)
explainer = shap.TreeExplainer(gb)
sv = explainer(Xte_enc.sample(2000, random_state=0))
shap.plots.beeswarm(sv, max_display=12, show=False)
plt.title("SHAP summary (global): red = high value, right = pushes towards SKIP"); plt.tight_layout(); plt.show()
""")
md("""
How to read it: each dot is one student-day; right = pushes towards skip.
- `active_last7`: low values (blue) on the right: **students who came rarely this week tend to skip**.
- `late_night_today`: red dots on the right: **a late night today means a likely skip tomorrow**.
- `tomorrow_weekend`: red on the right: **weekends are slippery**.

**Trust check:** `year` shows a small effect, but our simulation never used year for skipping.
The model picked up a little noise. SHAP helps us catch this, so we could drop `year` before going live.
""")
code("""
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
shap.plots.scatter(sv[:, "pending_over_cap"], ax=ax[0], show=False)
shap.plots.scatter(sv[:, "active_last7"], ax=ax[1], show=False)
plt.tight_layout(); plt.show()
""")

md("## C4. Local: one student, one evening")
code("""
s_test["p_skip"] = p_skip
pick = s_test[(s_test.active_today == 1) & (s_test.p_skip > 0.6) & (s_test.late_night_today == 1)].index[0]
row = s_test.loc[pick]
print(f"student {row.student_id}, {row.date}: skip risk {row.p_skip:.0%} | really skipped next day: {bool(row.skip_tomorrow)}")
one = explainer(Xte_enc.loc[[pick]])
shap.plots.waterfall(one[0], max_display=8, show=False)
plt.title("Why this student may skip tomorrow (SHAP waterfall)"); plt.tight_layout(); plt.show()
""")

md("""
## C5. LIME (Local Interpretable Model-agnostic Explanations)
LIME makes small random changes around this one row, watches how the black box reacts,
and fits a tiny **linear model** that is easy to read. It works for any model (model-agnostic).
""")
code("""
from lime.lime_tabular import LimeTabularExplainer
Xtr_enc = skip_model[0].transform(Xs_tr)
lime_exp = LimeTabularExplainer(Xtr_enc, feature_names=list(names), class_names=["comes", "skips"],
                                discretize_continuous=True, random_state=0)
le = lime_exp.explain_instance(Xte_enc.loc[pick].values, gb.predict_proba, num_features=6)
le.as_pyplot_figure(); plt.title("LIME: local explanation for the same student"); plt.tight_layout(); plt.show()
""")
code("""
shap_top = pd.Series(one.values[0], index=names).abs().sort_values(ascending=False).head(5).index.tolist()
import re
def lime_feature(rule):   # "0.00 < streak <= 1.00" -> "streak"
    return max((n for n in names if re.search(rf"(^|\\s){re.escape(n)}(\\s|$)", rule)), key=len)
lime_top = [lime_feature(rule) for rule, _ in le.as_list()[:5]]
print("SHAP top 5:", shap_top); print("LIME top 5:", lime_top)
print("agree on:", sorted(set(shap_top) & set(lime_top)))
""")

md("""
## C6. Turning the explanation into a message for the student
This is the point of XAI in our app: the student sees **one simple habit tip**, not a chart.
""")
code("""
TIPS = {
    "pending_over_cap": ("Your revision pile is bigger than your daily limit.", "Do just 2 tomorrow. A small win keeps the streak."),
    "late_night_today": ("You studied late tonight. Late nights usually mean a skipped next day.", "Set a 10-min plan for tomorrow evening."),
    "active_last7": ("You came only a few days this week.", "Open the app for 5 minutes tomorrow, that is enough."),
    "days_since_active": ("It has been a few days since your last revision.", "One problem today restarts your memory."),
    "streak": ("Your streak is short, so the habit is still fragile.", "Day 3 is the hardest. Show up tomorrow."),
    "tomorrow_weekend": ("Tomorrow is the weekend, when most students slip.", "Revise 1 problem with your morning tea."),
    "forgot_share": ("Many problems slipped today. That can feel bad.", "Forgetting is normal. Tomorrow's revision fixes it."),
}
def habit_tip(shap_row, names):
    push = pd.Series(shap_row, index=names)
    for feat in push.sort_values(ascending=False).index:
        if push[feat] > 0 and feat in TIPS:
            return TIPS[feat]
    return ("You are on track.", "See you tomorrow!")

why, act = habit_tip(one.values[0], names)
print(f"🟠 Skip risk tomorrow: {row.p_skip:.0%}\\n   Why: {why}\\n   Try: {act}")
""")

md("""
## C7. Model transparency and trustworthiness
Before showing this to real students we check:
1. **Calibration**: when the model says 70%, do about 70% really skip? (otherwise the % misleads)
2. **Fairness**: is the model equally good for every branch?
3. **Sensible signals**: SHAP shows backlog, late nights and recent activity, all things a mentor would name.
""")
code("""
from sklearn.calibration import CalibrationDisplay
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
CalibrationDisplay.from_predictions(ys_te, p_skip, n_bins=10, ax=ax[0], name="Model 2")
ax[0].set_title("Calibration (close to the diagonal = honest %)")
by_branch = s_test.groupby("branch").apply(lambda g: roc_auc_score(g.skip_tomorrow, g.p_skip))
by_branch.plot.bar(ax=ax[1], color="tab:purple", ylim=(0.5, by_branch.max() + 0.05), title="ROC-AUC per branch (fairness check)")
plt.tight_layout(); plt.show()
""")
md("""
**Model card (short)**
| | |
|---|---|
| Purpose | Nudge a student who is likely to skip tomorrow, with one habit tip |
| Data | Simulated students (same columns as the real app); retrain on real data before trusting it |
| Not used | Name, email, gender, any personal data; hidden traits |
| Limits | Cannot see exams, illness or mood; a nudge, never a punishment |
| Human check | Tips are fixed sentences written by us; the model only picks which one |

## Summary
- **Ensembles**: bagging rescues the overfitting deep tree (0.69 -> 0.84); boosting and random forest
  give the best AUC (0.854 -> 0.859). A small gain, because the depth-6 tree was already good.
- **Tuning**: grid, random and Bayesian search all reach about the same score; the defaults were already near the best.
- **Model 2** predicts skipping better than a simple rule, and **SHAP/LIME** turn it into a personal,
  actionable tip. Calibration and per-branch checks make it trustworthy.

**Next: `04_regression.ipynb`**: Model 3, how many minutes a revision will take.
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = Path(__file__).with_name("03_ensembles_xai.ipynb")
nbf.write(nb, out)
print("wrote", out)
