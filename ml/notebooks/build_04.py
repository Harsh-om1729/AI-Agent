"""Builds 04_regression.ipynb (Unit IV). Run once; then open the notebook.

.venv/bin/python ml/notebooks/build_04.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace ml/notebooks/04_regression.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 04 · Regression with scikit-learn (Unit IV)
**Model 3: How many minutes will this revision take?**

A tired student at 11 pm thinks "I have 20 minutes". If we know how long each due problem takes,
the app can say **"Today's plan: ~18 min"** or pick only the problems that fit their time.
""")

md("""
## 1. The regression workflow
1. Define the target (`minutes`) and the features known **before** the revision starts
2. Explore the data (EDA)
3. Split by student, fill / remove bad values
4. Start from a **baseline**, then try models from simple to complex
5. Compare with regression metrics, look at the errors (residuals)
6. Use the best model in the app
""")
code("""
import sys, time, warnings
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
import features as F
from sklearn.pipeline import make_pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sns.set_theme(style="whitegrid", palette="deep")
df = F.minutes_features(F.load("reviews"))
print("rows with no minutes (timer did not record):", df.minutes.isna().sum())
df = df.dropna(subset=["minutes"]).reset_index(drop=True)   # we can fill features, never the target
df["afk"] = df.minutes > F.AFK_MINUTES                       # tab left open (known only because data is simulated)
print(df.shape, "| AFK rows:", f"{df.afk.mean():.1%}")
""")

md("## 2. Exploratory data analysis")
code("""
fig, ax = plt.subplots(1, 3, figsize=(16, 4))
sns.histplot(df.minutes, bins=100, ax=ax[0]).set_title("Minutes: long right tail")
sns.histplot(np.log1p(df.minutes), bins=60, ax=ax[1]).set_title("log(1 + minutes): almost bell shaped")
med = df[~df.afk].groupby("diff_num").minutes.median()
ax[2].plot(med.index, med.values, "o-", label="real median")
ax[2].plot([1, 3], [med[1], med[3]], "--", label="straight line")
ax[2].set_xticks([1, 2, 3], ["Easy", "Medium", "Hard"]); ax[2].legend(); ax[2].set_title("Not a straight line")
plt.tight_layout(); plt.show()
""")
code("""
clean = df[~df.afk]
fig, ax = plt.subplots(1, 3, figsize=(16, 4))
sns.boxplot(data=clean, x="box_before", y="minutes", ax=ax[0], showfliers=False).set_title("Higher box -> faster")
sns.boxplot(data=clean, x="mode", y="minutes", ax=ax[1], showfliers=False).set_title("Writing takes longer than a quiz")
sns.regplot(data=clean.sample(3000, random_state=0), x="student_past_minutes", y="minutes",
            scatter_kws=dict(s=6, alpha=0.3), ax=ax[2]).set_title("Slow before -> slow again")
plt.tight_layout(); plt.show()
""")

md("""
## 3. Evaluation metrics
| Metric | Meaning here | Good when |
|---|---|---|
| **MAE** | on average we are off by X minutes | small |
| **MSE** | average of squared errors; big misses count a lot | small |
| **RMSE** | √MSE, back in minutes | small |
| **R²** | share of the variation we explain (0 = no better than the mean, 1 = perfect) | close to 1 |

We **train** on all rows (in real life we cannot tell which ones are AFK), but we **judge** on real
study time only (test rows under 60 min), because that is what the student plans with.
""")
code("""
train, test = F.group_split(df)
cols = F.MINUTES_NUM + F.MINUTES_BIN + F.MINUTES_CAT
X_train, y_train = train[cols], train.minutes
test_clean = test[~test.afk]
X_test, y_test = test_clean[cols], test_clean.minutes
print(f"train {len(X_train)} (with {train.afk.sum()} AFK rows) | test {len(X_test)} clean rows")

results, preds = [], {}
def evaluate(name, model, X_tr=None, y_tr=None):
    X_tr = X_train if X_tr is None else X_tr; y_tr = y_train if y_tr is None else y_tr
    t0 = time.time(); model.fit(X_tr, y_tr); secs = time.time() - t0
    p = np.clip(model.predict(X_test), 0.5, None)
    preds[name] = p
    row = dict(model=name, MAE=mean_absolute_error(y_test, p), RMSE=mean_squared_error(y_test, p) ** 0.5,
               R2=r2_score(y_test, p), train_sec=secs)
    results[:] = [r for r in results if r["model"] != name] + [row]
    return pd.DataFrame([row]).round(3)
""")

