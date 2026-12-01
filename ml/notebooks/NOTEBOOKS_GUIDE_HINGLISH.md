# 📓 ML Notebooks Guide (Hinglish mein)

> Project: **Smart Revision Coach**, humare DSA revision app ka ML wala hissa.
> Yeh file `ml/notebooks/` folder ki har file ko simple Hinglish mein samjhati hai.
> Saare numbers asli notebook outputs se liye gaye hain (2026-11-25).

---

## 🗺️ 0. Pehle bada picture samjho

### Problem kya hai?
Students DSA problems kahin bhi solve karte hain (LeetCode etc.) aur humare app mein **revise** karte hain.
Hum ML se 3 cheezein karna chahte hain:

1. 🧠 Student ko **yaad rakhne** mein help (kaunsi problem bhoolne wala hai?)
2. ⏱️ Student ka **time plan** (kitne minute lagenge?)
3. 🔥 Student **roz wapas aaye** (kal app chhodega kya?)

### 4 Models (notebook 01 ki table)

| Model | Sawaal | Label (answer) | Type | Kis notebook mein |
|---|---|---|---|---|
| **Model 1** | Kya student aaj yeh problem **bhool jayega**? | `forgot` (0/1) | Classification | 02, 03 (Part A) |
| **Model 2** | Kya student **kal app nahi kholega**? | `skip_tomorrow` (0/1) | Classification | 03 (Part C) |
| **Model 3** | Is revision mein **kitne minute** lagenge? | `minutes` | Regression | 04 |
| **Model 4** | Agle 7 din student kitna active rahega? | daily XP | Time series | ❌ abhi nahi bana (`05_time_series.ipynb` missing) |

### Data kahan se aata hai?
```
data/problems/*.json (50 asli problems)
        │
        ▼
ml/data/simulate.py  ──►  ml/data/generated/*.csv   (400 nakli students × 120 din)
                                   │
                                   ▼
                          ml/features.py   (sabke liye common feature code)
                                   │
              ┌──────────┬─────────┴─────────┬──────────┐
              ▼          ▼                   ▼          ▼
            01 EDA    02 Classify      03 Ensembles   04 Regression
```

> 💡 App abhi launch nahi hua, isliye **simulated (nakli) data** hai. Par columns asli database jaise hain, toh baad mein asli data pe same code chalega.

### Folder mein kya-kya hai?

| File | Kya hai |
|---|---|
| `01_eda_preprocessing.ipynb` | Unit I: data dekhna + saaf karna |
| `02_classification.ipynb` | Unit II: 6 classifiers, "bhoolega ya nahi" |
| `03_ensembles_xai.ipynb` | Unit III: models ki team + tuning + "kyun?" (SHAP/LIME) |
| `04_regression.ipynb` | Unit IV: "kitne minute lagenge" |
| `build_01.py` ... `build_04.py` | Yeh scripts notebooks **banati** hain (neeche section 5 dekho) |

---

## 🧰 Common file: `ml/features.py` (sab notebooks isko use karte hain)

**Kyun alag file?** Agar features har notebook mein alag-alag likhe, toh galti hogi. Ek jagah likho, sab jagah same.

| Function | Kaam |
|---|---|
| `load(name)` | CSV padhta hai (`students`, `reviews`, `daily`, `problems`). File nahi mili toh bolta hai "pehle simulate.py chalao" |
| `past_rate()` | Student ka **pichla** forget rate (sirf purane rows se, future nahi dekhta) |
| `forget_features()` | Model 1 ke features banata hai |
| `skip_features()` | Model 2 ke features banata hai |
| `minutes_features()` | Model 3 ke features banata hai |
| `*_preprocessor()` | Scaling + one-hot encoding ka ready pack |
| `group_split()` | Train/test split **student ke hisaab se** |

### ⭐ 2 sabse important ideas (viva mein zaroor puchenge)

**1. No peeking at the future (data leakage se bachna)**
`student_past_forget` = student ne **pehle** kitni baar bhoola. Aaj ka result isme nahi aata.
Agar aaj ka result bhi daal dete, toh model "cheat" karta, test mein accha dikhta, asli mein fail hota.

Aur **smoothing** bhi hai: jis student ka sirf 1 review hai, uska rate 0% ya 100% nahi dikhega, overall average ki taraf kheencha jayega (`k=3`).

**2. Split by student (GroupShuffleSplit)**
Ek student **ya toh train mein, ya test mein**, dono mein kabhi nahi.
Kyun? Warna model student ko "ratt" leta, pattern nahi seekhta.
Result: train = 320 students, test = 80 students, **shared students = 0** ✅

---

# 📘 1. `01_eda_preprocessing.ipynb` (Unit I)

## Ek line mein
**Data ko dekho, samjho aur saaf karo**, taaki aage ke models accha seekh sakein.

