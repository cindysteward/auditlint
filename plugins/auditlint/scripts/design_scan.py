#!/usr/bin/env python3
"""Static design-fingerprint scanner for paired and independently
sampled comparison code.

Parses a Python file's abstract syntax tree and checks three
properties:
1. whether the statistical test called matches the apparent pairing
structure of its arguments,
2. whether a fitted scorer is evaluated on the data it was fit on, and
3. whether multiple hypothesis tests are reported without a false
discovery rate or family-wise error correction.

The checks operate on code shape.  A paired comparison is detected
from two columns of the same object pulled out in parallel. An
independently sampled comparison is detected from the same object
filtered on the same column to two different literal
values. Neither pattern refers to what the columns represent.

Each finding is a candidate for confirmation against the surrounding
code.

Recognised function names extend per project through a .auditlint.json
file placed in the target file's directory or any parent directory, up
to 6 levels. Entries there are added to the defaults.

    {
      "paired_tests": ["custom_paired_test"],
      "independent_tests": ["custom_rank_test"],
      "correction_markers": ["storey_qvalue"],
      "leakage_mitigation_markers": ["nested_cv"]
    }
"""
import argparse
import ast
import json
import os
import sys

DEFAULT_PAIRED_TESTS = {"wilcoxon", "ttest_rel"}
DEFAULT_INDEPENDENT_TESTS = {"mannwhitneyu", "ttest_ind", "kruskal", "chi2_contingency", "ks_2samp"}

DEFAULT_CORRECTION_MARKERS = {"multipletests", "fdrcorrection", "bonferroni", "holm"}
CORRECTION_NAME_HINTS = {"benjamini", "hochberg", "fdr", "bonferroni", "holm"}
DEFAULT_LEAKAGE_MITIGATION_MARKERS = {"LeaveOneOut", "cross_val_score", "cross_validate", "KFold", "StratifiedKFold", "train_test_split"}

CONFIG_FILENAME = ".auditlint.json"


def load_config(start_dir):
    extra = {"paired_tests": [], "independent_tests": [], "correction_markers": [], "leakage_mitigation_markers": []}
    current = os.path.abspath(start_dir)
    for _ in range(6):
        candidate = os.path.join(current, CONFIG_FILENAME)
        if os.path.isfile(candidate):
            try:
                with open(candidate) as f:
                    user_config = json.load(f)
                for key in extra:
                    extra[key].extend(user_config.get(key, []))
            except (json.JSONDecodeError, OSError):
                pass
            break
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return extra


def func_name(func_node):
    if isinstance(func_node, ast.Name):
        return func_node.id
    if isinstance(func_node, ast.Attribute):
        return func_node.attr
    return None


def describe(node):
    try:
        return ast.unparse(node)
    except Exception:
        return "<unparseable>"


class AssignCollector(ast.NodeVisitor):
    """Records every simple name = expr assignment in source order, so
    a call argument that is a bare name can be resolved back to the
    expression that produced it."""

    def __init__(self):
        self.assignments = []

    def visit_Assign(self, node):
        expr_text = describe(node.value)
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.assignments.append((target.id, node.lineno, expr_text))
        self.generic_visit(node)