md("## 4. Baselines")
code("""
from sklearn.dummy import DummyRegressor
display(evaluate("Baseline: mean", DummyRegressor(strategy="mean")))
display(evaluate("Baseline: median", DummyRegressor(strategy="median")))
diff_med = train[~train.afk].groupby("diff_num").minutes.median()
p = test_clean.diff_num.map(diff_med).values; preds["Rule: median per difficulty"] = p
results.append(dict(model="Rule: median per difficulty", MAE=mean_absolute_error(y_test, p),
                    RMSE=mean_squared_error(y_test, p) ** 0.5, R2=r2_score(y_test, p), train_sec=0))
pd.DataFrame(results).round(3)
""")
md("The **mean** baseline has a negative R²: the AFK rows pull the mean up to ~11 min, far from a normal revision.")

md("""
## 5. Linear regression
Fits `minutes = w1·x1 + w2·x2 + ... + b` by making the **squared** errors as small as possible.
Squared errors make it very sensitive to outliers: one 200-minute row pulls the whole line.
""")
code("""
from sklearn.linear_model import LinearRegression
evaluate("Linear", make_pipeline(F.minutes_preprocessor(), LinearRegression()))
""")

md("""
## 6. RANSAC (RANdom SAmple Consensus)
Perfect for our "tab left open" problem:
1. pick a small random sample, fit a line
2. count the **inliers** (rows close to that line)
3. repeat many times, keep the line with the most inliers, refit on the inliers only

The AFK rows never become inliers, so they cannot pull the line.
""")
code("""
from sklearn.linear_model import RANSACRegressor
one = train.sample(4000, random_state=1)
x1 = one[["diff_num"]].values + np.random.default_rng(0).normal(0, 0.08, (len(one), 1))   # jitter for the plot
lin1 = LinearRegression().fit(one[["diff_num"]], one.minutes)
ran1 = RANSACRegressor(LinearRegression(), residual_threshold=8, random_state=0).fit(one[["diff_num"]], one.minutes)

plt.figure(figsize=(8, 5))
plt.scatter(x1[ran1.inlier_mask_], one.minutes[ran1.inlier_mask_], s=5, alpha=0.3, label="inliers")
plt.scatter(x1[~ran1.inlier_mask_], one.minutes[~ran1.inlier_mask_], s=8, c="red", alpha=0.6, label="outliers (RANSAC)")
xs = np.array([[1], [3]])
plt.plot(xs, lin1.predict(xs), "k--", lw=2, label=f"Linear (slope {lin1.coef_[0]:.1f})")
plt.plot(xs, ran1.predict(xs), "g-", lw=3, label=f"RANSAC (slope {ran1.estimator_.coef_[0]:.1f})")
plt.ylim(0, 120); plt.xticks([1, 2, 3], ["Easy", "Medium", "Hard"]); plt.ylabel("minutes"); plt.legend()
plt.title("One feature: the outliers pull the normal line up"); plt.show()
""")
code("""
ransac = make_pipeline(F.minutes_preprocessor(),
                       RANSACRegressor(LinearRegression(), residual_threshold=8, max_trials=200, random_state=0))
display(evaluate("RANSAC (linear)", ransac))
inl = ransac[-1].inlier_mask_
caught = (~inl & train.afk.values).sum() / train.afk.sum()
print(f"RANSAC marked {(~inl).mean():.1%} of training rows as outliers and caught {caught:.0%} of the true AFK rows")
""")
md("""
RANSAC found **every** AFK row by itself. The price: it also dropped some real but slow revisions
(it marks about 4x more rows than the true AFK share). `residual_threshold` controls this trade-off.

Compare with the classic fix from notebook 01: **remove outliers with the IQR rule** before training.
""")
code("""
q1, q3 = y_train.quantile([0.25, 0.75]); fence = q3 + 1.5 * (q3 - q1)
keep = y_train <= fence
evaluate("Linear + IQR-cleaned data", make_pipeline(F.minutes_preprocessor(), LinearRegression()),
         X_train[keep], y_train[keep])
""")

