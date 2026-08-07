import csv
import re
from collections import Counter, defaultdict

# -----------------------
# 1) Canonical definition sets
# -----------------------
LEGACY_DEFS = {
    "angle_bisector","angle_mirror","circle","circumcenter","eq_quadrangle","iso_trapezoid",
    "eq_triangle","eqangle2","eqdia_quadrangle","eqdistance","foot","free","incenter","incenter2",
    "excenter","excenter2","centroid","ninepoints","intersection_cc","intersection_lc","intersection_ll",
    "intersection_lp","intersection_lt","intersection_pp","intersection_tt","iso_triangle","lc_tangent",
    "midpoint","mirror","nsquare","on_aline","on_bline","on_circle","on_line","on_pline","on_tline",
    "orthocenter","parallelogram","pentagon","psquare","quadrangle","r_trapezoid","r_triangle","rectangle",
    "reflect","risos","segment","shift","square","isquare","trapezoid","triangle","triangle12","2l1c",
    "e5128","3peq","trisect","trisegment","on_dia","ieq_triangle","cc_tangent","eqangle3","tangent","on_circum",
}

NEW_DEFS = {
    "on_pline0","iso_triangle0","iso_triangle_vertex","iso_triangle_vertex_angle","on_aline0",
    "eqratio","eqratio6","rconst","rconst2","aconst","s_angle","lconst","cc_itangent","between","between_bound",
    "iso_trapezoid2","acute_triangle","simtri","simtrir","contri","contrir","test_r20","test_r25","l2const","r2const",
}

ALL_DEFS = sorted(LEGACY_DEFS | NEW_DEFS)

# -----------------------
# 2) Manual policy: excluded definitions (not covered by design)
# -----------------------
EXCLUDED_BY_DESIGN = {
    "test_r20": "Internal Newclid test constructor for rule r20; excluded from coverage corpus by design.",
    "test_r25": "Internal Newclid test constructor for rule r25; excluded from coverage corpus by design.",
    "e5128": "Special-purpose constructor introduced for a single AlphaGeometry/JGEX dataset instance; excluded by design.",
    "3peq": "Special-purpose constructor introduced for a single AlphaGeometry/JGEX dataset instance; excluded by design.",
}

# -----------------------
# 3) Manual overrides for Yuclid/Newclid notes
#    - If you know a definition is Newclid-only or Yuclid fails, put it here.
# -----------------------
OVERRIDES = {
    "l2const": {
        "yuclid": "No",
        "newclid": "No",
        "notes": "Does not run in Newclid v3.0.1 in minimal tests (e.g. TypeError: cannot unpack non-iterable Symbol object).",
    },
    "iso_trapezoid2": {
        "yuclid": "No",
        "notes": "Runs in Newclid; Yuclid does not support this construction in our experiments (Newclid-only definition).",
    },
    "2l1c": {
        "yuclid": "No",
        "notes": "Runs in Newclid; works end-to-end without Yuclid (Yuclid construction backend limitation).",
    },
    # You can add more if you discovered them.
}

# -----------------------
# 4) Extract constructor names from JGEX code
# -----------------------
TOKEN = re.compile(r"\b([A-Za-z0-9_]+)\b")

def extract_defs(jgex: str):
    if not jgex:
        return []
    # remove goal part after '?', keep construction side + auxiliaries
    left = jgex.split("?")[0]
    left = left.replace("|", " ").replace(";", " ")
    toks = TOKEN.findall(left)
    return [t for t in toks if t in LEGACY_DEFS or t in NEW_DEFS]

# -----------------------
# 5) Read CSV and compute:
#    - usage counts per definition
#    - evidence problem_ids
#    - whether it runs in Newclid
# -----------------------
def truthy(x: str) -> bool:
    return (x or "").strip().lower() in {"yes", "true", "1"}