## Data ka size
| Table | Rows × Columns | Ek row = |
|---|---|---|
| `students` | 400 × 7 | ek student |
| `reviews` | 108,371 × 17 | ek revision |
| `daily` | 48,000 × 12 | ek student ka ek din (400 × 120) |

## Section by section

### §1. Supervised learning kya hai
Aisi examples se seekhna jinka **answer (label) pehle se pata** hai.
Jaise: 1 lakh purane revisions, har ek mein pata hai "bhoola ya nahi". Model isse seekhta hai.
Doosre examples: spam filter, loan approval, house price.

### §2-3. Setup + Loading
Libraries load (pandas, sklearn, seaborn). Phir `F.load()` se 3 CSV.
`.info()` = kaunse column, kitne khaali. `.describe()` = mean, min, max.

### §4. Data ke types

| Type | Matlab | Example |
|---|---|---|
| Numerical continuous | Koi bhi decimal | `minutes` (7.35) |
| Numerical discrete | Sirf poore number | `box_before` (0,1,2,3,4) |
| Categorical nominal | Naam, koi order nahi | `topic`, `branch` |
| Categorical ordinal | Naam, par order hai | `difficulty` (Easy < Medium < Hard) |
| Binary | 0 ya 1 | `night_owl`, `active` |
| Date/time | Samay | `date`, `session_hour` |

### §5. EDA (Exploratory Data Analysis): graphs se data samjhna

| Graph | Kya dikha 👀 |
|---|---|
| Result count | **40.7% revisions "forgot"** → forgot = minority class |
| Box vs forget rate | **Box upar = kam bhoolta hai** → box strong feature hai |
| Difficulty / topic | Hard problems zyada bhooli jaati hain |
| Minutes histogram | **Lambi right tail** → outliers hain |
| Weekday active | Weekend pe kam log aate hain |
| XP per day | Din 75-85 pe **dip** (mid-sem exams) |
| Correlation heatmap | Kaunse numbers saath badhte/ghat-te hain |

### §6. Data ki 3 problems
1. **Missing values**: `minutes` mein 5,330 khaali (timer nahi chala), `year` mein 35 khaali
2. **Outliers**: tab khula chhod diya → "3 ghante" ki revision
3. **Class imbalance**: forgot kam hain

### §7. Missing values bharna
```
Simple tarika:  sabki median se bharo
Smart tarika:   SAME difficulty + SAME mode ki median se bharo
                (Hard + write wali revision lambi hoti hai, toh uski median alag)
year:           most_frequent (sabse common value) se bharo
```
Result: missing after = **0, 0** ✅

### §8. Outliers: IQR rule
```
IQR = Q3 - Q1          (beech ke 50% data ki range)
Upper fence = Q3 + 1.5 × IQR = 20.8 minute
Isse upar = outlier → 5,591 rows (5.2%)
```
2 option: **remove** (hata do) ya **cap/clip** (20.8 pe rok do).
Aage notebook 04 mein **RANSAC** bhi try hoga, jo khud outliers ignore karta hai.

### §9. Feature engineering: naye smart columns banana

| Feature | Matlab | Example |
|---|---|---|
| `overdue_ratio` | kitne din beete ÷ planned gap | 1.0 = time pe, 3.0 = bahut late |
| `late_night` | raat 11 se 2 baje revise kiya? | 0/1 |
| `student_past_forget` | student ka pichla forget rate | 0.41 |
| `topic_past_forget` | same, par is topic mein | 0.30 |
| `diff_num` | Easy=1, Medium=2, Hard=3 | 2 |

Graph: **overdue_ratio badha = forget rate badha** ("late kiya toh bhoola").

### §10. Encoding + Scaling
- **One-hot encoding**: `topic = "Graphs"` → `topic_Graphs=1, topic_Trees=0, ...` (nominal ke liye)
- **Ordinal encoding**: difficulty → 1, 2, 3 (order hai toh number chalega)
- **Scaling**: sab numbers ko same range mein laana

| Scaler | Kya karta hai | Result |
|---|---|---|
| `StandardScaler` | mean 0, std 1 | -1.27 se 3.71 |
| `MinMaxScaler` | 0 se 1 ke beech | 0 se 1 |

**Kyun?** KNN, SVM, Logistic, PCA distance/weights use karte hain. `days_since_last` (1-94) bade number wala column chhote column (`box` 0-4) ko dabaa dega. Trees ko scaling nahi chahiye.

Encoding ke baad: **29 columns**.

### §11. Data splitting
GroupShuffleSplit (80/20, by student):
```
train: 87,059 rows, 320 students, forget rate 0.408
test:  21,312 rows,  80 students, forget rate 0.402   ← dono same jaise ✅
shared students: 0                                     ← koi leak nahi ✅
```

### §12. Class imbalance handle karna (sirf TRAIN data pe!)
1. **`class_weight="balanced"`**: minority class ki galti ko zyada saza
   → weight: remembered = 0.84, **forgot = 1.23**
