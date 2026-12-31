"""Run with python -m evaluation.evaluate from the project root. No live calls unless explicitly executed."""
import argparse, csv, json, os, time, unicodedata
from pathlib import Path
from collections import defaultdict
from statistics import mean
from dotenv import load_dotenv
from agent import GeminiBackend, run_agent
from prompts import ROUTER, TASKS, PLAN_RULES

BASE_ROUTER = PLAN_RULES + "\n" + ("Identify intended operations from user_request in order. Allowed: "
               + ", ".join(TASKS) + ". If unclear or any requested operation is unsupported, "
               "return no tasks and needs_clarification=true with a question. "
               "Otherwise return needs_clarification=false, language and empty question. Return JSON.")
BASIC = {"summarize":"Summarize the source text.", "classify":"Classify the source text and explain why.",
         "correct":"Correct the source text.", "rewrite":"Rewrite the source text.",
         "extract":"Extract information from the source text."}
class Baseline(GeminiBackend):
    def generate(self, instruction, payload, schema=None):
        if instruction == ROUTER:
            instruction = BASE_ROUTER
        else:
            task=instruction.split("\n",1)[0].split(": ",1)[1]
            instruction="Authorized operation: "+task+"\n"+BASIC[task]
        return super().generate(instruction,payload,schema)

def normalize(x):
    return " ".join(unicodedata.normalize("NFC",x).casefold().strip().split())
def pairs(d):
    return {(k,normalize(v)) for k,vs in d.items() for v in vs}
def counts(gold, prediction):
    # Entity F1 covers only four annotated fields, excluding keywords and numbers.
    g=pairs(gold)
    p=pairs({k:prediction.get(k,[]) for k in gold})
    return len(g&p),len(p-g),len(g-p)
def evaluate_case(case, backend):
    start=time.perf_counter()
    row={"id":case["id"],"language":case["language"],"group":case["group"],
         "expected_tasks":case["expected_tasks"],"reference":case["reference"],
         "status":"ok","route_correct":False,"actual_tasks":None,
         "category_correct":None,"entity_counts":None,"entity_exact":None,"seconds":None}
    try:
        data=run_agent(backend,case["request"],case["source"])
        row["output"]=data
        row["actual_tasks"]=data["tasks"]
        row["route_correct"]=(data["tasks"]==case["expected_tasks"] and
            bool(data["clarification"])==case["expected_clarification"])
        if "expected_category" in case:
            categories=[s["result"]["category"] for s in data["steps"] if s["task"]=="classify"]
            row["category_correct"]=(categories==[case["expected_category"]])
        if "expected_entities" in case:
            extractions=[s["result"] for s in data["steps"] if s["task"]=="extract"]
            if len(extractions)==1:
                gold=case["expected_entities"]
                row["entity_counts"]=counts(gold,extractions[0])
                row["entity_exact"]=row["entity_counts"][1:]==(0,0)
    except Exception as exc:
        # Don't expose API keys or raw API errors.
        status=getattr(exc,"code",None)
        if status == 429:
            details = str(getattr(exc, "details", "")).lower().replace(" ", "")
            if "perday" in details or "daily" in details:
                row["limit"] = "daily"
            elif "perminute" in details:
                row["limit"] = "minute"
        row["status"]=f"error:{type(exc).__name__}" + (f":{status}" if isinstance(status,int) else "")
    if "expected_category" in case and row["category_correct"] is None:
        row["category_correct"]=False
    if "expected_entities" in case and row["entity_exact"] is None:
        row["entity_exact"]=False
    row["seconds"]=round(time.perf_counter()-start,3)
    return row