class Scanner(ast.NodeVisitor):
    def __init__(self, source_text, assignments, paired_tests, independent_tests, correction_markers, leakage_mitigation_markers):
        self.source_text = source_text
        self.assignments = assignments
        self.paired_tests = paired_tests
        self.independent_tests = independent_tests
        self.all_tests = paired_tests | independent_tests
        self.correction_markers = correction_markers
        self.leakage_mitigation_markers = leakage_mitigation_markers
        self.test_calls = []
        self.fit_calls = []
        self.eval_calls = []
        self.correction_seen = False
        self.leakage_mitigation_seen = False
        self.loop_stack = 0

    def resolve(self, node, before_line):
        if isinstance(node, ast.Name):
            best = None
            for name, lineno, expr_text in self.assignments:
                if name == node.id and lineno < before_line:
                    best = expr_text
            if best is not None:
                return best
        return describe(node)

    def visit_For(self, node):
        self.loop_stack += 1
        self.generic_visit(node)
        self.loop_stack -= 1

    visit_While = visit_For

    def visit_Call(self, node):
        name = func_name(node.func)

        if name in self.all_tests:
            args = [self.resolve(a, node.lineno) for a in node.args[:2]]
            self.test_calls.append({
                "line": node.lineno,
                "test": name,
                "kind": "paired" if name in self.paired_tests else "independent",
                "args": args,
                "in_loop": self.loop_stack > 0,
            })

        if name in self.correction_markers:
            self.correction_seen = True

        if name in self.leakage_mitigation_markers:
            self.leakage_mitigation_seen = True

        if isinstance(node.func, ast.Attribute):
            if node.func.attr == "fit" and node.args:
                self.fit_calls.append({
                    "line": node.lineno,
                    "obj": describe(node.func.value),
                    "arg": self.resolve(node.args[0], node.lineno),
                })
            if node.func.attr in ("score", "transform", "predict") and node.args:
                self.eval_calls.append({
                    "line": node.lineno,
                    "obj": describe(node.func.value),
                    "method": node.func.attr,
                    "arg": self.resolve(node.args[0], node.lineno),
                })

        self.generic_visit(node)


def pairing_signal(arg_a, arg_b):
    def base_and_key(s):
        if s.count("[") >= 1 and s.endswith("]"):
            base = s[: s.rfind("[")]
            key = s[s.rfind("[") + 1 : -1]
            return base, key
        return None, None

    base_a, key_a = base_and_key(arg_a)
    base_b, key_b = base_and_key(arg_b)

    if base_a and base_b and base_a == base_b and key_a != key_b:
        if "==" not in key_a and "==" not in key_b:
            return "paired"

    import re
    pat = re.compile(r"^(?P<base>.+?)\[(?P<mask_col>.+?)\s*==\s*(?P<val>.+?)\]\[(?P<outcol>.+?)\]$")
    ma = pat.match(arg_a)
    mb = pat.match(arg_b)
    if ma and mb:
        if ma.group("base") == mb.group("base") and ma.group("mask_col") == mb.group("mask_col") and ma.group("outcol") == mb.group("outcol") and ma.group("val") != mb.group("val"):
            return "independent"

    return "unclear"