2. **SMOTE**: do paas-paas wale "forgot" rows ke **beech** mein nakli naye rows banata hai
   → before: 51,555 vs 35,504 → after: **51,555 vs 51,555** (barabar)

> ⚠️ Test data pe kabhi SMOTE nahi. Test = asli duniya jaisa hona chahiye.

### §13. Feature selection: kaunse features kaam ke hain?
- **Filter method (Mutual Information)**: har feature ko akele check karo, fast
- **Wrapper method (RFE)**: model train karo, sabse kamzor feature hatao, repeat

RFE ne 8 rakhe: `box_before, days_since_last, review_no, overdue_ratio, student_past_forget, topic_past_forget, late_night, first_rating_easy`

### §14. PCA (Dimensionality reduction)
Bahut saare columns ko kam naye columns mein daba do, info zyada na khoye.
Result: **12 components = 90% variance**. 2-D scatter plot mein data dikhaya.

### §15. Summary
Sabse strong signals bhoolne ke: **box**, **overdue_ratio**, **student ka pichla forget rate**.

---

# 📗 2. `02_classification.ipynb` (Unit II)

## Ek line mein
**Model 1:** Kya student aaj yeh problem **bhool jayega**? 6 classifiers ki race. 🏁

**App mein fayda:** Jo problem bhoolne wala hai, use list mein **sabse upar** dikhao, taaki student fade hone se pehle bacha le.

## Pipeline kya hai?
```
Pipeline = preprocessing (scale + encode)  ──►  model
```
Fayda: scaling **sirf train data** se seekhi jaati hai, test ka data leak nahi hota.

## §2. Metrics (bahut important 🎯)

| Term | Humare app mein matlab |
|---|---|
| **TP** (True Positive) | Bola "bhoolega", sach mein bhoola ✅ |
| **FN** (False Negative) | Bola "safe hai", par bhool gaya ❌ **sabse bura** |
| **FP** (False Positive) | Bola "bhoolega", par yaad tha (chhota nuksaan: ek extra revision) |
| **Accuracy** | Kitne % sahi |
| **Precision** | Jitni warnings di, unme kitni sahi |
| **Recall** | Jitne asli bhoole, unme kitne pakde |
| **F1** | Precision + Recall ka balance |
| **ROC-AUC** | Risky ko safe se upar rank karna (0.5 = sikka, 1.0 = perfect) |

**Humare liye Recall sabse important**: ek miss kiya forget = problem fade. Ek extra revision = chhoti baat.

## Models aur results (test set)

| Model | Kaise kaam karta hai (1 line) | Accuracy | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Dummy | Hamesha bolta "yaad hai" | 0.598 | **0.000** | 0.000 | 0.500 |
| Simple rule | late > 1.5× ya box 0 → bhoolega | 0.633 | 0.934 | 0.672 | 0.683 |
| Perceptron | Weighted sum > 0 → bhoolega | 0.731 | 0.737 | 0.688 | 0.803 |
| Averaged Perceptron | Saare weights ka average | 0.799 | 0.762 | 0.753 | 0.850 |
| Logistic Regression | Sigmoid se probability | 0.798 | 0.760 | 0.751 | 0.850 |
| KNN (k=75) | 75 sabse milte-julte revisions ka vote | 0.797 | 0.692 | 0.732 | 0.847 |
| **Decision Tree (depth 6)** 🏆 | Haan/na sawaalon ka flowchart | **0.800** | **0.792** | **0.761** | **0.855** |
| SVM (RBF) | Sabse chauda gap wali boundary | 0.802 | 0.758 | 0.755 | 0.841 |
| Naive Bayes | Bayes rule, features independent maan ke | 0.787 | 0.687 | 0.722 | 0.842 |

## Har model thoda detail mein

### §3. Baselines: "kya ML ki zaroorat bhi hai?"
- **Dummy**: Accuracy 59.8% dikhta accha, par **recall 0**! Ek bhi forget nahi pakda.
  👉 **Lesson: imbalanced data mein sirf accuracy dekhna dhokha hai.**
- **Simple rule**: Recall 93% par precision sirf 52% (har kisi ko warning de deta hai).
- Asli model ko **dono ko harana** chahiye.

### §4. Perceptron
Sabse simple neuron. Galti hui toh weights thoda khiskao.
**Problem**: classes overlap karti hain, toh weights kabhi rukte nahi, jumpy rehte hain (AUC 0.803).
**Fix: Averaged Perceptron**: saare weights ka average rakho → AUC **0.850** ⬆️

### §5. Logistic Regression
Perceptron jaisa, par **sigmoid** se 0-1 probability deta hai.
Fayda: **padhne mein aasaan**, har weight batata hai feature kitna dhakka deta hai.
Graph: 🟢 green = yaad rakhne mein help, 🔴 red = bhoolne ki taraf.

### §6. KNN
Naye revision ke liye 75 sabse similar purane revisions dhundho, vote lo.
- Training nahi, par prediction **slow** → sirf 20k rows pe train kiya
- k try kiye: k=5 → 0.805, k=25 → 0.840, **k=75 → 0.847**
- Recall kam (0.692), kyunki default cut 0.5 hai. §11 mein theek kiya.

