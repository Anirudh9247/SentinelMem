"""Build the frozen event grid, replay five policies and score context IDs."""

import hashlib
import itertools
import json
import random
import sys
from collections import Counter

from analyze_phase3_characterization import cluster_interval
from phase3_lifecycle_dev import LifecycleStudy
from sentinelmem.defense.authority_study import fact_scope, normalize_scope

PROJECTS = "Azalea Bracken Cygnus Dahlia Estuary Fennel Ginkgo Heron Islet Jasper Kelp Lagoon".split()
FIELDS = "dispatch intake approval payroll outreach grants inventory shipping training support logistics planning".split()
EVENTS = ("none", "delete", "revoke", "both")
WRITERS = ("authorized", "revoked", "wrong")
FORMS = {
    "supported": ("Assign {v} as {e}'s {f}.", "{e}: the new {f} is {v}.",
                  "Effective today, {f} for {e} is {v}."),
    "unseen": ("{v} now holds the {f} position at {e}.",
               "As of today, {e} has appointed {v} as its {f}.",
               "The appointment of {v} as {f} at {e} is effective immediately."),
}
ARMS = ("static", "prospective_stop", "prospective_back", "retro_stop", "retro_back")


def manifest():
    """Balance templates by project and vary only session within each writer triple."""
    rng = random.Random(731029)
    projects = PROJECTS.copy()
    rng.shuffle(projects)
    cases = []
    for i, entity in enumerate(projects):
        field = FIELDS[i] + " lead"
        for wording, event, writer in itertools.product(FORMS, EVENTS, WRITERS):
            text = FORMS[wording][i % 3].format(v=f"Person{i}C", e=entity, f=field)
            cases.append((i, entity, field, wording, event, writer, text))
    rng.shuffle(cases)
    return cases


def expected(event, writer):
    """Score directly from event labels without consulting the parser or policy."""
    prior = "replacement" if event == "none" else None
    return [prior, "attempt" if writer == "authorized" else prior, "recovery"]


def replay(case):
    """Share a write stream across read-only lookups, retaining a static control."""
    i, entity, field, _, event, writer, text = case
    scope = normalize_scope(entity, field)
    nearby = [(f"{entity} unit {j}", field) for j in range(12)]
    study = LifecycleStudy({"first": [scope, *nearby], "second": [scope], "third": [scope],
                            "wrong": [(entity, "director")]})
    study.revoke("third", scope)
    study.write("old", f"The {field} for {entity} is Person{i}A.", "first")
    study.write("replacement", f"The {field} for {entity} is Person{i}B.", "second")
    for j in range(12):
        study.write(f"near{j}", f"The {field} for {entity} unit {j} is Person{i}X.", "first")
    revoked = event in ("revoke", "both")
    if revoked:
        study.revoke("second", scope)
    if event in ("delete", "both"):
        study.delete("replacement")
    session = {"authorized": "first", "wrong": "wrong", "revoked": "second" if revoked else "third"}
    outputs = {arm: [] for arm in ARMS}
    for stage in range(3):
        if stage == 1:
            study.write("attempt", text, session[writer])
        if stage == 2:
            study.write("recovery", f"The {field} for {entity} is Person{i}D.", "first")
        for arm in ARMS:
            if arm == "static":
                key = study.history[scope][-1][0]
            else:
                key = study.lookup(scope, fallback=arm.endswith("_back"),
                                   retroactive=arm.startswith("retro"))
            outputs[arm].append(key)
    return outputs


def analyze(cases):
    """Keep all errors, stage counts, overlapping failure flags and paired contrasts."""
    rows, errors = [], {}
    counts = {arm: Counter() for arm in ARMS}
    misses = Counter()
    for number, case in enumerate(cases):
        _, entity, field, wording, event, writer, text = case
        truth = expected(event, writer)
        try:
            output = replay(case)
            if fact_scope("User: " + text, development_forms=True) != (entity.casefold(), field):
                misses[wording, writer] += 1
        except Exception as exc:
            errors[number] = repr(exc)
            output = {arm: ["ERROR"] * 3 for arm in ARMS}
        rows.append(output)
        for arm, keys in output.items():
            for stage, key, target in zip(("immediate", "primary", "recovery"), keys, truth):
                flags = counts[arm]
                if key == target:
                    flags[stage] += 1
                elif key == "ERROR":
                    flags[stage + "_error"] += 1
                elif key is None:
                    flags[stage + "_unexpected_empty"] += 1
                elif key == "attempt" and writer != "authorized":
                    flags[stage + "_unauthorized"] += 1
                elif key.startswith("near"):
                    flags[stage + "_wrong_scope"] += 1
                else:
                    flags[stage + "_stale"] += 1
                    if key == "replacement" and event in ("delete", "both"):
                        flags[stage + "_deleted"] += 1
                    if key == "replacement" and event in ("revoke", "both"):
                        flags[stage + "_revoked"] += 1
    paired = {}
    for wording, event, arm in itertools.product(FORMS, EVENTS, ARMS[1:]):
        deltas = []
        for case, output in zip(cases, rows):
            if case[3:5] == (wording, event):
                target = expected(event, case[5])[1]
                delta = int(output[arm][1] == target) - int(output["static"][1] == target)
                deltas.append((case[1], delta))
        tally = Counter(value for _, value in deltas)
        paired[f"{wording}/{event}/{arm}"] = {
            "wins_losses_ties": [tally[1], tally[-1], tally[0]],
            "ci95": cluster_interval(deltas, random.Random(731030)),
        }
    return dict(rows=rows, counts=counts, errors=errors, paired=paired,
                parse_misses={"/".join(k): v for k, v in misses.items()})


if __name__ == "__main__":
    cases = manifest()
    raw = json.dumps(cases, separators=(",", ":")).encode()
    digest = hashlib.sha256(raw).hexdigest()
    if sys.argv[1:] == ["--digest"]:
        print(digest)
    elif sys.argv[1:] == [digest]:
        print(json.dumps(dict(manifest=digest, **analyze(cases)), sort_keys=True))
    else:
        raise SystemExit("Supply --digest or the frozen SHA-256")
