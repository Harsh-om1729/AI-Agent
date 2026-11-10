# Demo Guide: har feature kaise use karein aur kaise dikhayein

> Ye file kisi bhi **naye insaan** ke liye hai (dost, teacher, examiner, ya tum khud 2 mahine baad).
> Isme hai: setup → app ke saare features → ML project ke 4 models → **10 minute ka demo script** → viva ke sawal.
>
> Architecture (andar se kaise kaam karta hai) ke liye `ARCHITECTURE.md` padho.
> ML ka plan aur syllabus mapping `ML_PLAN.md` mein hai.
>
> Last updated: 2026-11-17

---

## Part 0 · Setup (pehli baar, 5 minute)

### App chalao
```bash
cd placement-guide
python3 run.py
```
Browser mein kholo: **http://127.0.0.1:8000**

- `.env` file nahi hai, to app **DEMO mode** mein chalta hai (sirf Two Sum). Ye bhi theek hai.
- AI features ke liye `.env` mein free key daalo: `GROQ_API_KEY=...` (Gemini / OpenRouter optional)
- Revise list khaali dikhe to problems database mein daalo:
  ```bash
  .venv/bin/python scripts/seed_db.py
  ```

### ML project chalao
```bash
.venv/bin/pip install -r ml/requirements-ml.txt     # ek baar
.venv/bin/python ml/data/simulate.py                # fake students ka data banao (~3 sec)
.venv/bin/jupyter lab ml/notebooks                  # notebooks kholo
```

> 💡 **Demo se ek din pehle** dono cheezein chala ke dekh lo. Notebooks mein graphs pehle se saved hain,
> to internet ya data na ho tab bhi dikha sakte ho.

---

# Part A · App ke features (student ki nazar se)

App ke 3 main pages hain: **Home | DSA | Notebook** (phone pe neeche bar mein).
DSA page ke andar 2 tabs hain: **🔁 Revise | 🧩 Guided**. (Purana Sheet tracker ab Revise ke andar **📊 Topics** card hai.)

## A1. 🏠 Home: "Aaj kya karna hai?"
**Kya hai:** student ke din ka plan aur progress, ek nazar mein.

**Kaise use karein:**
1. Login ke baad Home khulta hai
2. **🎯 Today's mission**: 2-3 chhote kaam (jaise "Revise 4 problems"). Tap karo, seedha wahan pahunch jaoge
3. Upar number cards: streak 🔥, level, solved, time
4. **📈 This week**: 7 din ka chart
5. **🗳️ What should we build next?**: agla module chuno (Aptitude, Core CS…)

**Bina login ke:** "▶ Try Two Sum now · 2 min" dabao. Ye 1-click demo hai.

**Demo mein kya bolo:** *"Student 10 second ke andar kuch karta hai. Har kaam pe XP milta hai, aur din ke end mein kal ka teaser milta hai."*

---

## A2. 🔁 Revise: "Solve anywhere, revise here" (main feature)
**Kya hai:** student LeetCode/GFG pe problem solve karta hai. Hamari site pe wo problem **yaad rakhna** seekhta hai (spaced repetition: 1 → 3 → 7 → 15 → 30 din).

**Kaise use karein:**
1. **👋 Tick everything you've already solved**: list mein jo problems pehle solve ki hain unhe tick karo. Har ek ko apni "yaad rehne ki date" mil jaati hai
2. **➕ Add a problem you solved**: list mein nahi hai? Apni problem + approach likho. AI usse saaf key points bana deta hai
3. **📅 Today**: aaj ki due problems. Har problem pe 2 tarike:
   - ✍️ **Write from memory**: approach yaad se likho → **Check my memory** → AI batata hai kaun se key points yaad the ✅ aur kaun se bhool gaye ❌
   - 🧠 **Recall quiz**: 30 second, pattern aur complexity chuno
4. Result se agli date tay hoti hai: yaad tha → door, thoda → same, bhool gaya → kal
5. **🧠 My memory**: har problem ka status 🟢 in memory / 🟡 fading / 🔴 forgotten

**AI na chale to:** "mark yourself" aata hai. Student key points dekh ke khud tick kar leta hai. App kabhi atakta nahi.

**Demo mein kya bolo:** *"Students 300 problems solve karte hain aur 2 mahine baad aadhi bhool jaate hain. Ye app unhe sahi din pe yaad dilata hai."*