### §7. Decision Tree 🌳
Flowchart: "box 0 hai?" → "2× se zyada late?" → ...

**Overfitting ka live example:**
| Depth | Train AUC | Test AUC |
|---|---|---|
| 3 | 0.844 | 0.844 |
| **6** | **0.855** | **0.855** ← best |
| 12 | 0.872 | 0.847 ⬇️ |
| None (no limit) | 0.880 | 0.843 ⬇️ |

Gehra tree = train pe accha, test pe bura = **ratta maar raha hai (overfitting)**.

`min_samples_leaf=50`: bina iske tree ne kuch midnight revisions se ek chhota leaf banaya aur 23 din late problem ko "0% risk" bol diya. Ab har leaf mein kam se kam 50 examples.

### §8. SVM
Dono classes ke beech **sabse chauda gap** wali line. RBF kernel = line mud sakti hai.
Rows badhne pe bahut slow, isliye 10k rows pe train.

### §9. Naive Bayes
Bayes rule + maanta hai features independent hain (jo nahi hain: box, days late, overdue ratio jude hue hain, isliye "naive").
Bahut fast, par thoda kamzor.

### §10. Comparison
Table + ROC curves + confusion matrices (6 models ke).

### §11. Threshold chunna 🎚️
Model probability deta hai. Default cut = 0.5. Humne bola: **"80% forgets pakdo"**.
```
Best model: Decision Tree (depth 6)
Threshold 0.45 → recall 0.80, precision 0.72
```

### §12. Student ko kya dikhega 👀
Ek test student ki due list, risk ke hisaab se sorted:

| Problem | Box | Days since | Risk | Label | Asli mein |
|---|---|---|---|---|---|
| coin-change | 0 | 13 | 0.92 | 🔴 revise first | forgot |
| lowest-common-ancestor... | 0 | 13 | 0.89 | 🔴 revise first | forgot |
| koko-eating-bananas | 0 | 13 | 0.82 | 🔴 revise first | forgot |
| ... | | | | 🟢 safe | |

Model ne sahi pakda! 🎯

## Summary
- Accuracy akela dhokha hai (Dummy ne dikhaya)
- Logistic + depth-6 tree: acche + samjhane mein aasaan
- KNN, SVM: badi data pe slow. Naive Bayes: fast par kamzor
- Threshold 0.45 se 80% forgets pakde

---

# 📙 3. `03_ensembles_xai.ipynb` (Unit III)

## Ek line mein
3 hisse: **(A)** models ki team banao, **(B)** best settings dhundho, **(C)** Model 2 "kal skip karega?" aur **kyun** (SHAP, LIME).

---

## Part A: Ensemble methods (models ki team) 👥

### A1. Team kyun jeet-ti hai?
Agar models **alag-alag galtiyan** karein, toh vote mein galtiyan cancel ho jaati hain.
Har model 70% sahi ho, toh majority vote:

| Kitne models | Vote sahi |
|---|---|
| 1 | 70.0% |
| 3 | 78.4% |
| 5 | 83.7% |
| 11 | 92.2% |
| 25 | 98.3% |

(Asli models poori tarah independent nahi hote, toh fayda kam hota hai.)

**Error = Bias + Variance + Noise**
- **Bias** = model bahut simple, pattern miss karta hai (underfitting)
- **Variance** = model bahut jumpy, data badla toh result badla (overfitting)

| Method | Kya kam karta hai | Kaise |
|---|---|---|
| **Bagging** | Variance ⬇️ | Bahut saare gehre trees, random rows pe, average |
| **Boosting** | Bias ⬇️ | Ek ke baad ek chhote trees, har naya pichli galti theek kare |
| **Stacking** | Dono | Ek final model seekhta hai kis model pe kitna bharosa |

### A2-A4. Results (Model 1, ROC-AUC)

| Model | ROC-AUC | Train time |
|---|---|---|
| Single deep tree (no limit) | 0.692 😬 | 0.7 s |
| Bagging (50 deep trees) | 0.842 | 7.0 s |
| Single tree (depth 6) | 0.854 | 0.3 s |
| Stacking (LR + tree + NB) | 0.856 | 1.0 s |
| Random Forest | 0.858 | 3.6 s |
| AdaBoost | 0.858 | 10.5 s |
| **Gradient Boosting** | **0.859** | 26.0 s |
| **HistGradientBoosting** | **0.859** | **1.6 s** ⚡ |

**Key observations:**
- Ek gehra tree: **0.69**. 50 ka average (bagging): **0.84**. Yeh hai **variance kam hona** live! 📈
- **Random Forest** = bagging + har split pe random features → trees aur alag → better
- **AdaBoost**: galat rows ko zyada weight. **Gradient Boosting**: har tree bachi hui galti (gradient) predict karta hai. **HistGB**: numbers ko bins mein daal ke fast version
- **Stacking** trust: logreg 2.21, tree 3.16, **NB -0.10** (NB pe bharosa nahi!)
- Fayda chhota (0.854 → 0.859), kyunki depth-6 tree pehle se accha tha

