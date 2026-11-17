"""Builds 01_eda_preprocessing.ipynb (Unit I). Run once; then open the notebook.

.venv/bin/python ml/notebooks/build_01.py
.venv/bin/jupyter nbconvert --to notebook --execute --inplace ml/notebooks/01_eda_preprocessing.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 01 · EDA and Data Preprocessing (Unit I)
**Project: Smart Revision Coach**, the ML layer of our DSA revision app.

Students solve problems anywhere and revise them in our app. We want to help them
**remember**, **plan their time** and **keep coming back**.
""")

md("""
## 1. Supervised learning in this project
Supervised learning = learn from examples that already have the answer (label).

| Model | Question | Label | Type |
|---|---|---|---|
| 1 | Will the student forget this problem today? | forgot (0/1) | Classification (binary) |
| 2 | Will the student skip the app tomorrow? | active tomorrow (0/1) | Classification (binary) |
| 3 | How many minutes will this revision take? | minutes | Regression |
| 4 | How active will the student be in the next 7 days? | daily XP | Time-series regression |

Other use cases of supervised learning: spam filters, loan approval, house prices, medical diagnosis.
""")

md("## 2. Setup (Python + scikit-learn environment)")
code("""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent))      # so we can import ml/features.py
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns, sklearn
import features as F

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.figsize"] = (8, 4)
print("python", sys.version.split()[0], "| pandas", pd.__version__, "| sklearn", sklearn.__version__)
""")

md("""
## 3. Loading the datasets
Made by `ml/data/simulate.py` (400 simulated students, 120 days, the real 50 problems).
The columns match our app tables, so the same code works on real students later.
""")
code("""
students, reviews, daily = F.load("students"), F.load("reviews"), F.load("daily")
print("students", students.shape, "| reviews", reviews.shape, "| daily", daily.shape)
reviews.head()
""")
code("reviews.info()")
code("reviews.describe().round(2)")

md("""
## 4. Types of data
| Type | Example column |
|---|---|
| Numerical, continuous | `minutes` |
| Numerical, discrete | `box_before`, `days_since_last`, `review_no` |
| Categorical, nominal (no order) | `topic`, `mode`, `branch` |
| Categorical, ordinal (has order) | `difficulty` (Easy < Medium < Hard), `first_rating` |
| Binary | `active`, `night_owl` |
| Date / time | `date`, `session_hour`, `weekday` |
""")

md("## 5. Data exploration (EDA)")
md("### 5.1 What is the label like? (class balance)")
code("""
ax = sns.countplot(data=reviews, x="result", order=["remembered", "partly", "forgot"])
ax.set_title("Revision results")
for c in ax.containers: ax.bar_label(c)
plt.show()
print((reviews.result == "forgot").mean().round(3), "of revisions are 'forgot' -> imbalanced (minority class)")
""")
md("### 5.2 Does the spaced-repetition box help memory?")
code("""
rate = reviews.assign(forgot=reviews.result.eq("forgot")).groupby("box_before").forgot.mean()
ax = rate.plot.bar(color="tab:orange"); ax.set_ylabel("forget rate"); ax.set_title("Forget rate by box")
plt.show()
""")
md("Higher box = problem revised more times = forgotten less. The box is a strong feature.")
code("""
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
t = reviews.assign(forgot=reviews.result.eq("forgot"))
t.groupby("difficulty").forgot.mean().reindex(["Easy","Medium","Hard"]).plot.bar(ax=ax[0], title="Forget rate by difficulty")
t.groupby("topic").forgot.mean().sort_values().plot.barh(ax=ax[1], title="Forget rate by topic")
plt.tight_layout(); plt.show()
""")
md("### 5.3 Minutes per revision (Model 3 label)")
code("""
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
sns.histplot(reviews.minutes.dropna(), bins=80, ax=ax[0]).set_title("Minutes (long right tail = outliers)")
sns.boxplot(data=reviews, x="difficulty", y="minutes", order=["Easy","Medium","Hard"], ax=ax[1])
ax[1].set_ylim(0, 60); ax[1].set_title("Minutes by difficulty (zoomed)")
plt.tight_layout(); plt.show()
""")
md("### 5.4 Daily habits (Model 2 and 4)")
code("""
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
daily.groupby("weekday").active.mean().plot.bar(ax=ax[0], title="Active share by weekday (0 = Mon)")
daily.groupby("date").xp.mean().plot(ax=ax[1], title="Average XP per day (dip = mid-sem exams)")
ax[1].tick_params(axis="x", rotation=45)
plt.tight_layout(); plt.show()
""")
md("### 5.5 Correlation heatmap")
code("""
num = reviews.assign(forgot=reviews.result.eq("forgot").astype(int))[
    ["box_before","days_since_last","days_late","review_no","session_hour","minutes","forgot"]]
sns.heatmap(num.corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0)
plt.title("Correlation (numeric columns)"); plt.show()
""")