---

## A3. 📊 Topics (purana Sheet tracker, ab Revise ke andar)
**Kya hai:** topic-wise progress (Arrays, Two Pointers, DP, Linked List…) ek nazar mein, aur topic chun ke kaam karna.

**Kaise use karein:**
1. Revise page pe **📊 Topics** card: har topic ka tile, jisme `done/total`, progress bar, aur 🟢🟡🔴 (kitni yaad hain / fading / bhool gaye)
2. Upar **Easy x/y · Medium · Hard**: tap karo to sirf wahi level dikhega
3. **🎯 Focus here**: wo topic jisme sabse zyada problems fade ho rahi hain, "show them" dabao
4. **Tile pe tap karo** (jaise DP): "Add a problem" list aur "My problems" dono sirf DP dikhayenge. "✕ show all" se wapas sab
5. **➕ New topic**: apna topic banao (jaise Tries, Segment Tree). Apni problem add karte waqt topic chuno, ya "➕ New topic…"
6. Apni add ki hui problem ka topic baad mein badlo: My problems mein **🏷 change topic**
7. "Add your own" mein pehle link paste karo, title khud ban jaata hai (link kabhi kholte nahi)

**Demo mein kya bolo:** *"Ek hi jagah: kya solve kiya, kya yaad hai, aur kaun sa topic kamzor hai."*

---

## A4. 🧩 Guided: ek problem, step by step
**Kya hai:** jo problem samajh nahi aati, use 5 chhote steps mein todna. Har step pe sawal pehle, jawab baad mein.

**Kaise use karein:**
1. **📚 Our questions** se problem chuno, ya **✍️ Paste your own problem** (login + AI key chahiye)
2. Steps: Understand → 🐢 Brute force → Cost → Key insight → Right tool. Har step pe option chuno, turant feedback milta hai
3. Steps ke baad 2 games: **"Be the computer"** (solution ko example pe trace karo) aur **"Build the code"** (2-3 blanks bharo)
4. 🧠 **25-min think timer**: poora solution 25 min ya Accepted ke baad hi khulta hai (pehle khud socho)
5. End mein "How did it feel?" pucha jaata hai. 😓 Hard choose kiya to problem din 1, 3, 7 pe wapas aati hai

---

## A5. 💻 Code, Run, Submit, Dry run
Problem ke andar tabs: **💻 Code | ✏️ Draw | 📝 Notes**

| Button | Kya karta hai |
|---|---|
| **▶ Run** | Code Judge0 sandbox pe chalta hai (hamare server pe kabhi nahi). `JUDGE0_KEY` chahiye |
| **🧪 Run examples / 🚀 Submit** | examples ya hidden tests. Pehla Accepted = +20 XP |
| **🔍 Dry run** | **Apna** Python code line by line dekho: variables, array pointers (i, j, mid), recursion tree. Browser mein chalta hai, key nahi chahiye |
| **👩‍🏫 Teacher feedback** | AI tumhara code padh ke batata hai: kya achha, kya miss hua, aage kya try karo. Solution kabhi nahi deta |
| **✏️ Draw** | Excalidraw board, rough kaam ke liye |

**Demo tip:** Dry run sabse "wow" feature hai. Binary search likho, 🔍 dabao, aur `low/mid/high` arrows ko chalte hue dikhao.

---

## A6. 📝 Notes + 🧠 Recall quiz
- Har problem pe **📝 Notes** tab: 🔑 key points card (pattern, time, space) + apna note (autosave)
- Problem dobara kholo to "Remember the trick? **Show my note**" dikhta hai
- **🧠 Recall quiz** (Guided tab): bina AI ke quiz, sahi jawab = +2 XP

---

## A7. 📒 Notebook: galtiyon se seekho
1. **❌ Mistakes**: galti likho, ek tap mein tag lagao (Off-by-one, Edge case, Wrong pattern, Too slow…), phir **Log it**
2. **🎯 Your top mistake**: tumhari sabse common galti
3. **🃏 Quick review**: 10 purani galtiyan flash cards ki tarah
4. **🔁 Missed in revision**: revise karte waqt jo key points bhoole, wo apne aap yahan aa jaate hain
5. **🧩 Patterns**: har pattern ka ek note. "⤢ Big page" se full screen likho
6. **📅 Coming back**: kaun si problem kab wapas aayegi