md("""
## 7. Polynomial regression
Still a linear model, but on **new features**: squares and products (`diff²`, `diff·box`, ...).
That lets a straight-line model follow the curve we saw in the EDA.
We train on the IQR-cleaned rows so the outliers do not hide the effect.
""")
code("""
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder

def poly_pre(degree):
    return ColumnTransformer([
        ("num", make_pipeline(StandardScaler(), PolynomialFeatures(degree, include_bias=False)), F.MINUTES_NUM),
        ("bin", "passthrough", F.MINUTES_BIN),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), F.MINUTES_CAT)])

Xk, yk = X_train[keep], y_train[keep]
rows = []
for d in [1, 2, 3, 4]:
    m = make_pipeline(poly_pre(d), LinearRegression()).fit(Xk, yk)
    rows.append(dict(degree=d, features=m[0].transform(Xk[:1]).shape[1],
                     train_MAE=mean_absolute_error(yk, m.predict(Xk)), test_MAE=mean_absolute_error(y_test, m.predict(X_test))))
deg = pd.DataFrame(rows).set_index("degree").round(3); display(deg)
deg[["train_MAE", "test_MAE"]].plot(marker="o", title="Polynomial degree vs error"); plt.ylabel("MAE (min)"); plt.show()
""")
code("""
evaluate("Polynomial (degree 2)", make_pipeline(poly_pre(2), LinearRegression()), Xk, yk)
""")

md("""
## 8. Regularized regression
With many polynomial features the weights can grow wild (overfitting). Regularization adds a
**penalty for big weights**:
- **Ridge (L2)**: shrinks all weights a little
- **Lasso (L1)**: can push weights to exactly 0, so it also **selects features**
- **ElasticNet**: a mix of both

`alpha` = strength of the penalty. We try degree 3 (many features) to see the effect.
""")
code("""
from sklearn.linear_model import Ridge, Lasso, ElasticNet
for name, reg in [("Ridge (deg 3)", Ridge(alpha=10)), ("Lasso (deg 3)", Lasso(alpha=0.01, max_iter=5000)),
                  ("ElasticNet (deg 3)", ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=5000))]:
    display(evaluate(name, make_pipeline(poly_pre(3), reg), Xk, yk))
lasso = make_pipeline(poly_pre(3), Lasso(alpha=0.01, max_iter=5000)).fit(Xk, yk)
w = lasso[-1].coef_
print(f"Lasso set {np.sum(w == 0)} of {len(w)} weights to exactly 0 (feature selection)")
""")
code("""
alphas = np.logspace(-4, 0, 12)
path = [make_pipeline(poly_pre(3), Lasso(alpha=a, max_iter=5000)).fit(Xk, yk)[-1].coef_ for a in alphas]
plt.figure(figsize=(8, 4)); plt.semilogx(alphas, path)
plt.xlabel("alpha (penalty strength)"); plt.ylabel("weight"); plt.title("Lasso path: weights shrink to 0 as alpha grows")
plt.show()
""")

md("""
## 9. Support Vector Regression (SVR)
SVR fits a **tube** of width `epsilon` around the prediction. Errors inside the tube cost nothing,
so small noise is ignored; only points outside the tube shape the model. With the RBF kernel it can bend.
Slow on big data, so we train on 8k rows.
""")
code("""
from sklearn.svm import SVR
s8 = Xk.sample(8000, random_state=2).index
evaluate("SVR (RBF)", make_pipeline(F.minutes_preprocessor(), SVR(C=10, epsilon=1.0)), Xk.loc[s8], yk.loc[s8])
""")

md("""
## 10. Decision tree regression and random forest regression
A regression tree splits like a classification tree, but each leaf predicts the **average minutes**
of its rows. A random forest averages many trees (bagging, from notebook 03).
Trees handle curves and interactions without polynomial features.
""")
code("""
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
for d in [4, 8, 16]:
    m = make_pipeline(F.minutes_preprocessor(), DecisionTreeRegressor(max_depth=d, min_samples_leaf=30, random_state=0)).fit(Xk, yk)
    print(f"depth {d:>2}: train MAE {mean_absolute_error(yk, m.predict(Xk)):.3f} | test MAE {mean_absolute_error(y_test, m.predict(X_test)):.3f}")
display(evaluate("Decision Tree (depth 8)", make_pipeline(F.minutes_preprocessor(),
        DecisionTreeRegressor(max_depth=8, min_samples_leaf=30, random_state=0)), Xk, yk))
display(evaluate("Random Forest", make_pipeline(F.minutes_preprocessor(),
        RandomForestRegressor(n_estimators=200, min_samples_leaf=20, n_jobs=-1, random_state=0)), Xk, yk))
display(evaluate("Random Forest (raw data, with AFK)", make_pipeline(F.minutes_preprocessor(),
        RandomForestRegressor(n_estimators=200, min_samples_leaf=20, n_jobs=-1, random_state=0))))
""")

