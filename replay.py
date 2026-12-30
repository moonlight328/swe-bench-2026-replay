#!/usr/bin/env python3
"""Check the local evidence or replay frozen predictions through SWE-bench."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(good, why):
    if not good:
        raise RuntimeError(why)


def score(path, instance):
    report = read(path)
    r = report.get(instance, report)
    check(r.get("patch_successfully_applied") and not r.get("infra_failure"),
          f"{instance}: patch or infrastructure failure in {path}")
    result = [r["resolved"]]
    for group in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        part = r["tests_status"][group]
        passed = len(part["success"])
        result.append(f'{passed}/{passed + len(part["failure"])}')
    check(result[0] == all(not r["tests_status"][k]["failure"]
                           for k in ("FAIL_TO_PASS", "PASS_TO_PASS")),
          f"{instance}: inconsistent test status")
    return result


def verify(case):
    name = case["id"]
    folder = EVIDENCE / name
    check(sha((folder / "astra.diff").read_bytes()) == case["patch_sha256"], name + " patch changed")
    for key in ["gold", "opus", "astra"]:
        check(score(folder / (key + ".json"), name) == case[key]["score"], name + " report differs")
    check(case["gold"]["score"][0], name + " reference patch failed")
    u = read(folder / "usage.json")
    for key in ("input_tokens", "cached_input_tokens", "output_tokens"):
        check(u[key] == case["astra"][key], name + " usage mismatch")
    print(name, "Opus", case["opus"]["score"], "Astra", case["astra"]["score"], flush=True)


def verify_archive():
    manifest = (EVIDENCE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    recorded = {}
    for line in manifest:
        digest, rel = line.split("  ", 1)
        check(rel not in recorded and (EVIDENCE / rel).resolve().is_relative_to(EVIDENCE.resolve()),
              "Duplicate or invalid path: " + rel)
        recorded[rel] = digest
        check(sha((EVIDENCE / rel).read_bytes()) == digest, "Unexpected file contents: " + rel)
    meta = read(EVIDENCE / "experiment.json")
    ids = {c["id"] for c in meta["cases"]}
    check(len(ids) == len(meta["cases"]) == 6, "Expected six distinct cases")
    expected = {"experiment.json", "comparison.csv", "task-template.md"}
    expected.update(f"{i}/{file}" for i in ids for file in
                    ("gold.json", "opus.json", "astra.json", "astra.diff", "usage.json"))
    check(set(recorded) == expected, "Incomplete evidence manifest")
    with (EVIDENCE / "comparison.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    by_key = {(r["任务"], r["系统"]): r for r in rows}
    check(len(by_key) == len(rows) == 2 * len(ids), "Missing or duplicate CSV rows")
    for case in meta["cases"]:
        for key, label, timing in [("opus", "Opus 4.5", "observed_span_seconds"),
                                   ("astra", "Astra", "elapsed_seconds")]:
            r = by_key[case["id"], label]
            data = case[key]
            inp, cached, out = (data[k] for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
            ok, target, regression = data["score"]
            check([r["官方结论"], r["目标测试"], r["回归测试"]] ==
                  ["通过" if ok else "未通过", target, regression], "CSV score mismatch")
            check([int(r[k]) for k in ("输入Token", "缓存输入Token", "未缓存输入Token", "输出Token",
                                       "合计Token", "命令执行次数")] ==
                  [inp, cached, inp - cached, out, inp + out, data["shell_calls"]]
                  and float(r["秒"]) == data[timing], "CSV metrics mismatch")
    return meta


def replay(case, row, output):
    name = case["id"]
    folder = EVIDENCE / name
    encoded = json.dumps(row, sort_keys=True, ensure_ascii=False).encode()
    check(sha(encoded) == case["row_sha256"], name + " dataset mismatch")
    image = row["image"]
    digest = case["image_digest"]
    inspect = ["docker", "image", "inspect", image]
    if subprocess.run(inspect, capture_output=True).returncode:
        subprocess.run(["docker", "pull", "--platform", "linux/amd64", image], check=True)
    info = json.loads(subprocess.check_output(inspect))[0]
    check(info["Architecture"] == "amd64" and (
        info["Id"] == digest or any(s.endswith("@" + digest) for s in info["RepoDigests"] or [])
    ), name + " image mismatch. Expected " + image.split(":")[0] + "@" + digest)
    with urlopen(case["opus_patch_url"], timeout=90) as resp:
        old = resp.read()
    check(sha(old) == case["opus_patch_sha256"], name + " upstream patch mismatch")
    new = (folder / "astra.diff").read_bytes()
    with tempfile.TemporaryDirectory() as temp:
        data = Path(temp) / "dataset.json"
        data.write_text(json.dumps([row]), encoding="utf-8")
        for label, patch in [("gold", None), ("opus", old), ("astra", new)]:
            run = f"replay-{name}-{label}-{uuid.uuid4().hex[:12]}"
            pred = "gold"
            if patch is not None:
                pred = Path(temp) / (label + ".jsonl")
                pred.write_text(json.dumps({"instance_id": name, "model_name_or_path": label,
                    "model_patch": patch.decode("utf-8")}) + "\n", encoding="utf-8")
            subprocess.run([sys.executable, "-m", "swebench.harness.run_evaluation",
                "--dataset_name", str(data), "--instance_ids", name,
                "--predictions_path", str(pred), "--run_id", run, "--max_workers", "1",
                "--timeout", "1800"], cwd=output, check=True)
            report = output / "logs" / "evaluation" / run / label / name / "report.json"
            check(report.is_file(), "Missing official report " + str(report))
            result = score(report, name)
            print("REPLAY", name, label, result, flush=True)
            check(result == case[label]["score"], "Different result for " + name + " " + label)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--grade", action="store_true", help="run the official harness with Docker")
    cli.add_argument("--case", action="append", help="instance ID, can repeat")
    cli.add_argument("--output", type=Path, default=ROOT / "replay-output")
    args = cli.parse_args()
    meta = verify_archive()
    cases = [c for c in meta["cases"] if not args.case or c["id"] in args.case]
    check(cases and (not args.case or len(cases) == len(set(args.case))), "Unknown case")
    for c in cases:
        verify(c)
    for key, label in (("opus", "Opus 4.5"), ("astra", "Astra")):
        solved = sum(c[key]["score"][0] for c in cases)
        total = sum(c[key]["input_tokens"] + c[key]["output_tokens"] for c in cases)
        print(f"{label}: {solved}/{len(cases)} solved | {total:,} tokens")
    print("Local evidence verified. This step does not execute tests.", flush=True)
    if not args.grade:
        return
    direct = importlib.metadata.distribution("swebench").read_text("direct_url.json")
    commit = json.loads(direct or "{}").get("vcs_info", {}).get("commit_id")
    check(commit == meta["harness_commit"], "Install the pinned SWE-bench revision first.")
    from datasets import load_dataset
    rows = load_dataset(meta["dataset"], split="test", revision=meta["revision"])
    chosen = {c["id"] for c in cases}
    data = {r["instance_id"]: dict(r) for r in rows if r["instance_id"] in chosen}
    args.output.mkdir(exist_ok=True, parents=True)
    for c in cases:
        replay(c, data[c["id"]], args.output.resolve())
    print("All selected official scores matched.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.CalledProcessError,
            importlib.metadata.PackageNotFoundError) as exc:
        sys.exit(f"Verification failed: {exc}")
