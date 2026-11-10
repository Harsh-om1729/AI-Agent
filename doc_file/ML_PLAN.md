# Smart Revision Coach: Supervised Learning project plan

> Subject: Supervised Learning (6 units). Rule: at least 70% of the syllabus must be in the project.
> Project: an ML layer on top of the AI Placement Guide (DSA revision app).
> Started: 2026-11-17

## Idea in one line

4 supervised models that help a student **remember DSA problems, manage time and keep coming back**.

| # | Model | Type | What the student gets | Units |
|---|---|---|---|---|
| 1 | **Will I forget this problem?** | Classification | Revision on the right day | I, II, III, VI |
| 2 | **Will I skip tomorrow?** | Classification + XAI | "Your habit" explained (SHAP) + smart reminder | II, III |
| 3 | **How long will this take?** | Regression | "Today's plan: ~22 min" / fit plan into my free time | IV |
| 4 | **Next 7 days of activity** | Time series | Streak warning, weekly forecast | V |

## Data

No real students yet, so `ml/data/simulate.py` makes **simulated students** (forgetting curve + habits + noise).
Columns match the real app tables (`memory_reviews`, `user_problems`, `xp_events`, `time_log`),
so when real beta students come, the same pipeline retrains on real data.
Problems are the real 50 from `data/problems/`.

The simulation adds real-world mess on purpose (for Unit I): missing values, outliers (timer left on),
class imbalance (few "forgot"), categorical columns.

## Syllabus coverage

| Unit | Topic | Where |
|---|---|---|
| I | EDA (Pandas, matplotlib, seaborn) | `01_eda_preprocessing.ipynb` |
| I | Missing values, outliers, imbalance, scaling, encoding | `01_eda_preprocessing.ipynb` |
| I | Feature engineering, feature selection, split, PCA | `01_eda_preprocessing.ipynb` |
| II | Perceptron, Logistic, KNN, Decision Tree, SVM, Naive Bayes | `02_classification.ipynb` (Model 1) |
| II | Accuracy, Precision, Recall, F1, ROC-AUC, confusion matrix | `02_classification.ipynb` |
| III | Bagging, Boosting, Stacking | `03_ensembles_xai.ipynb` (Model 1 + 2) |
| III | Grid search, random search, Bayesian optimization | `03_ensembles_xai.ipynb` |
| III | Feature importance, SHAP, LIME, global vs local | `03_ensembles_xai.ipynb` (Model 2) |
| IV | Linear, RANSAC, Polynomial, Ridge/Lasso/ElasticNet, SVR, DT, RF | `04_regression.ipynb` (Model 3) |
| V | Univariate/multivariate, irregular intervals, AR, MA, ARIMA, SARIMA | `05_time_series.ipynb` (Model 4) |
| VI | Pipelines, CV strategies, learning + validation curves | `06_pipelines_cv.ipynb` |
| VI | joblib save/load, local + web service (FastAPI), GitHub deploy, serverless | `ml/train.py`, `app/routers/ml.py` |

## Build steps

- [x] 0. Plan (this file)
- [x] 1. Simulation + EDA + preprocessing (Unit I), 2026-11-17
- [x] 2. Model 1: forget classifier, 6 algorithms + metrics (Unit II), 2026-11-17
- [x] 3. Ensembles + tuning + SHAP/LIME, Model 2 skip predictor (Unit III), 2026-11-17
- [x] 4. Model 3: time regression (Unit IV), 2026-11-17
- [ ] 5. Model 4: activity forecast (Unit V)
- [ ] 6. Pipelines + CV + curves, `train.py`, joblib, FastAPI endpoints, cards in the app (Unit VI)

## How to run

```bash
.venv/bin/pip install -r ml/requirements-ml.txt
.venv/bin/python ml/data/simulate.py          # makes ml/data/generated/*.csv
.venv/bin/jupyter lab ml/notebooks            # open the notebooks
```
