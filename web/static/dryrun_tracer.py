"""Dry run tracer. Runs the STUDENT'S code one line at a time and records what happened.

This file runs inside the student's own browser (Python in the browser = Pyodide), never on our server.
tests/test_dryrun.py runs the same file with normal Python to prove it is right.

trace(code, stdin_text, max_steps) -> JSON text:
  steps: [{l: line, e: "line" | "call" | "return" | "error", c: call id (0 = main program),
           v: {name: value} of the current function, g: {name: value} outside it, o: output length so far,
           r: returned value (only for "return")}]
  calls: [{id, p: parent id, n: name, a: "i=1, path=[2]", d: depth, s: first step, e: last step, r: returned}]
  out: everything printed · error: {type, msg, line} or null · cut: true if we stopped at max_steps
"""
import io
import json
import sys
import types

_SKIP = (types.FunctionType, types.ModuleType, type, types.BuiltinFunctionType, types.MethodType)
_MAX_ITEMS, _MAX_STR = 40, 60


class _TooLong(BaseException):
    pass


def _ser(v, depth=0):
    """A value -> small JSON the page can draw."""
    if v is None or isinstance(v, (bool, int)):
        return {"t": "num", "v": str(v)} if isinstance(v, int) and not isinstance(v, bool) and abs(v) > 10**15 else {"t": "val", "v": v}
    if isinstance(v, float):
        return {"t": "num", "v": repr(round(v, 6))}
    if isinstance(v, str):
        return {"t": "str", "v": v[:_MAX_STR], "more": len(v) > _MAX_STR}
    if depth >= 3:
        return {"t": "obj", "v": repr(v)[:_MAX_STR]}
    if isinstance(v, (list, tuple)):
        return {"t": "list" if isinstance(v, list) else "tuple", "v": [_ser(x, depth + 1) for x in v[:_MAX_ITEMS]], "n": len(v)}
    if isinstance(v, (set, frozenset)):
        try:
            items = sorted(v)
        except TypeError:
            items = list(v)
        return {"t": "set", "v": [_ser(x, depth + 1) for x in items[:_MAX_ITEMS]], "n": len(v)}
    if isinstance(v, dict):
        return {"t": "dict", "v": [[_ser(k, depth + 1), _ser(x, depth + 1)] for k, x in list(v.items())[:_MAX_ITEMS]], "n": len(v)}
    try:
        from collections import deque
        if isinstance(v, deque):
            return {"t": "list", "v": [_ser(x, depth + 1) for x in list(v)[:_MAX_ITEMS]], "n": len(v)}
    except Exception:
        pass
    return {"t": "obj", "v": repr(v)[:_MAX_STR]}


def _short(v):
    text = repr(v)
    return text if len(text) <= 24 else text[:21] + "..."


def _vars(d):
    return {k: _ser(v) for k, v in d.items() if not k.startswith("__") and not isinstance(v, _SKIP)}


def trace(code, stdin_text="", max_steps=800):
    steps, calls, stack = [], [], [0]          # stack of call ids; 0 = the main program
    out = io.StringIO()
    result = {"steps": steps, "calls": calls, "out": "", "error": None, "cut": False}
    try:
        program = compile(code, "<student>", "exec")
    except SyntaxError as err:
        result["error"] = {"type": "SyntaxError", "msg": err.msg or "bad syntax", "line": err.lineno or 1}
        return json.dumps(result)
    env = {"__name__": "__main__"}

    def add(frame, event, extra=None):
        if len(steps) >= max_steps:
            raise _TooLong()
        in_main = frame.f_code.co_name == "<module>"
        step = {"l": frame.f_lineno, "e": event, "c": stack[-1], "o": out.tell(),
                "v": _vars(frame.f_locals), "g": {} if in_main else _vars(env)}
        if extra is not None:
            step["r"] = extra
        steps.append(step)

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != "<student>":
            return None
        name = frame.f_code.co_name
        if event == "call":
            if name == "<module>":
                return tracer
            if name in ("<listcomp>", "<genexpr>", "<dictcomp>", "<setcomp>", "<lambda>"):
                return None                      # too noisy to step through
            code_obj = frame.f_code
            names = code_obj.co_varnames[:code_obj.co_argcount + code_obj.co_kwonlyargcount]
            args = ", ".join(f"{n}={_short(frame.f_locals.get(n))}" for n in names)
            call = {"id": len(calls) + 1, "p": stack[-1], "n": name, "a": args, "d": len(stack), "s": len(steps), "e": None, "r": None}
            calls.append(call)
            stack.append(call["id"])
            add(frame, "call")
        elif event == "line":
            add(frame, "line")
        elif event == "return" and name != "<module>":
            call = calls[stack[-1] - 1]
            add(frame, "return", _ser(arg))
            call["e"], call["r"] = len(steps) - 1, _short(arg)
            stack.pop()
        return tracer

    old_in, old_out = sys.stdin, sys.stdout
    sys.stdin, sys.stdout = io.StringIO(stdin_text), out
    try:
        sys.settrace(tracer)
        exec(program, env)
    except _TooLong:
        result["cut"] = True
    except SystemExit:
        pass
    except BaseException as err:                 # the student's bug: show it on the line where it happened
        sys.settrace(None)
        line, tb = None, err.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == "<student>":
                line = tb.tb_lineno
            tb = tb.tb_next
        msg = str(err) or type(err).__name__
        if isinstance(err, EOFError):
            msg = "input() was called but there is no more input. Fill the Input box."
        if isinstance(err, RecursionError):
            msg = "The function called itself too many times. Check the base case (when should it stop?)."
        result["error"] = {"type": type(err).__name__, "msg": msg[:200], "line": line or (steps[-1]["l"] if steps else 1)}
        if steps and len(steps) < max_steps + 1:
            steps.append({**steps[-1], "l": result["error"]["line"], "e": "error"})
    finally:
        sys.settrace(None)
        sys.stdin, sys.stdout = old_in, old_out
    for call in calls:                           # calls cut off by an error or the step limit
        if call["e"] is None:
            call["e"] = len(steps) - 1
            call["open"] = True
    result["out"] = out.getvalue()[:5000]
    return json.dumps(result)