md("""
## 6. Common data issues
1. **Missing values**: the timer sometimes does not record; some students skip "year" in the profile.
2. **Outliers**: a student leaves the tab open, so one revision looks like 3 hours.
3. **Class imbalance**: "forgot" is the minority class.
""")
code("""
print("Missing values per column:")
print(pd.concat([reviews.isna().sum(), students.isna().sum()]).loc[lambda s: s > 0])
""")

md("## 7. Handling missing values")
code("""
from sklearn.impute import SimpleImputer

# Simple way: fill with the median of all rows
med = SimpleImputer(strategy="median").fit_transform(reviews[["minutes"]])

# Smarter way: fill with the median of the same difficulty + mode (a Hard written revision is longer)
reviews["minutes_filled"] = reviews.minutes.fillna(
    reviews.groupby(["difficulty", "mode"]).minutes.transform("median"))

# Categorical / small column: most frequent value
students["year"] = SimpleImputer(strategy="most_frequent").fit_transform(students[["year"]]).ravel()
print("missing after:", reviews.minutes_filled.isna().sum(), students.year.isna().sum())
""")

md("## 8. Handling outliers (IQR rule)")
code("""
q1, q3 = reviews.minutes_filled.quantile([0.25, 0.75])
hi = q3 + 1.5 * (q3 - q1)
out = reviews.minutes_filled > hi
print(f"upper fence = {hi:.1f} min | outliers = {out.sum()} ({out.mean():.1%})")

fig, ax = plt.subplots(1, 3, figsize=(14, 3.5))
sns.boxplot(x=reviews.minutes_filled, ax=ax[0]).set_title("Before")
sns.boxplot(x=reviews.minutes_filled[~out], ax=ax[1]).set_title("Option A: remove")
sns.boxplot(x=reviews.minutes_filled.clip(upper=hi), ax=ax[2]).set_title("Option B: cap (clip)")
plt.tight_layout(); plt.show()
""")
md("""
For Model 3 we will also try **RANSAC** (Unit IV), which ignores outliers by itself.
For now we remove rows above the fence when training the time model.
""")

md("""
## 9. Feature engineering
New columns that make patterns easier for a model (built in `ml/features.py`):
- `overdue_ratio` = days since last revision / planned gap (1.0 = on time, 3.0 = very late)
- `late_night` = revised between 11 pm and 2 am
- `student_past_forget` = this student's forget rate **in earlier revisions only** (no peeking at the future)
- `topic_past_forget` = same, per student + topic
- `diff_num` = difficulty as 1/2/3 (ordinal)
""")
code("""
df = F.forget_features(reviews)
df[["box_before","days_since_last","overdue_ratio","late_night","student_past_forget","topic_past_forget","forgot"]].head(8)
""")
code("""
sns.lineplot(data=df.assign(over=df.overdue_ratio.clip(0, 4).round(1)), x="over", y="forgot")
plt.xlabel("overdue_ratio"); plt.ylabel("forget rate"); plt.title("Being late makes you forget"); plt.show()
""")

md("""
## 10. Encoding categorical variables + scaling features
- **One-hot encoding** for nominal columns (`topic`, `mode`, `first_rating`)
- **Ordinal encoding** for ordered columns (`difficulty` -> 1, 2, 3, already done)
- **Scaling**: KNN, SVM, logistic regression and PCA need features on the same scale
""")
code("""
from sklearn.preprocessing import OneHotEncoder, StandardScaler, MinMaxScaler
from sklearn.compose import ColumnTransformer

X = df[F.FORGET_NUM + F.FORGET_BIN + F.FORGET_CAT]
y = df[F.FORGET_TARGET]

pre = ColumnTransformer([
    ("num", StandardScaler(), F.FORGET_NUM),
    ("bin", "passthrough", F.FORGET_BIN),
    ("cat", OneHotEncoder(handle_unknown="ignore"), F.FORGET_CAT),
])
print("columns after encoding:", pre.fit(X).transform(X[:5]).shape[1])

demo = df[["days_since_last"]].head(1000)
pd.DataFrame({"raw": demo.days_since_last,
              "standard": StandardScaler().fit_transform(demo).ravel(),
              "minmax": MinMaxScaler().fit_transform(demo).ravel()}).describe().round(2)
""")

