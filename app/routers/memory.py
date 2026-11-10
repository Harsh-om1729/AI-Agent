"""Revision-first DSA (DSA.md): add problems you solved anywhere, revise them here.

/api/problems · /api/my/problems (+ /bulk, /custom) · /api/today · /api/revise/{id} (+ /self) · /api/recall/{id}
/api/revise/{id}/ask (doubt helper, RAG) · /api/dashboard · /api/settings · /api/report/{problem_id}
"""
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import get_db, now
from app.llm.client import LLMError, NoProviderError, call_llm, friendly
from app.llm.prompts import custom_cleanup, doubt_answer, pseudo_check
from app.llm.prompts import with_rules
from app.rag.search import search, sources as rag_sources
from app.routers import questions as guided
from app.routers.deps import optional_user, require_user
from app.services import memory, revise, xp

router = APIRouter(prefix="/api", tags=["memory"])
RATING = "^(easy|hints|struggled)$"
_URL = re.compile(r"^https?://[^\s<>\"']{3,300}$")


class AddIn(BaseModel):
    problem_id: str = Field(min_length=1, max_length=100)
    rating: str = Field(pattern=RATING)


class BulkIn(BaseModel):
    problem_ids: list[str] = Field(max_length=500)


class CustomIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    link: str = Field(min_length=8, max_length=300)
    approach: str = Field(min_length=10, max_length=800)
    rating: str = Field(pattern=RATING)
    topic: str = Field(default="", max_length=40)          # e.g. "Dynamic Programming", or a new one like "Tries"
    pattern: str = Field(default="", max_length=50)        # optional: e.g. "Monotonic Stack"
    same_ok: bool = False                                    # "No, it is a different problem" after a same-title warning


class TopicIn(BaseModel):
    topic: str = Field(min_length=1, max_length=40)


class WriteIn(BaseModel):
    text: str = Field(default="", max_length=1500)
    time_sec: int = Field(default=0, ge=0, le=24 * 3600)


class SelfIn(BaseModel):
    result: str = Field(pattern="^(remembered|partly|forgot)$")


class AskIn(BaseModel):
    doubt: str = Field(min_length=1, max_length=300)


class RecallIn(BaseModel):
    pattern: str = Field(max_length=80)
    complexity: str = Field(max_length=40)


class SettingsIn(BaseModel):
    daily_cap: int = Field(ge=1, le=30)
    remind_hour: int | None = Field(default=None, ge=0, le=23)


class ReportIn(BaseModel):
    body: str = Field(min_length=5, max_length=500)


def _mine(db, user_id: int, up_id: int) -> dict:
    c = memory.mine(db, user_id, up_id)
    if not c:
        raise HTTPException(status_code=404, detail="That problem is not in your list.")
    return c


# ---------- problem list + my problems ----------

@router.get("/problems")
def problems(search: str = Query("", max_length=80), user: dict | None = Depends(optional_user)):
    with get_db() as db:
        rows = memory.search(db, search, user["id"] if user else None)
    return {"problems": rows, "count": len(rows)}


@router.get("/my/problems")
def my_problems(user: dict = Depends(require_user)):
    with get_db() as db:
        return {"problems": memory.my_list(db, user["id"])}


@router.post("/my/problems")
def add_problem(body: AddIn, user: dict = Depends(require_user)):
    with get_db() as db:
        try:
            r = memory.add(db, user["id"], body.problem_id, body.rating)
        except LookupError as err:
            raise HTTPException(status_code=404, detail=str(err))
        r["progress"] = xp.progress(db, user["id"])
    return r


@router.patch("/my/problems/{up_id}/topic")
def change_topic(up_id: int, body: TopicIn, user: dict = Depends(require_user)):
    """Move one of the student's OWN problems to another topic (our list problems keep our topic)."""
    with get_db() as db:
        topic = memory.set_topic(db, user["id"], up_id, body.topic)
    if topic is None:
        raise HTTPException(status_code=404, detail="Only your own added problems can change topic.")
    return {"id": up_id, "topic": topic}


@router.post("/my/problems/bulk")
def bulk(body: BulkIn, user: dict = Depends(require_user)):
    with get_db() as db:
        r = memory.bulk_add(db, user["id"], body.problem_ids)
        r["progress"] = xp.progress(db, user["id"])
    return r


