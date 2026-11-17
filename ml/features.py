"""Shared data loading + feature engineering for all ML notebooks and train.py.

Keep it here (not inside a notebook) so the notebooks, train.py and the app
all build features the SAME way.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parent
GEN_DIR = ML_DIR / "data" / "generated"
GAPS = [1, 3, 7, 15, 30]
DIFF_NUM = {"Easy": 1, "Medium": 2, "Hard": 3}


def load(name):
    """name: students | reviews | daily | problems"""
    path = GEN_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing. Run: .venv/bin/python ml/data/simulate.py")
    return pd.read_csv(path)


def past_rate(df, by, col, prior=None, k=3):
    """Rate of `col` in this student's EARLIER rows only (no peeking at the future).

    Smoothed towards the overall rate (`prior`) so a student with 1 review is not 0% or 100%.
    """
    prior = df[col].mean() if prior is None else prior
    g = df.groupby(by)[col]
    done_before = g.cumsum() - df[col]
    count_before = g.cumcount()
    return (done_before + k * prior) / (count_before + k)


# ---------- Model 1: will the student forget this problem? ----------
FORGET_NUM = ["box_before", "days_since_last", "days_late", "review_no", "overdue_ratio",
              "diff_num", "student_past_forget", "topic_past_forget", "session_hour"]
FORGET_BIN = ["late_night", "weekend"]
FORGET_CAT = ["topic", "mode", "first_rating"]
FORGET_TARGET = "forgot"


def forget_features(reviews):
    """One row per revision -> features known BEFORE the student answers + target `forgot`."""
    df = reviews.sort_values(["student_id", "date"]).reset_index(drop=True).copy()
    df["forgot"] = (df["result"] == "forgot").astype(int)
    df["diff_num"] = df["difficulty"].map(DIFF_NUM)
    gap = df["box_before"].map(lambda b: GAPS[int(b)])
    df["overdue_ratio"] = (df["days_since_last"] / gap).round(3)        # 1.0 = exactly on time
    df["late_night"] = ((df["session_hour"] >= 23) | (df["session_hour"] <= 2)).astype(int)
    df["weekend"] = (df["weekday"] >= 5).astype(int)
    df["student_past_forget"] = past_rate(df, "student_id", "forgot").round(3)
    df["topic_past_forget"] = past_rate(df, ["student_id", "topic"], "forgot").round(3)
    return df


def forget_preprocessor():
    """Scale numbers, keep 0/1 columns, one-hot the categories (dense, so every model can use it)."""
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    return ColumnTransformer([
        ("num", StandardScaler(), FORGET_NUM),
        ("bin", "passthrough", FORGET_BIN),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), FORGET_CAT),
    ])


def group_split(df, test_size=0.2, seed=42, group="student_id"):
    """Train/test split by student: no student is in both parts."""
    from sklearn.model_selection import GroupShuffleSplit
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    tr, te = next(gss.split(df, groups=df[group]))
    return df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)


# ---------- Model 2: will the student skip the app tomorrow? ----------
# Only what the app knows at the end of today. Hidden traits (discipline, night_owl) are NOT used:
# the model has to discover habits from behaviour.
SKIP_NUM = ["revisions", "forgot", "forgot_share", "minutes_today", "xp", "streak", "days_since_active",
            "active_last7", "xp_last7", "pending_tomorrow", "pending_over_cap", "daily_cap", "year"]
SKIP_BIN = ["active_today", "late_night_today", "tomorrow_weekend"]
SKIP_CAT = ["branch"]
SKIP_TARGET = "skip_tomorrow"


def skip_features(daily, students):
    """One row per student per day -> features at the end of the day + target `skip_tomorrow`."""
    df = daily.sort_values(["student_id", "date"]).reset_index(drop=True).copy()
    df = df.merge(students[["student_id", "branch", "year", "daily_cap"]], on="student_id", how="left")
    g = df.groupby("student_id")
    df["active_today"] = df["active"]
    df["minutes_today"] = (df["seconds"] / 60).round(1)
    df["forgot_share"] = (df["forgot"] / df["revisions"].where(df["revisions"] > 0)).fillna(0).round(3)
    df["late_night_today"] = ((df["session_hour"] >= 23) | (df["session_hour"] <= 2)).astype(int)
    df["active_last7"] = g["active"].transform(lambda s: s.rolling(7, min_periods=1).mean()).round(3)
    df["xp_last7"] = g["xp"].transform(lambda s: s.rolling(7, min_periods=1).sum())
    # days since the student was last active (0 = active today)
    run_id = g["active"].cumsum()
    df["days_since_active"] = df.groupby(["student_id", run_id]).cumcount()
    df.loc[run_id == 0, "days_since_active"] = df.loc[run_id == 0].groupby("student_id").cumcount() + 1
    df["pending_tomorrow"] = g["pending_due"].shift(-1)
    df["pending_over_cap"] = (df["pending_tomorrow"] - df["daily_cap"]).clip(lower=0)
    df["tomorrow_weekend"] = ((df["weekday"] + 1) % 7 >= 5).astype(int)
    df[SKIP_TARGET] = 1 - g["active"].shift(-1)
    return df.dropna(subset=[SKIP_TARGET, "pending_tomorrow"]).reset_index(drop=True).astype({SKIP_TARGET: int})


def skip_preprocessor():
    """Trees do not need scaling: fill missing year, one-hot the branch."""
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.preprocessing import OneHotEncoder
    return ColumnTransformer([
        ("num", SimpleImputer(strategy="most_frequent"), SKIP_NUM),
        ("bin", "passthrough", SKIP_BIN),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), SKIP_CAT),
    ], verbose_feature_names_out=False)


# ---------- Model 3: how many minutes will this revision take? ----------
# Only things known BEFORE the revision starts (the result is not known yet, so it is not used).
MINUTES_NUM = ["diff_num", "box_before", "review_no", "days_since_last", "overdue_ratio",
               "student_past_minutes", "student_past_forget"]
MINUTES_BIN = ["late_night", "weekend"]
MINUTES_CAT = ["mode", "first_rating", "topic"]
MINUTES_TARGET = "minutes"
AFK_MINUTES = 60          # above this the timer was left running: not real study time


def minutes_features(reviews):
    """Model 1 features + the student's typical time so far (earlier rows only, outliers capped)."""
    df = forget_features(reviews)
    m = df["minutes"].clip(upper=AFK_MINUTES)
    g = df.assign(_m=m.fillna(0), _n=m.notna().astype(int)).groupby("student_id")
    total_before = g["_m"].cumsum() - m.fillna(0)
    count_before = g["_n"].cumsum() - m.notna().astype(int)
    prior, k = m.median(), 3
    df["student_past_minutes"] = ((total_before + k * prior) / (count_before + k)).round(2)
    return df


def minutes_preprocessor():
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    return ColumnTransformer([
        ("num", StandardScaler(), MINUTES_NUM),
        ("bin", "passthrough", MINUTES_BIN),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), MINUTES_CAT),
    ])