md("""
## 11. Data splitting
Rule: a student in the test set must **never** appear in the training set, otherwise the model
"remembers" the student instead of learning. So we split by **student** (GroupShuffleSplit),
and check that the forget rate is similar in both parts.
""")
code("""
from sklearn.model_selection import GroupShuffleSplit, train_test_split

gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
tr, te = next(gss.split(X, y, groups=df.student_id))
X_train, X_test, y_train, y_test = X.iloc[tr], X.iloc[te], y.iloc[tr], y.iloc[te]
print(f"train {len(X_train)} rows, {df.student_id.iloc[tr].nunique()} students | forget rate {y_train.mean():.3f}")
print(f"test  {len(X_test)} rows, {df.student_id.iloc[te].nunique()} students | forget rate {y_test.mean():.3f}")
print("shared students:", len(set(df.student_id.iloc[tr]) & set(df.student_id.iloc[te])))
""")

md("""
## 12. Handling class imbalance
Two ways (only on the **training** data, never the test data):
1. `class_weight="balanced"`: the model pays more attention to the minority class.
2. **SMOTE**: makes new synthetic minority rows between near neighbours.
""")
code("""
from imblearn.over_sampling import SMOTE
from sklearn.utils.class_weight import compute_class_weight

Xtr_enc = pre.fit(X_train).transform(X_train)
w = compute_class_weight("balanced", classes=np.array([0, 1]), y=y_train)
print("class weights: 0 ->", round(float(w[0]), 2), "| 1 (forgot) ->", round(float(w[1]), 2))
X_sm, y_sm = SMOTE(random_state=42).fit_resample(Xtr_enc, y_train)
pd.DataFrame({"before": y_train.value_counts(), "after SMOTE": pd.Series(y_sm).value_counts()})
""")

md("""
## 13. Feature selection
Which features carry the most signal?
- **Filter**: mutual information (`SelectKBest`), fast, looks at each feature alone
- **Wrapper**: RFE with logistic regression, removes the weakest feature again and again
""")
code("""
from sklearn.feature_selection import SelectKBest, mutual_info_classif, RFE
from sklearn.linear_model import LogisticRegression

names = pre.get_feature_names_out()
sample = np.random.default_rng(0).choice(len(y_train), 8000, replace=False)
mi = mutual_info_classif(Xtr_enc[sample], y_train.iloc[sample], random_state=0)
pd.Series(mi, index=names).sort_values().tail(12).plot.barh(title="Mutual information (top 12)")
plt.show()

rfe = RFE(LogisticRegression(max_iter=1000), n_features_to_select=8).fit(Xtr_enc, y_train)
print("RFE keeps:", list(names[rfe.support_]))
""")

md("""
## 14. Dimensionality reduction (PCA)
PCA squeezes many columns into a few new ones that keep most of the variance.
We use it to see the data in 2-D.
""")
code("""
from sklearn.decomposition import PCA

pca = PCA().fit(Xtr_enc)
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].plot(np.cumsum(pca.explained_variance_ratio_), marker="o")
ax[0].axhline(0.9, ls="--", c="gray"); ax[0].set_title("Cumulative explained variance")
ax[0].set_xlabel("number of components")

p2 = PCA(2).fit_transform(Xtr_enc[sample[:3000]])
sns.scatterplot(x=p2[:, 0], y=p2[:, 1], hue=y_train.iloc[sample[:3000]].map({0: "remembered/partly", 1: "forgot"}),
                s=10, alpha=0.6, ax=ax[1]).set_title("Revisions in 2-D (PCA)")
plt.tight_layout(); plt.show()
print("components for 90% variance:", int(np.argmax(np.cumsum(pca.explained_variance_ratio_) >= 0.9)) + 1)
""")

md("""
## 15. Summary
- Data loaded, explored and cleaned (missing values filled, outliers found, imbalance handled).
- Features engineered in `ml/features.py`, so every later notebook uses the same ones.
- Strongest signals for forgetting: **box**, **overdue_ratio**, the student's **past forget rate**.

**Next: `02_classification.ipynb`**: 6 classifiers compete to predict "will forget".
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = Path(__file__).with_name("01_eda_preprocessing.ipynb")
nbf.write(nb, out)
print("wrote", out)