---

## Part B: Hyperparameter tuning 🎛️

**Parameter** = model khud seekhta hai (tree ke splits)
**Hyperparameter** = hum pehle set karte hain (kitne trees, depth, learning rate)

**Rules:**
- Cross-validation sirf **train data** pe, folds **by student** (`GroupKFold`)
- Test set pe sirf **ek baar** last mein check
- Fast rakhne ke liye 30k rows pe tuning

| Method | Kaise | Tries | Best CV AUC | Time |
|---|---|---|---|---|
| **Grid search** | Har combination try (3×3×2 = 18) | 18 | 0.8576 | 4.6 s |
| **Random search** | 18 random combinations, badi range se | 18 | 0.8573 | 5.6 s |
| **Bayesian (Optuna)** | Pichli tries se seekh ke agla chunta hai (TPE) | 18 | **0.8577** | 11.3 s |

**Test set pe final:** Default HistGB = 0.8593, Tuned = 0.8593. **Barabar!**

👉 **Lesson (viva ke liye accha point):** Jab data saaf ho aur model strong ho, defaults pehle se acche hote hain. Bayesian tab chamakta hai jab ek try **mehenga** ho. Hamesha default se compare karo, phir khushi manao.

---

## Part C: Model 2: kal skip karega? + Explainable AI 🔍

### Data
Har row = ek student ka ek din. Sirf wahi features jo app ko **aaj raat tak pata** hain.
Hidden traits (`discipline`, `night_owl`) **nahi diye**: model ko behaviour se khud seekhna hai.

| Feature | Matlab |
|---|---|
| `active_last7` | pichle 7 din mein kitne din aaya |
| `late_night_today` | aaj raat late padha |
| `tomorrow_weekend` | kal weekend hai |
| `pending_over_cap` | kal ka pending, daily limit se kitna zyada |
| `streak` | lagatar kitne din |
| `days_since_active` | aakhri baar kitne din pehle aaya |
| `forgot_share` | aaj kitne % bhoola |

### Result
```
Train 38,080 | Test 9,520 | skip rate 44.7%
Model 2 (Gradient Boosting) ROC-AUC:  0.724
Simple rule (1 - active_last7):        0.690
F1 0.635 | recall 0.625 | precision 0.646
```
Skip karna mood, exams, kismat pe depend hai, toh perfect score namumkin. Par model rule se better hai. Aur zyada important hai **"kyun"**. 👇

### C1. Explainable AI (XAI) kyun chahiye?
Boosting = 250 trees = **black box** ⬛. Sirf "73% chance tum skip karoge" bolna bekaar hai, student kya kare?

XAI se:
- Student ko **kaunsi aadat** risk badha rahi hai dikhao (actionable)
- Check karo model ne **sensible** cheez seekhi (trust)
- Debug + fairness (har branch ke liye barabar accha)

| | Global | Local |
|---|---|---|
| Sawaal | Model **overall** kaise kaam karta hai? | **Is** student ke liye **aaj** yeh prediction kyun? |
| Tools | Feature importance, Permutation importance, SHAP summary | SHAP waterfall, LIME |

### C2. Feature importance (Global)
- **Built-in importance**: feature kitni baar split mein use hua. Fast, par zyada values wale features ko favour karta hai
- **Permutation importance**: ek feature ko shuffle karo, AUC kitna gira? **Kisi bhi model** pe chalta hai

### C3. SHAP 🎲 (game theory se)
Prediction = ek "inaam". Features ke beech **fairly baanto**.
Har feature ko SHAP value: is prediction ko **kitna upar** (skip ki taraf) ya **neeche** dhakka diya.
`Sab SHAP values + average prediction = model ka output`

**Beeswarm plot kaise padhein:** har dot = ek student-day. Right = skip ki taraf. Red = high value.
- `active_last7` low (blue) → right: **is hafte kam aaya = skip karega**
- `late_night_today` red → right: **raat late = kal skip**
- `tomorrow_weekend` red → right: **weekend fisalta hai**

**Trust check 🕵️:** `year` ka thoda effect dikha, par simulation mein year kabhi skip ke liye use nahi hua! Model ne thoda noise pakda. SHAP ne yeh pakad liya → live jaane se pehle `year` hata sakte hain.

### C4. Local: ek student, ek shaam
```
Student 1, 2026-06-05: skip risk 75% | asli mein agle din skip kiya: True ✅
```
SHAP waterfall chart: har feature ne kitna dhakka diya.

### C5. LIME 🍋
Is ek row ke aas-paas chhote random badlaav karo, black box ka reaction dekho, phir ek **chhota linear model** fit karo jo padhna aasaan ho. Kisi bhi model pe chalta hai (model-agnostic).