md("""
The last row is the same forest trained on the **raw** data (with AFK rows): its error almost doubles.
Even strong models need clean data.

Polynomial degree: 2 helps a little, 3 and 4 add hundreds of features with no gain (the extra
features only fit noise), so degree 2 is enough.
""")
md("## 11. Comparison")
code("""
table = pd.DataFrame(results).set_index("model").sort_values("MAE").round(3)
display(table.style.background_gradient(cmap="Greens_r", subset=["MAE", "RMSE"]).background_gradient(cmap="Greens", subset=["R2"]).format(precision=3))
table.MAE.sort_values(ascending=False).plot.barh(color="tab:green", figsize=(8, 6), title="MAE in minutes (lower = better)")
plt.show()
""")
code("""
best_name = table.index[0]; p = preds[best_name]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
ax[0].scatter(y_test, p, s=4, alpha=0.2); ax[0].plot([0, 60], [0, 60], "r--")
ax[0].set_xlabel("real minutes"); ax[0].set_ylabel("predicted"); ax[0].set_title(f"{best_name}: predicted vs real")
ax[1].scatter(p, y_test - p, s=4, alpha=0.2); ax[1].axhline(0, c="r", ls="--")
ax[1].set_xlabel("predicted"); ax[1].set_ylabel("error (real - predicted)"); ax[1].set_title("Residuals: no strong pattern = good")
plt.tight_layout(); plt.show()
""")

md("""
## 12. What the student sees: a plan that fits their time
Model 3 (minutes) + Model 1 (forget risk) together: the student says **"I have 20 minutes"**,
and we pick the **riskiest** due problems that fit.
""")
code("""
from sklearn.ensemble import HistGradientBoostingClassifier
best_model = make_pipeline(F.minutes_preprocessor(), RandomForestRegressor(n_estimators=200, min_samples_leaf=20, n_jobs=-1, random_state=0)).fit(Xk, yk)
f_cols = F.FORGET_NUM + F.FORGET_BIN + F.FORGET_CAT
forget_model = make_pipeline(F.forget_preprocessor(), HistGradientBoostingClassifier(random_state=42)).fit(train[f_cols], train.forgot)

g = test_clean.groupby(["student_id", "date"]).size()
sid, day = g[g >= 6].index[0]
due = test_clean[(test_clean.student_id == sid) & (test_clean.date == day)].copy()
due["est_min"] = best_model.predict(due[cols]).round(1)
due["forget_risk"] = forget_model.predict_proba(due[f_cols])[:, 1].round(2)

def plan(due, budget):
    picked, used = [], 0.0
    for _, r in due.sort_values("forget_risk", ascending=False).iterrows():
        if used + r.est_min <= budget:
            picked.append(r.problem_id); used += r.est_min
    return picked, used

print(f"All {len(due)} due problems: ~{due.est_min.sum():.0f} min (real: {due.minutes.sum():.0f} min)")
for budget in [10, 20]:
    picked, used = plan(due, budget)
    print(f"'I have {budget} min' -> {len(picked)} problems, ~{used:.0f} min: {picked}")
due[["problem_id", "difficulty", "mode", "box_before", "forget_risk", "est_min", "minutes"]].sort_values("forget_risk", ascending=False)
""")

md("""
## 13. Summary
- Minutes depend on difficulty in a **curved** way, so polynomial features and trees beat a plain line.
- **Outliers** (tab left open) wreck plain linear regression; **RANSAC** and IQR cleaning fix it,
  and RANSAC finds the AFK rows by itself.
- **Regularization** keeps the many polynomial weights small; **Lasso** drops useless ones.
- **Random forest** gives the lowest error; it is used for the "fits in my time" plan together with Model 1.

**Next: `05_time_series.ipynb`**: Model 4, forecasting a student's next 7 days (AR, MA, ARIMA, SARIMA).
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = Path(__file__).with_name("04_regression.ipynb")
nbf.write(nb, out)
print("wrote", out)