def scan(path):
    with open(path, "r") as f:
        source = f.read()
    tree = ast.parse(source, filename=path)

    extra = load_config(os.path.dirname(os.path.abspath(path)))
    paired_tests = DEFAULT_PAIRED_TESTS | set(extra["paired_tests"])
    independent_tests = DEFAULT_INDEPENDENT_TESTS | set(extra["independent_tests"])
    correction_markers = DEFAULT_CORRECTION_MARKERS | set(extra["correction_markers"])
    leakage_mitigation_markers = DEFAULT_LEAKAGE_MITIGATION_MARKERS | set(extra["leakage_mitigation_markers"])

    collector = AssignCollector()
    collector.visit(tree)

    scanner = Scanner(source, collector.assignments, paired_tests, independent_tests, correction_markers, leakage_mitigation_markers)
    scanner.visit(tree)

    findings = []

    for call in scanner.test_calls:
        if len(call["args"]) == 2:
            signal = pairing_signal(call["args"][0], call["args"][1])
            if signal == "paired" and call["kind"] == "independent":
                findings.append({
                    "severity": "FLAG",
                    "line": call["line"],
                    "rule": "test-selection-mismatch",
                    "detail": f"{call['test']} is an independent-samples test applied to {call['args'][0]} and {call['args'][1]}, which resolve to two columns of the same object and appear row-aligned. An independent-samples test on matched observations discards their correlation and understates the precision of the comparison. A significant result here is not undermined by the choice of test. A non-significant result is not well supported without rerunning the comparison as a paired test (wilcoxon or ttest_rel).",
                })
            elif signal == "independent" and call["kind"] == "paired":
                findings.append({
                    "severity": "BLOCKING",
                    "line": call["line"],
                    "rule": "test-selection-mismatch",
                    "detail": f"{call['test']} is a paired test applied to {call['args'][0]} and {call['args'][1]}, which resolve to two independently filtered subsets rather than row-aligned observations. A paired test assumes each entry in one array corresponds to the entry at the same position in the other. That correspondence has not been established here; confirm whether a merge or sort on a shared identifier precedes this call, and if not, the two arrays should not be compared index by index.",
                })

    looped_calls = [c for c in scanner.test_calls if c["in_loop"]]
    multiple_signal = len(scanner.test_calls) > 1 or len(looped_calls) > 0
    if multiple_signal and not scanner.correction_seen:
        lower_source = scanner.source_text.lower()
        if not any(h in lower_source for h in CORRECTION_NAME_HINTS):
            lines = ", ".join(str(c["line"]) for c in scanner.test_calls)
            reason = (
                f"a test call at line {lines} executes once per loop iteration"
                if looped_calls else
                f"{len(scanner.test_calls)} separate hypothesis tests are called at lines {lines}"
            )
            findings.append({
                "severity": "FLAG",
                "line": lines,
                "rule": "missing-multiple-comparison-correction",
                "detail": f"{reason}, and no false discovery rate or family-wise error correction (Benjamini-Hochberg, Holm, Bonferroni) is applied in this file. Reporting these results collectively without correction inflates the probability that at least one is significant by chance.",
            })

    for fit in scanner.fit_calls:
        for ev in scanner.eval_calls:
            if fit["arg"] == ev["arg"] and fit["obj"] == ev["obj"]:
                if not scanner.leakage_mitigation_seen:
                    findings.append({
                        "severity": "BLOCKING",
                        "line": f"{fit['line']}/{ev['line']}",
                        "rule": "fit-eval-leakage",
                        "detail": f"{fit['obj']} is fit on {fit['arg']} at line {fit['line']} and evaluated on the same object at line {ev['line']} via {ev['method']}. A distance, score, or threshold estimated from a sample and then applied to that same sample understates the variability the estimate would show on new data. No held-out split, cross-validation, or leave-one-out refitting is present in this file to separate the two.",
                    })

    return {
        "file": path,
        "test_calls_found": len(scanner.test_calls),
        "fit_calls_found": len(scanner.fit_calls),
        "eval_calls_found": len(scanner.eval_calls),
        "correction_marker_seen": scanner.correction_seen,
        "leakage_mitigation_seen": scanner.leakage_mitigation_seen,
        "relevant": bool(scanner.test_calls or (scanner.fit_calls and scanner.eval_calls)),
        "findings": findings,
    }


def collect_python_files(path):
    if os.path.isfile(path):
        return [path]
    matches = []
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules", "venv", ".venv")]
        for name in files:
            if name.endswith(".py"):
                matches.append(os.path.join(root, name))
    return sorted(matches)


def render_text(results):
    lines = []
    total = {"BLOCKING": 0, "FLAG": 0}
    for result in results:
        if not result["findings"]:
            continue
        lines.append(result["file"])
        for finding in result["findings"]:
            total[finding["severity"]] = total.get(finding["severity"], 0) + 1
            lines.append(f"  [{finding['severity']}] line {finding['line']} ({finding['rule']})")
            lines.append(f"      {finding['detail']}")
    lines.append("")
    lines.append(f"blocking: {total['BLOCKING']}, flag: {total['FLAG']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Static design-fingerprint scanner for paired and independently sampled comparison code."
    )
    parser.add_argument("path", help="a Python file, or a directory to scan recursively")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON instead of plain text")
    parser.add_argument(
        "--fail-on",
        choices=["blocking", "flag", "none"],
        default="blocking",
        help="exit status 1 when a finding at or above this severity is present, none always exits 0",
    )
    args = parser.parse_args()

    targets = collect_python_files(args.path)
    results = []
    for target in targets:
        try:
            results.append(scan(target))
        except SyntaxError:
            continue

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(render_text(results))

    if args.fail_on == "none":
        sys.exit(0)
    severities = {f["severity"] for r in results for f in r["findings"]}
    if args.fail_on == "flag" and severities & {"BLOCKING", "FLAG"}:
        sys.exit(1)
    if args.fail_on == "blocking" and "BLOCKING" in severities:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()