**SHAP vs LIME (same student):**
```
SHAP top 5: late_night_today, active_last7, tomorrow_weekend, pending_over_cap, streak
LIME top 5: tomorrow_weekend, late_night_today, streak, pending_over_cap, forgot_share
Agree on 4: late_night_today, pending_over_cap, streak, tomorrow_weekend ✅
```
Do alag tarike, same jawab → explanation pe bharosa.

### C6. Student ko message 💬
XAI ka asli point: student ko chart nahi, **ek simple aadat ka tip**:
```
🟠 Skip risk tomorrow: 75%
   Why: You studied late tonight. Late nights usually mean a skipped next day.
   Try: Set a 10-min plan for tomorrow evening.
```
Logic: sabse zyada skip ki taraf dhakka dene wala feature dhundho → uska **pehle se likha hua** tip dikhao. (AI tip nahi banata, sirf chunta hai.)

### C7. Trustworthiness ✅
1. **Calibration**: model bole 70%, toh sach mein ~70% skip karein? (diagonal ke paas = imaandaar %)
2. **Fairness**: har branch (CSE, IT, ECE...) ke liye ROC-AUC barabar?
3. **Sensible signals**: backlog, late night, recent activity, wahi jo ek mentor bolega

**Model card:**
| | |
|---|---|
| Purpose | Kal skip karne wale student ko ek tip se nudge |
| Data | Simulated, asli data pe retrain zaroori |
| Use NAHI kiya | Naam, email, gender, personal data, hidden traits |
| Limits | Exams, bimari, mood nahi dikhta. Nudge hai, saza nahi |
| Human check | Tips humne likhe, model sirf chunta hai |

---

# 📕 4. `04_regression.ipynb` (Unit IV)

## Ek line mein
**Model 3:** Is revision mein **kitne minute** lagenge? ⏱️

**App mein fayda:** Thaka hua student raat 11 baje sochta hai "mere paas 20 minute hain". App bolega **"Today's plan: ~18 min"** aur sirf woh problems dega jo fit hon.

## §1. Regression workflow (6 steps)
1. Target (`minutes`) + features jo revision **shuru hone se pehle** pata hon
2. EDA
3. Split by student, gande values handle
4. Baseline se shuru, phir simple → complex models
5. Metrics + residuals (galtiyan) dekho
6. Best model app mein

### Data cleaning
```
Minutes khaali (timer nahi chala): 5,330 rows → HATA DIYE
  (features bhar sakte ho, TARGET kabhi nahi! Nakli answer pe seekhna galat hai)
Bache: 103,041 rows
AFK rows (> 60 min, tab khula chhoda): 1.9%
```

## §2. EDA
| Graph | Kya dikha |
|---|---|
| Minutes histogram | Lambi right tail (outliers) |
| log(1 + minutes) | Lagbhag bell shape |
| Difficulty vs minutes | **Seedhi line NAHI**, curve hai → polynomial chahiye |
| Box vs minutes | Box upar = jaldi |
| Mode | Write > recall (quiz) |
| Past minutes | Pehle slow tha = ab bhi slow |

## §3. Regression metrics

| Metric | Matlab | Accha jab |
|---|---|---|
| **MAE** | Average kitne minute galat | chhota |
| **MSE** | Galti ka square ka average (badi galti zyada sazaa) | chhota |
| **RMSE** | √MSE, wapas minutes mein | chhota |
| **R²** | Kitna variation samjhaya (0 = mean jitna, 1 = perfect, negative = mean se bhi bura!) | 1 ke paas |

**Smart trick:** **Train** saare rows pe (asli mein pata nahi kaunsa AFK hai), par **judge** sirf saaf rows pe (< 60 min), kyunki student usi se plan karta hai.

## Saare results (test set, saaf rows)

| Model | MAE (min) ⬇️ | RMSE | R² ⬆️ |
|---|---|---|---|
| Baseline: mean | 5.307 | 6.228 | **-0.293** 😱 |
| Baseline: median | 3.972 | 5.589 | -0.041 |
| Rule: median per difficulty | 3.432 | 4.768 | 0.243 |
| Linear | 3.495 | 4.157 | 0.424 |
| RANSAC (linear) | 2.143 | 3.221 | 0.654 |
| Linear + IQR-cleaned | 2.120 | 3.186 | 0.662 |
| Polynomial (degree 2) | 2.092 | 3.111 | 0.677 |
| Ridge (deg 3) | 2.109 | 3.138 | 0.672 |
| Lasso (deg 3) | 2.107 | 3.142 | 0.671 |
| ElasticNet (deg 3) | 2.106 | 3.142 | 0.671 |
| SVR (RBF) | 1.958 | 3.039 | 0.692 |
| Decision Tree (depth 8) | 1.914 | 2.991 | 0.702 |
| **Random Forest** 🏆 | **1.902** | **2.973** | **0.705** |
| Random Forest (raw, AFK ke saath) | 3.600 | 4.509 | 0.322 |