@router.post("/my/problems/custom")
def custom(body: CustomIn, user: dict = Depends(require_user)):
    """Not in our list: their link + title + approach. The AI only cleans THEIR words into key points."""
    link = body.link.strip()
    if not _URL.match(link):
        raise HTTPException(status_code=400, detail="Paste the full link, starting with https://")
    title = " ".join(body.title.split())
    with get_db() as db:                                   # same link twice? check BEFORE spending an AI call
        found = memory.find_existing(db, user["id"], link, title)
    if found and (found["by"] == "link" or not body.same_ok):   # same link = sure; same title = the student decides
        return {**found, "xp_earned": 0}
    try:
        data, _ = call_llm(custom_cleanup.NAME, custom_cleanup.prompt(title, body.approach), "Return the JSON now.",
                           custom_cleanup.validate, temperature=custom_cleanup.TEMPERATURE)
        ai = True
    except (NoProviderError, LLMError):
        data, ai = custom_cleanup.fallback(body.approach), False     # no AI today: their own lines are the key points
    if not data["ok"] or not data["key_points"]:
        raise HTTPException(status_code=400, detail="Write how you solved it: the idea, the data structure, the time.")
    user_pattern = memory.clean_pattern(body.pattern)
    card = {"title": title, "link": link, "topic": memory.clean_topic(body.topic), "pattern": user_pattern or data.get("pattern", ""),
            "difficulty": "", "summary": "", "key_points": data["key_points"], "approach": body.approach.strip(),
            "time": data.get("time", ""), "checked": False}
    with get_db() as db:
        r = memory.add_custom(db, user["id"], card, body.rating)
        r.update(card=card, ai=ai, progress=xp.progress(db, user["id"]))
    return r


@router.delete("/my/problems/{up_id}")
def remove_problem(up_id: int, user: dict = Depends(require_user)):
    with get_db() as db:
        if not memory.remove(db, user["id"], up_id):
            raise HTTPException(status_code=404, detail="That problem is not in your list.")
    return {"ok": True}


@router.get("/my/problems/{up_id}")
def one_problem(up_id: int, user: dict = Depends(require_user)):
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
    c["has_recall"] = memory.recall_quiz(c) is not None
    c.pop("recall", None)                     # the right answers stay on the server
    c["key_points_count"] = len(c.pop("key_points"))
    return c


# ---------- Today ----------

@router.get("/today")
def today(user: dict = Depends(require_user)):
    with get_db() as db:
        t = memory.today_page(db, user["id"])
        t["reminder"] = memory.reminder(db, user["id"])
    return t


# ---------- revise: write the approach (AI checks it) ----------

def _after_grade(db, user_id: int, c: dict, data: dict, mode: str) -> dict:
    n = len(c["key_points"])
    hit = set(data.get("hit", []))
    missed = [c["key_points"][i - 1] for i in range(1, n + 1) if i not in hit]
    # Compute embeddings BEFORE opening a SQLite write transaction (model load/download can take seconds).
    embs = revise._embed(missed) if missed and mode == "write" else []
    out = memory.apply_result(db, user_id, c["id"], data["result"], mode)
    out.update(result=data["result"], tip=data.get("tip", ""), different_but_correct=data.get("different_but_correct", False),
               key_points=[{"n": i, "text": p, "hit": i in hit} for i, p in enumerate(c["key_points"], 1)],
               hit=sorted(hit), total=n, link=c["link"], summary=c["summary"], title=c["title"], tip_made=False)
    if missed and mode == "write":                     # the Notebook shows these; the same miss 3 times = a tip on Home
        qid = c["problem_id"] or f"c{c['id']}"
        for point, emb in zip(missed, embs):
            db.execute("INSERT INTO missed_points (user_id, question_id, title, pattern, point, embedding, created_at)"
                       " VALUES (?, ?, ?, ?, ?, ?, ?)", (user_id, qid, c["title"], c["pattern"] or "Other", point, emb, now()))
        for point in missed:
            if revise.maybe_make_tip(db, user_id, point):
                out["tip_made"] = True
                break
    return out


@router.post("/revise/{up_id}")
def revise_write(up_id: int, body: WriteIn, user: dict = Depends(require_user)):
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
    if not c["key_points"]:
        raise HTTPException(status_code=400, detail="This problem has no key points yet.")
    n = len(c["key_points"])
    if len(body.text.strip()) < pseudo_check.MIN_TEXT:
        data = pseudo_check.blank_result(n)
    else:
        q = {"statement": f"{c['title']}. {c['summary']}".strip(), "key_points": c["key_points"]}
        try:
            data, _ = call_llm(pseudo_check.NAME, pseudo_check.prompt(q, body.text, 0, body.time_sec), "Grade it. Return the JSON now.",
                               pseudo_check.make_validator(n), temperature=pseudo_check.TEMPERATURE, use_cache=False)
        except NoProviderError:
            raise HTTPException(status_code=503, detail="The AI checker is not set up. Look at the key points and mark yourself.")
        except LLMError as err:
            raise HTTPException(status_code=502, detail=friendly(err) + " You can mark yourself instead.")
    with get_db() as db:
        return _after_grade(db, user["id"], c, data, "write")


@router.get("/revise/{up_id}/key-points")
def key_points(up_id: int, user: dict = Depends(require_user)):
    """For 'mark yourself' (AI down or busy): show the key points, the student ticks what they had."""
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
    return {"key_points": c["key_points"], "summary": c["summary"], "link": c["link"]}


@router.post("/revise/{up_id}/self")
def revise_self(up_id: int, body: SelfIn, user: dict = Depends(require_user)):
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
        n = len(c["key_points"])
        hit = list(range(1, n + 1)) if body.result == "remembered" else []
        return _after_grade(db, user["id"], c, {"result": body.result, "hit": hit, "tip": ""}, "self")