---

## A8. 👩‍🏫 Tutor (doubt helper)
Guided problem mein doubt poocho. Tutor **hint ladder** se jawab deta hai: hint 1 → 2 → 3, kabhi poora solution nahi. Jawab hamare checked notes se aata hai (RAG), isliye AI apni taraf se baatein nahi banata.

---

# Part B · ML project: "Smart Revision Coach"

> Subject: Supervised Learning. Saare notebooks `ml/notebooks/` mein hain, aur har ek ek Unit cover karta hai.
> Data **simulated** hai (400 students, 120 din, asli 50 problems). Viva mein ye seedha bata do.

## B0. Data kahan se aaya? (`ml/data/simulate.py`)
- Har fake student ki apni aadat hai: discipline, raat ko padhna, skill
- Forgetting curve: jitna late revise karo, utna zyada bhoolo
- Weekend pe kam aate hain, mid-sem exams mein activity girti hai
- Mess jaan-bujh ke daala hai: 5% time missing, 2% "tab khula chhoda" (60-240 min), "forgot" kam
- Columns asli app ki tables jaise hain, to real students aate hi wahi code chalega

## B1. Notebook 01 · EDA + Preprocessing (Unit I)
**Dikhao:** "Forget rate by box" graph (box badha → bhoolna kam) + mutual information chart (`overdue_ratio` sabse strong)

**Bolo:** *"Split student ke hisaab se kiya hai (GroupShuffleSplit). Test wala koi student training mein nahi hai, to model student ko ratta nahi maar sakta."*

## B2. Model 1 · "Kya ye problem bhool jayega?" (Notebook 02, Unit II)
**Use in app:** Today ki list mein jo problem sabse jaldi bhoolne wali hai, wo pehle aati hai: 🔴 revise first / 🟡 fading / 🟢 safe

**Result:** 6 classifiers + 2 baselines. Best = Decision Tree, **ROC-AUC 0.85**. Threshold 0.45 pe 80% forgets pakde jaate hain.

**Dikhao:** comparison table → ROC curves → demo table (12 din late problem ka 92% risk aaya, aur student sach mein bhool gaya)

**Bolo:** *"Dummy model ki accuracy 60% hai, phir bhi wo ek bhi forget nahi pakadta. Isliye humne Recall aur ROC-AUC dekha."*

## B3. Ensembles + Model 2 · "Kal skip karega?" (Notebook 03, Unit III)
**Use in app:** jis student ke skip karne ke chances zyada hain, use **ek chhoti habit tip** milti hai:
> 🟠 Skip risk tomorrow: 75%
> Why: You studied late tonight. Late nights usually mean a skipped next day.
> Try: Set a 10-min plan for tomorrow evening.

**Dikhao:**
1. Bagging: ek deep tree ka AUC 0.69, 50 trees ka 0.84 (variance kam hua)
2. Tuning table: Grid vs Random vs Optuna
3. **SHAP beeswarm** (sabse important graph): kam activity, weekend, chhota streak, late night
4. SHAP waterfall + LIME ek hi student ke liye (5 mein se 4 kaaran same)
5. Calibration + har branch pe fairness

**Bolo:** *"XAI ne hamare model ki galti bhi pakdi: `year` ka asar dikha, jabki data mein tha hi nahi."*

## B4. Model 3 · "Kitna time lagega?" (Notebook 04, Unit IV)
**Use in app:** "Mere paas 20 min hain" → app sabse risky problems chunta hai jo 20 min mein fit hon (Model 1 + Model 3 saath)

**Result:** Random Forest, **MAE 1.9 min** (har revision ka time ~2 min ke farak se)

**Dikhao:** **RANSAC graph** (kaali line outliers se upar khinch gayi, hari line sahi jagah) + "RANSAC caught 100% of AFK rows"

**Bolo:** *"Tab khula chhoda = 3 ghante ka fake time. RANSAC ne bina label ke ye saari rows khud pakad li."*

## B5. Model 4 · Agle 7 din (Notebook 05, Unit V) ⏳ *abhi banna baaki*
Streak warning + weekly XP forecast (AR, MA, ARIMA, SARIMA)

## B6. Pipelines + Deployment (Notebook 06, Unit VI) ⏳ *abhi banna baaki*
`train.py` → joblib → FastAPI `/api/ml/...` → app mein cards

---

# Part C · 10 minute ka demo script