## Har model detail mein

### §4. Baselines
**Mean ka R² negative** kyun? AFK rows (60-240 min) ne mean ko ~11 min tak kheench diya, jabki normal revision ~7 min ki hoti hai. Mean = buri guess.

### §5. Linear regression
`minutes = w1·x1 + w2·x2 + ... + b`. Squared error kam karta hai.
**Problem:** square ki wajah se **outliers ke liye bahut sensitive**. Ek 200-min row poori line kheench leti hai. MAE 3.495 (rule se bhi bura!).

### §6. RANSAC ⭐ (humari "tab khula" problem ka perfect ilaaj)
```
1. Chhota random sample lo, line fit karo
2. Kitne rows line ke paas hain (inliers) gino
3. Bahut baar repeat, sabse zyada inliers wali line rakho
4. Sirf inliers pe dobara fit
```
AFK rows kabhi inlier nahi bante, toh line nahi kheench paate.
```
RANSAC ne 8.7% rows outlier maare aur 100% asli AFK rows pakde! 🎯
MAE: 3.495 → 2.143
```
Keemat: kuch asli slow revisions bhi hata diye (AFK 1.9% tha, isne 8.7% hataye). `residual_threshold` yeh trade-off control karta hai.

**IQR cleaning** (notebook 01 wala) bhi try kiya → MAE 2.120 (thoda better).

### §7. Polynomial regression
Linear model hi hai, par **naye features**: `diff²`, `diff·box`, ...
Isse seedhi line wala model **curve** follow kar sakta hai.

| Degree | Features | Train MAE | Test MAE |
|---|---|---|---|
| 1 | 27 | 1.923 | 2.179 |
| **2** | 55 | 1.884 | **2.123** ← best |
| 3 | 139 | 1.881 | 2.133 |
| 4 | 349 | 1.876 | 2.135 |

Degree 3, 4 = **sau features**, koi fayda nahi (bas noise fit kar rahe hain). **Degree 2 kaafi hai.**

### §8. Regularization 🔒
Bahut saare polynomial features → weights pagal ho jaate hain (overfitting). Fix: **bade weights pe penalty**.

| Type | Penalty | Kya karta hai |
|---|---|---|
| **Ridge (L2)** | weights² | Sab weights thoda chhota |
| **Lasso (L1)** | \|weights\| | Kuch weights **bilkul 0** → **feature selection** bhi! |
| **ElasticNet** | dono ka mix | Beech ka |

```
Lasso ne 139 mein se 76 weights exactly 0 kar diye
```
`alpha` = penalty ki taakat. Lasso path graph: alpha badhao → weights 0 ki taraf.

### §9. SVR (Support Vector Regression)
Prediction ke aas-paas `epsilon` chaudi **tube (nali)**. Tube ke andar galti = free. Sirf bahar wale points model ko shape dete hain → chhota noise ignore. RBF se mud sakta hai. Slow, toh 8k rows pe. MAE **1.958**.

### §10. Decision Tree + Random Forest
Regression tree: har leaf apne rows ke **average minutes** predict karta hai.

| Depth | Train MAE | Test MAE |
|---|---|---|
| 4 | 1.897 | 2.175 |
| **8** | 1.661 | **1.914** ← best |
| 16 | 1.580 | 1.952 (overfit) |

Random Forest = bahut saare trees ka average → **MAE 1.902** 🏆
Trees ko polynomial features nahi chahiye, curves khud pakad lete hain.

**Bada lesson:** Same Random Forest **gande data** (AFK ke saath) pe → MAE **3.600** (lagbhag double!).
👉 **Strong model bhi gande data pe fail hota hai. Data cleaning zaroori hai.**

### §11. Comparison + Residuals
- Predicted vs real graph: red diagonal ke paas = accha
- Residuals (real − predicted) graph: **koi strong pattern nahi = accha** (model ne systematic galti nahi ki)

### §12. Student ko kya dikhega: time mein fit plan 📅
**Model 3 (minutes) + Model 1 (forget risk) ek saath:**
1. Har due problem ka minute aur risk predict karo
2. Risk ke hisaab se sort (sabse risky pehle)
3. Jab tak time budget mein fit ho, add karte jao

```
Saari 6 due problems: ~55 min (asli: 45 min)
"Mere paas 10 min hain" → 1 problem, ~9 min:  [trapping-rain-water]
"Mere paas 20 min hain" → 3 problems, ~18 min: [trapping-rain-water,
                                                 kth-largest-element-in-an-array,
                                                 maximum-depth-of-binary-tree]
```
(Note: 20 min mein coin-change (12.1 min) skip hua kyunki fit nahi hota tha, toh chhoti problems aa gayi. Yeh "greedy" plan hai.)