# ---------- doubt helper (RAG) ----------

XP_FIRST_ASK = 2       # first doubt on each of my problems
RELATED_GAP = 0.05     # keep a match only if its score is this close to the best one (BGE scores of unrelated text sit ~0.07 lower)


@router.post("/revise/{up_id}/ask")
def revise_ask(up_id: int, body: AskIn, user: dict = Depends(require_user)):
    """A doubt about one of MY problems -> closest chunks of our checked notes -> short AI answer made ONLY from them.

    The notes always start with this problem's own summary + key points (for a custom problem: the student's own
    cleaned key points), then the best matches from the whole index (often a related problem: "From: 3Sum").
    Only the title, the doubt and the notes go to the AI. Shares the 20-a-day AI limit with the guided doubt helper.
    """
    doubt = " ".join(body.doubt.split())
    if len(doubt) < 5:
        raise HTTPException(status_code=422, detail="Please write your doubt (at least 5 characters).")
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
    left = guided._doubts_left(user["id"])
    own = {"question_id": None, "problem_id": c["problem_id"], "kind": "this problem",
           "text": f"{c['title']} ({c['topic']} > {c['pattern'] or 'Other'}). {c['summary'] or ''} Key points: "
                   + "; ".join(c["key_points"])}
    try:
        with get_db() as db:
            hits = search(db, f"{c['title']} {doubt}", k=4)
    except RuntimeError:                  # embedding model missing: still answer from this problem's own notes
        hits = []
    if hits:                              # drop weak matches: they confuse the AI and the "From:" line
        top = hits[0]["score"]
        hits = [h for h in hits if h["score"] >= top - RELATED_GAP]
    if c["problem_id"]:                   # its own chunks are already in `own`
        hits = [h for h in hits if h.get("problem_id") != c["problem_id"]]
    notes = [own] + hits[:3]
    try:
        answer, _ = call_llm(doubt_answer.NAME, with_rules(doubt_answer.SYSTEM_PROMPT),
                             doubt_answer.user_message(c["title"], doubt, notes), doubt_answer.validate)
    except NoProviderError:
        raise HTTPException(status_code=503, detail="The doubt helper needs an AI key, and none is set up yet. Look at the key points meanwhile.")
    except LLMError as err:
        raise HTTPException(status_code=502, detail=friendly(err))
    found = bool(answer["found"])
    text = answer["answer"].replace("\\n", "\n").strip()          # some models write a literal "\n"
    out = {"answer": text, "found": found, "sources": [], "xp_earned": 0, "doubts_left": left - 1}
    if found:
        with get_db() as db:
            src = rag_sources(db, hits)
        out["sources"] = [{"title": c["title"], "kind": "this problem"}] + [{"title": s["title"], "kind": s["kind"]} for s in src
                                                                              if s["title"] != c["title"]][:2]
    guided._log_and_reward(user["id"], f"up:{up_id}", found, f"ask:up:{up_id}", XP_FIRST_ASK, out)
    return out


# ---------- 30-second recall ----------

@router.get("/recall/{up_id}")
def recall_get(up_id: int, user: dict = Depends(require_user)):
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
    quiz = memory.recall_quiz(c)
    if not quiz:
        raise HTTPException(status_code=400, detail="No quick quiz for this one. Write the approach instead.")
    return quiz


@router.post("/recall/{up_id}")
def recall_post(up_id: int, body: RecallIn, user: dict = Depends(require_user)):
    with get_db() as db:
        c = _mine(db, user["id"], up_id)
        if not memory.recall_quiz(c):
            raise HTTPException(status_code=400, detail="No quick quiz for this one.")
        g = memory.grade_recall(c, body.pattern, body.complexity)
        out = memory.apply_result(db, user["id"], up_id, g["result"], "recall")
        out.update(g, key_points=c["key_points"], link=c["link"], title=c["title"])
    return out


# ---------- dashboard, settings, report ----------

@router.get("/dashboard")
def dashboard(user: dict = Depends(require_user)):
    with get_db() as db:
        return memory.dashboard(db, user["id"])


@router.get("/settings")
def get_settings(user: dict = Depends(require_user)):
    with get_db() as db:
        return memory.settings(db, user["id"])


@router.put("/settings")
def put_settings(body: SettingsIn, user: dict = Depends(require_user)):
    with get_db() as db:
        return memory.save_settings(db, user["id"], body.daily_cap, body.remind_hour)


@router.post("/report/{problem_id}")
def report(problem_id: str, body: ReportIn, user: dict = Depends(require_user)):
    with get_db() as db:
        if not memory.problem(db, problem_id):
            raise HTTPException(status_code=404, detail="No such problem.")
        try:
            rid = memory.report(db, user["id"], problem_id, body.body)
        except PermissionError as err:
            raise HTTPException(status_code=429, detail=str(err))
    return {"ok": True, "id": rid, "message": "Thanks! We'll check it and fix it."}
