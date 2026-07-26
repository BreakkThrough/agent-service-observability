#!/usr/bin/env python3
"""Find exemplar Jaeger traces and emit JSON + span timelines for DIAGNOSIS.md."""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

JAEGER = "http://localhost:16686"


def get(path: str, params: dict | None = None) -> dict:
    url = f"{JAEGER}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.loads(resp.read().decode())


def span_table(trace: dict) -> list[dict]:
    spans = trace.get("spans", [])
    if not spans:
        return []
    t0 = min(int(s["startTime"]) for s in spans)
    rows = []
    for s in sorted(spans, key=lambda x: int(x["startTime"])):
        tags = {t["key"]: t.get("value") for t in s.get("tags", [])}
        events = []
        for log in s.get("logs", []):
            fields = {f["key"]: f.get("value") for f in log.get("fields", [])}
            events.append(fields)
        rows.append(
            {
                "operation": s.get("operationName"),
                "start_offset_ms": round((int(s["startTime"]) - t0) / 1000.0, 2),
                "duration_ms": round(int(s["duration"]) / 1000.0, 2),
                "status": tags.get("otel.status_code") or tags.get("error") or "OK",
                "task.id": tags.get("task.id"),
                "tenant.id": tags.get("tenant.id"),
                "pipeline.stage": tags.get("pipeline.stage"),
                "http.status_code": tags.get("http.status_code"),
                "gen_ai.usage.input_tokens": tags.get("gen_ai.usage.input_tokens"),
                "gen_ai.usage.output_tokens": tags.get("gen_ai.usage.output_tokens"),
                "events": events,
            }
        )
    return rows


def count_retry_events(span: dict) -> list[dict]:
    out = []
    for log in span.get("logs", []):
        keys = {f["key"]: f.get("value") for f in log.get("fields", [])}
        if keys.get("event") == "retry_attempt" or "retry.attempt" in keys:
            out.append(keys)
    return out


def find_timeout_trace(traces: list[dict]) -> dict | None:
    best = None
    best_wait = -1.0
    for tr in traces:
        wait = 0.0
        has_timeout_hint = False
        for s in tr.get("spans", []):
            if s.get("operationName") == "queue_wait":
                wait = max(wait, int(s["duration"]) / 1_000_000.0)
            tags = {t["key"]: t.get("value") for t in s.get("tags", [])}
            err = str(tags.get("otel.status_description", "")).lower()
            if "timeout" in err or tags.get("error") is True:
                has_timeout_hint = True
            if s.get("operationName", "").startswith("POST"):
                if tags.get("otel.status_code") == "ERROR":
                    has_timeout_hint = True
        if wait > best_wait and (has_timeout_hint or wait > 5):
            best_wait = wait
            best = tr
            if has_timeout_hint and wait > 10:
                return tr
    return best


def find_retry_trace(traces: list[dict]) -> tuple[dict | None, int]:
    best = None
    best_n = 0
    for tr in traces:
        n = 0
        for s in tr.get("spans", []):
            if s.get("operationName") == "llm_call":
                n += len(count_retry_events(s))
        if n > best_n:
            best_n = n
            best = tr
    return best, best_n


def find_inflated_tokens(traces: list[dict]) -> dict | None:
    best = None
    best_score = 0
    for tr in traces:
        for s in tr.get("spans", []):
            if s.get("operationName") != "llm_call":
                continue
            retries = count_retry_events(s)
            tags = {t["key"]: t.get("value") for t in s.get("tags", [])}
            in_tok = tags.get("gen_ai.usage.input_tokens")
            if retries and in_tok is not None:
                score = len(retries) * 10 + int(in_tok)
                if any(str(r.get("http.status_code")) == "500" for r in retries):
                    score += 1000
                if score > best_score:
                    best_score = score
                    best = tr
    return best