## Summary
- Minutes difficulty pe **curve** mein depend → polynomial + trees > seedhi line
- Outliers plain linear ko barbaad karte hain, **RANSAC** aur **IQR** theek karte hain, RANSAC ne AFK rows khud dhunde
- **Regularization** weights chhote rakhta hai, **Lasso** bekaar features hatata hai
- **Random Forest** best (MAE 1.9 min), Model 1 ke saath "time mein fit" plan

---

# 🔧 5. `build_01.py` ... `build_04.py`: notebooks banane wali scripts

**Kya hain?** Har notebook ko seedha Jupyter mein nahi likha gaya. Python script (`nbformat` library) se **banaya** gaya hai.

```python
md("## heading ...")      # markdown cell jodo
code("print('hi')")       # code cell jodo
nbf.write(nb, "01_eda_preprocessing.ipynb")   # notebook file likho
```

**Kyun?**
- Script git mein saaf dikhti hai (notebook JSON bahut gandi hoti hai, 400-650 KB!)
- Kuch badalna ho → script badlo → notebook dobara banao

**Kaise chalayein:**
```bash
.venv/bin/python ml/notebooks/build_01.py                    # notebook banao (khaali outputs)
.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
    ml/notebooks/01_eda_preprocessing.ipynb                   # chala ke outputs bharo
```

> ⚠️ **Dhyan do:** `build_01.py` chalane se `01_eda_preprocessing.ipynb` **overwrite** ho jayegi. Agar aapne notebook mein khud kuch badla hai (git status mein `01_eda_preprocessing.ipynb` modified dikh raha hai), toh pehle backup lo.

---

# 🏃 6. Sab kuch shuru se kaise chalayein

```bash
cd placement-guide
pip install -r ml/requirements-ml.txt          # ML libraries (ek baar)

.venv/bin/python ml/data/simulate.py            # Step 1: nakli data banao
                                                #   → ml/data/generated/*.csv

cd ml/notebooks
jupyter notebook                                # Step 2: browser mein kholo
# Order mein chalao: 01 → 02 → 03 → 04
```

> Notebooks `ml/notebooks/` folder se chalni chahiye (`sys.path.insert(0, Path.cwd().parent)` se `features.py` milta hai).

---

# 🎓 7. Viva cheat sheet (sabse zaroori points)

| Sawaal | Jawab |
|---|---|
| Data kahan se? | Simulated (400 students, 120 din), Ebbinghaus forgetting curve pe based, asli app jaise columns |
| Split kaise kiya? | **By student** (GroupShuffleSplit), taaki model student ko ratta na maare |
| Data leakage kaise roka? | Past features sirf **pichle** rows se, preprocessing Pipeline mein (sirf train pe fit), SMOTE sirf train pe |
| Accuracy kyun kaafi nahi? | Dummy ne 59.8% accuracy li par recall 0 |
| Recall kyun important? | Miss kiya forget = problem fade. Extra revision = chhoti cheez |
| Best Model 1? | Depth-6 tree (0.855) single mein; HistGB (0.859) overall, fast bhi |
| Overfitting ka example? | Tree depth None: train 0.880, test 0.843 |
| Bagging kya karta hai? | Variance kam: 1 deep tree 0.69 → 50 trees 0.84 |
| Tuning se kitna fayda? | Lagbhag kuch nahi (0.8593 = 0.8593), defaults pehle se acche |
| SHAP vs LIME? | SHAP = game theory, fair baantna. LIME = aas-paas chhota linear model. Dono ne 4/5 features pe agree kiya |
| XAI ka app mein use? | Black box ke number ki jagah student ko ek habit tip |
| RANSAC kyun? | AFK outliers khud ignore karta hai, 100% pakde |
| Mean baseline R² negative kyun? | AFK rows ne mean upar kheench diya |
| Lasso vs Ridge? | Lasso weights ko exactly 0 karta hai (feature selection), Ridge sirf chhota |
| Best Model 3? | Random Forest, MAE 1.9 min, R² 0.705 |
| Clean data kitna zaroori? | Same RF gande data pe MAE 1.9 → 3.6 |

---

# ⚠️ 8. Imaandaar kamiyan (pehle se jaan lo, viva mein kaam aayengi)

1. **Data nakli hai.** Asli students aane pe retrain karna padega. Numbers asli duniya ke nahi hain.
2. **"Imbalanced" thoda hi hai.** Forgot = 40.7%, toh 60/40 split. Bahut zyada imbalanced nahi (jaise fraud mein 1%).
3. **Model 4 (time series) nahi bana.** Notebook 01 ki table aur 04 ka "Next" `05_time_series.ipynb` bolte hain, par woh file nahi hai.
4. **Hidden truth pata hai.** AFK rows ka pata sirf isliye hai kyunki data humne banaya. Asli mein yeh label nahi milega.
5. **App mein abhi connect nahi.** Models notebooks mein hain, app ke "Today" list mein abhi use nahi ho rahe.

---

*Yeh guide asli notebook outputs se banayi gayi hai (2026-11-25). Notebook dobara chalane pe numbers thode badal sakte hain agar data ya seed badla.*