def summarize(rows):
    n=len(rows)
    ok=[r for r in rows if r["status"]=="ok"]
    cats=[r["category_correct"] for r in rows if r["category_correct"] is not None]
    entity=[r for r in rows if r["entity_exact"] is not None]
    valid=[r for r in entity if r["entity_counts"] is not None]
    tp,fp,fn=(sum(r["entity_counts"][i] for r in valid) for i in range(3))
    def pct(a,b): return round(100*a/b,2) if b else None
    return dict(attempted=n,completed=len(ok),execution_success_pct=pct(len(ok),n),
        task_routing_accuracy_pct=pct(sum(r["route_correct"] for r in rows),n),
        classification_accuracy_pct=pct(sum(cats),len(cats)),classification_cases=len(cats),
        entity_exact_match_pct=pct(sum(r["entity_exact"] for r in entity),len(entity)),
        valid_extractions=len(valid),expected_extractions=len(entity),
        entity_micro_precision_pct=pct(tp,tp+fp),entity_micro_recall_pct=pct(tp,tp+fn),
        entity_micro_f1_pct=pct(2*tp,2*tp+fp+fn),
        mean_successful_seconds=round(mean(r["seconds"] for r in ok),3) if ok else None)
def write_outputs(out, rows, cases, model):
    out.mkdir(parents=True,exist_ok=True)
    metrics={v:summarize([r for r in rows if r["variant"]==v]) for v in ("baseline","custom")}
    metrics["model"]=model
    (out/"metrics.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding="utf-8")
    checkpoint = out / "checkpoint.tmp"
    checkpoint.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
    checkpoint.replace(out / "raw_results.json")
    by_id={c["id"]:c for c in cases}
    # Reviewer sees actual responses and reference; scores are intentionally empty.
    with (out/"review_template.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f)
        writer.writerow(["case_id","variant","source","request","reference","actual_output",
                         "faithfulness_0_2","task_fulfillment_0_2","language_0_2","clarity_0_2","reviewer_notes"])
        for r in rows:
            if r["status"]!="ok":continue
            c=by_id[r["id"]]
            writer.writerow([r["id"],r["variant"],c["source"],c["request"],c["reference"],
                             json.dumps(r["output"],ensure_ascii=False),"","","","",""])
    return metrics
def main():
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",default=os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite"))
    parser.add_argument("--limit",type=int,default=30,help="Number of cases (1–30)")
    parser.add_argument("--delay",type=float,default=2,help="Seconds between system runs")
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1] / "evaluation_isolated")
    a=parser.parse_args()
    if a.output.resolve().is_relative_to(Path(__file__).resolve().parents[1] / "evaluation_results"):
        parser.error("The original experiment is archived. Use a separate output folder.")
    if not 1<=a.limit<=30 or a.delay<0:parser.error("Use limit 1–30 and nonnegative delay.")
    cases=json.loads(Path(__file__).with_name("test_dataset.json").read_text(encoding="utf-8"))[:a.limit]
    key=os.getenv("GEMINI_API_KEY", "")
    if not key.strip():parser.error("API key required.")
    backends={"baseline":Baseline(key,a.model),"custom":GeminiBackend(key,a.model)}
    raw = a.output / "raw_results.json"
    a.output.mkdir(parents=True, exist_ok=True)
    rows = json.loads(raw.read_text(encoding="utf8")) if raw.exists() else []
    if rows and json.loads((a.output/"metrics.json").read_text())["model"] != a.model:
        parser.error("Choose a different output directory for another model.")
    done = {(r["id"], r["variant"]) for r in rows}
    if any(r["id"] not in {c["id"] for c in cases} for r in rows):
        parser.error("Use the original limit or a new output folder.")
    for i,c in enumerate(cases):
        # Alternate order to reduce systematic first/second-run timing bias.
        variants=("baseline","custom") if i%2==0 else ("custom","baseline")
        for v in variants:
            if (c["id"], v) in done:
                continue
            row=evaluate_case(c,backends[v])
            if row["status"].endswith((":429", ":401", ":403", ":404")):
                reason = row.get("limit", "unspecified")
                print("Paused", c["id"], v, row["status"], reason, flush=True)
                with (a.output/"interruptions.log").open("a") as log:
                    print(time.strftime("%Y-%m-%d %H:%M:%S"), c["id"], v, row["status"], reason, file=log)
                return
            row["variant"]=v; rows.append(row)
            write_outputs(a.output,rows,cases,a.model)
            print(c["id"],v,row["status"],flush=True)
            time.sleep(a.delay)
    print(json.dumps(write_outputs(a.output,rows,cases,a.model),indent=2,ensure_ascii=False))
if __name__=="__main__":main()