def find_validation_heavy(traces: list[dict]) -> dict | None:
    for tr in traces:
        stages = set()
        for s in tr.get("spans", []):
            if s.get("operationName", "").startswith("stage."):
                stages.add(s["operationName"])
        if "stage.validation" in stages and "stage.summarize" in stages:
            return tr
    return None


def dump_trace(out: Path, name: str, trace: dict) -> dict:
    tid = trace.get("traceID")
    table = span_table(trace)
    raw_path = out / f"jaeger_{name}_{tid}.json"
    table_path = out / f"jaeger_{name}_{tid}_timeline.json"
    raw_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    table_path.write_text(json.dumps(table, indent=2), encoding="utf-8")
    md_lines = [
        f"# Trace {tid} ({name})",
        "",
        "| operation | start_ms | dur_ms | status | stage | in_tok | out_tok |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: |",
    ]
    for r in table:
        md_lines.append(
            f"| {r['operation']} | {r['start_offset_ms']} | {r['duration_ms']} | "
            f"{r['status']} | {r.get('pipeline.stage') or ''} | "
            f"{r.get('gen_ai.usage.input_tokens') or ''} | "
            f"{r.get('gen_ai.usage.output_tokens') or ''} |"
        )
        for ev in r.get("events") or []:
            md_lines.append(f"| event | | | {json.dumps(ev)} | | | |")
    md_path = out / f"jaeger_{name}_{tid}_timeline.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return {
        "name": name,
        "traceID": tid,
        "table": table,
        "paths": {
            "raw": str(raw_path),
            "timeline_json": str(table_path),
            "timeline_md": str(md_path),
        },
    }



def find_tool_execution_trace(traces: list[dict]) -> dict | None:
    """Find a trace where stage.tool_execution has 3 child tool.* spans."""
    for tr in traces:
        tool_spans = []
        parent = None
        for s in tr.get("spans", []):
            op = s.get("operationName", "")
            if op == "stage.tool_execution":
                parent = s
            elif op.startswith("tool."):
                tool_spans.append(s)
        if parent and len(tool_spans) >= 3:
            return tr
    return None


def find_tenant_trace(traces: list[dict], tenant_id: str) -> dict | None:
    for tr in traces:
        for s in tr.get("spans", []):
            tags = {t["key"]: t.get("value") for t in s.get("tags", [])}
            if tags.get("tenant.id") == tenant_id:
                return tr
    return None