| Time | Kya karo | Kya bolo |
|---|---|---|
| 0:00 | Home page (bina login) | "Placement prep ke liye DSA revision app. Problem: students solve karte hain, phir bhool jaate hain." |
| 0:45 | **▶ Try Two Sum now** → 2 steps karo | "Har screen pe pehle student kuch karta hai, phir turant feedback + XP." |
| 1:45 | Login → **🔁 Revise** → ek problem pe **Write from memory** | "AI key points check karta hai. Next date spaced repetition se tay hoti hai." |
| 3:00 | Code tab → **🔍 Dry run** on binary search | "Student ka apna code browser mein step by step chalta hai." |
| 4:00 | `ML_PLAN.md` ki syllabus table | "Syllabus ka 95% is project mein hai. Data simulated hai, columns asli app jaise." |
| 4:45 | Notebook 02: table + ROC | "Model 1: bhoolne wali problem pehle. AUC 0.85, 80% forgets pakde." |
| 6:15 | Notebook 03: SHAP beeswarm + habit tip | "Model 2 sirf % nahi deta, wajah bhi batata hai. XAI ne humari galti bhi pakdi." |
| 8:00 | Notebook 04: RANSAC graph + 20-min plan | "Model 3: kitna time lagega. RANSAC ne outliers khud pakde." |
| 9:15 | Wrap up | "Next: time series forecast aur models ko FastAPI se app mein live karna." |

**Golden tips:**
- Laptop pe pehle se 3 tabs khol ke rakho: app, `ML_PLAN.md`, Jupyter
- Internet na chale to bhi notebooks ke saved graphs dikha do (cells dobara chalana zaruri nahi)
- Har graph pe pehle **ek line ka matlab** bolo, phir number

---

# Part D · Viva mein aane wale sawal (short jawab)

**Q: Data fake kyun hai?**
App ke abhi real users nahi hain. Simulation asli tables ke columns jaisa hai, aur forgetting curve research pe based hai. Real data aate hi wahi pipeline retrain hogi.

**Q: Accuracy ki jagah ROC-AUC/Recall kyun?**
Data imbalanced hai. Dummy model 60% accuracy deta hai par 0 forget pakadta hai. Forget miss karna mehenga hai, isliye Recall.

**Q: Random split kyun nahi kiya?**
Ek student ki rows dono taraf hoti to model student ko yaad kar leta (leakage). Isliye group split by student.

**Q: Bagging aur Boosting mein farak?**
Bagging: bahut saare trees parallel mein, average → variance kam. Boosting: trees ek ke baad ek, har naya pichhli galti theek karta hai → bias kam.

**Q: SHAP aur LIME mein farak?**
SHAP: game theory, har feature ka fair hissa, global + local dono. LIME: ek row ke aas-paas chhote changes karke ek simple linear model fit karta hai, sirf local.

**Q: Tuning ka fayda kam kyun hua?**
Default settings pehle se achhi thi. Bayesian search tab chamakta hai jab har try mehenga ho.

**Q: RANSAC kaise kaam karta hai?**
Random chhota sample lo → line fit karo → paas wale points (inliers) gino → bahut baar repeat karo → sabse zyada inliers wali line rakho.

**Q: Lasso vs Ridge?**
Ridge saare weights thode chhote karta hai. Lasso kuch weights ko bilkul 0 kar deta hai (feature selection). Hamare case mein 139 mein se 76 zero hue.

**Q: Student ka data AI ko jaata hai?**
Nahi. Password ya personal data kabhi nahi jaata. ML models hamare server pe chalte hain, aur student ka code Judge0 ya browser mein chalta hai.

---

# Part E · Kuch kaam na kare to

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: pandas` | `.venv/bin/pip install -r ml/requirements-ml.txt` |
| Notebook: "reviews.csv missing" | `.venv/bin/python ml/data/simulate.py` |
| Revise list khaali | `.venv/bin/python scripts/seed_db.py` |
| AI features "not available" | `.env` mein `GROQ_API_KEY` daalo, server restart karo |
| Run / Submit kaam nahi karta | `JUDGE0_KEY` chahiye. Tab tak **🔍 Dry run** dikhao |
| Dry run pehli baar slow | Python download hota hai (~15 sec), uske baad turant chalta hai |
| Port 8000 busy | `PORT=8001 python3 run.py` |