def make_table(csv_path: str, out_tex_path: str = "definition_coverage.tex"):
    usage = Counter()
    evidence = defaultdict(list)       # def -> list of problem_ids
    runs_newclid = defaultdict(bool)   # def -> any row with yes where def used

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = (row.get("problem_id","") or "").strip()
            jgex = row.get("JGEX_problem_statement","") or ""
            defs = extract_defs(jgex)

            if not defs:
                continue

            # Update counts and evidence
            usage.update(defs)
            for d in set(defs):
                if pid and pid not in evidence[d]:
                    evidence[d].append(pid)

            # Newclid run flag at row-level
            if truthy(row.get("problem_runs_on_Newclid_3.01","")):
                for d in set(defs):
                    runs_newclid[d] = True

    # Compute coverage metrics
    covered = {d for d in ALL_DEFS if usage[d] > 0}
    covered_legacy = covered & LEGACY_DEFS
    covered_new = covered & NEW_DEFS

    # Prepare LaTeX longtable
    lines = []
    lines.append(r"\begin{longtable}{p{3.0cm} p{3.0cm} p{1.3cm} p{1.8cm} p{2.1cm} p{5.6cm}}")
    lines.append(r"\caption{JGEX construction-definition support evidence (auto-generated)}")
    lines.append(r"\label{tab:definition-support} \\")
    lines.append(r"\hline")
    lines.append(r"\textbf{Definition} & \textbf{Syntax} & \textbf{Yuclid} & \textbf{Runs in Newclid v3.0.1} & \textbf{Covered} & \textbf{Notes / reason} \\")
    lines.append(r"\hline")
    lines.append(r"\endfirsthead")
    lines.append(r"\hline")
    lines.append(r"\textbf{Definition} & \textbf{Syntax} & \textbf{Yuclid} & \textbf{Runs in Newclid v3.0.1} & \textbf{Covered} & \textbf{Notes / reason} \\")
    lines.append(r"\hline")
    lines.append(r"\endhead")

    # helper: default syntax
    def syntax_for(d):
        # Keep it short and human-readable; you can customize per your paper
        if d in {"triangle","segment","quadrangle","pentagon","trapezoid","rectangle","isquare","risos","r_triangle","r_trapezoid","ieq_triangle","acute_triangle"}:
            return rf"\texttt{{{d} a b c \dots}}"
        return rf"\texttt{{{d} \dots}}"

    for d in ALL_DEFS:
        # excluded by design overrides coverage
        if d in EXCLUDED_BY_DESIGN:
            cov = "No"
            newclid = "N/A"
            yuclid = "N/A"
            notes = EXCLUDED_BY_DESIGN[d]
        else:
            cov = "Yes" if usage[d] > 0 else "No"
            newclid = "Yes" if runs_newclid[d] else ("No" if usage[d] > 0 else "N/A")
            yuclid = "N/A"
            notes = ""

            # evidence ids
            if usage[d] > 0:
                ids = ", ".join(evidence[d][:6])
                more = "" if len(evidence[d]) <= 6 else r", \ldots"
                notes = rf"Evidence problems: {ids}{more}. Usage count: {usage[d]}."

        # apply manual overrides
        if d in OVERRIDES:
            if "yuclid" in OVERRIDES[d]:
                yuclid = OVERRIDES[d]["yuclid"]
            if "newclid" in OVERRIDES[d]:
                newclid = OVERRIDES[d]["newclid"]
            if "notes" in OVERRIDES[d]:
                notes = (OVERRIDES[d]["notes"] + (" " + notes if notes else "")).strip()

        lines.append(rf"{d.upper()} & {syntax_for(d)} & {yuclid} & {newclid} & {cov} & {notes} \\")
    lines.append(r"\hline")
    lines.append(r"\end{longtable}")

    with open(out_tex_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    # Print summary for updating your dataset-stats table
    print("=== Definition coverage summary ===")
    print(f"Total definitions listed: {len(ALL_DEFS)}")
    print(f"Covered definitions: {len(covered)}")
    print(f"  - Legacy covered: {len(covered_legacy)}/{len(LEGACY_DEFS)}")
    print(f"  - New covered: {len(covered_new)}/{len(NEW_DEFS)}")
    print("Excluded by design:", ", ".join(sorted(EXCLUDED_BY_DESIGN)))
    print("Output LaTeX:", out_tex_path)