def tool_duration_proof(trace: dict) -> dict | None:
    """Return parent vs sum-of-children duration math for tool execution."""
    parent_ms = None
    child_ms: list[tuple[str, float]] = []
    for s in trace.get("spans", []):
        op = s.get("operationName", "")
        dur = int(s["duration"]) / 1000.0
        if op == "stage.tool_execution":
            parent_ms = dur
        elif op.startswith("tool."):
            child_ms.append((op, dur))
    if parent_ms is None or len(child_ms) < 2:
        return None
    child_sum = sum(d for _, d in child_ms)
    return {
        "parent_duration_ms": round(parent_ms, 2),
        "child_sum_ms": round(child_sum, 2),
        "max_child_ms": round(max(d for _, d in child_ms), 2),
        "children": [{"operation": n, "duration_ms": round(d, 2)} for n, d in child_ms],
        "sequential_ratio": round(parent_ms / max(child_sum, 0.01), 3),
    }

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="evidence")
    parser.add_argument("--lookback", default="2h")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--sustained", action="store_true", help="Phase 4 exemplars")
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    search = get(
        "/api/traces",
        {"service": "agent-service", "lookback": args.lookback, "limit": args.limit},
    )
    traces = search.get("data") or []
    (out / "jaeger_search_index.json").write_text(
        json.dumps({"count": len(traces), "traceIDs": [t.get("traceID") for t in traces]}, indent=2),
        encoding="utf-8",
    )
    print(f"Found {len(traces)} traces")

    selected = {}

    timeout = find_timeout_trace(traces)
    err_search = get(
        "/api/traces",
        {
            "service": "agent-service",
            "lookback": args.lookback,
            "limit": 50,
            "tags": '{"error":"true"}',
        },
    )
    err_traces = err_search.get("data") or []
    (out / "jaeger_error_search.json").write_text(
        json.dumps(
            {"count": len(err_traces), "traceIDs": [t.get("traceID") for t in err_traces]},
            indent=2,
        ),
        encoding="utf-8",
    )
    if err_traces:
        timeout = find_timeout_trace(err_traces) or timeout or err_traces[0]
    if timeout:
        selected["timeout"] = dump_trace(out, "timeout", timeout)
        print(f"timeout exemplar: {timeout.get('traceID')}")

    retry_tr, retry_n = find_retry_trace(traces)
    if retry_tr:
        selected["retries"] = dump_trace(out, "retries", retry_tr)
        print(f"retry exemplar: {retry_tr.get('traceID')} ({retry_n} retry events)")

    inflated = find_inflated_tokens(traces)
    if inflated:
        selected["token_inflation"] = dump_trace(out, "token_inflation", inflated)
        print(f"token_inflation exemplar: {inflated.get('traceID')}")

    validation = find_validation_heavy(traces)
    if validation:
        selected["validation"] = dump_trace(out, "validation", validation)
        print(f"validation exemplar: {validation.get('traceID')}")

    if args.sustained:
        tools = find_tool_execution_trace(traces)
        if tools:
            selected["tool_execution"] = dump_trace(out, "tool_execution", tools)
            proof = tool_duration_proof(tools)
            if proof:
                (out / "tool_duration_proof.json").write_text(
                    json.dumps(proof, indent=2), encoding="utf-8"
                )
            print(f"tool_execution exemplar: {tools.get('traceID')}")

        noisy = find_tenant_trace(traces, "tenant-noisy")
        if noisy:
            selected["tenant_noisy"] = dump_trace(out, "tenant_noisy", noisy)
            print(f"tenant_noisy exemplar: {noisy.get('traceID')}")

        quiet = find_tenant_trace(traces, "tenant-alpha") or find_tenant_trace(
            traces, "tenant-beta"
        )
        if quiet:
            selected["tenant_quiet"] = dump_trace(out, "tenant_quiet", quiet)
            print(f"tenant_quiet exemplar: {quiet.get('traceID')}")

    stage_tokens: dict[str, dict[str, float]] = {}
    for tr in traces:
        for s in tr.get("spans", []):
            if not s.get("operationName", "").startswith("stage."):
                continue
            stage = s["operationName"].removeprefix("stage.")
            tags = {t["key"]: t.get("value") for t in s.get("tags", [])}
            inn = tags.get("gen_ai.usage.input_tokens")
            outt = tags.get("gen_ai.usage.output_tokens")
            if inn is None and outt is None:
                continue
            bucket = stage_tokens.setdefault(stage, {"input": 0.0, "output": 0.0, "spans": 0})
            bucket["input"] += float(inn or 0)
            bucket["output"] += float(outt or 0)
            bucket["spans"] += 1

    cost = {
        "per_1k_input": 0.003,
        "per_1k_output": 0.015,
        "by_stage": {},
        "note": "Estimated from gen_ai.usage.* on stage.* spans in Jaeger search window",
    }
    for stage, toks in stage_tokens.items():
        dollars = (toks["input"] / 1000.0) * 0.003 + (toks["output"] / 1000.0) * 0.015
        cost["by_stage"][stage] = {**toks, "usd": round(dollars, 6)}
    (out / "cost_by_stage_from_traces.json").write_text(json.dumps(cost, indent=2), encoding="utf-8")
    print("Stage cost estimate:", json.dumps(cost, indent=2))

    (out / "jaeger_selected_index.json").write_text(
        json.dumps(
            {k: {"traceID": v["traceID"], "paths": v["paths"]} for k, v in selected.items()},
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
