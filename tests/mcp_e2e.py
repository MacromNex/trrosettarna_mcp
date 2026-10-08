#!/usr/bin/env python3
"""End-to-end acceptance test for the trRosettaRNA MCP server (R11).

Starts the real server over stdio with a FastMCP client and checks the four
required signals for every tool: transport success, payload business
``status``, terminal job status, and a real artifact on disk.

Not collected by pytest (name does not match test_*.py) because it launches
real background jobs and takes ~30s. Run explicitly:

    ./env/bin/python tests/mcp_e2e.py

Exit code is a machine contract: 0 only if every check passes.
"""
import asyncio
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from fastmcp import Client

ROOT = Path(__file__).resolve().parent.parent
SERVER = str(ROOT / "src" / "server.py")
EXPECTED_TOOLS = 13
TERMINAL = {"completed", "failed", "cancelled"}

_results = []


def record(name, ok, detail=""):
    _results.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if detail else ""))


async def call(client, name, args=None):
    try:
        result = await client.call_tool(name, args or {})
        return getattr(result, "data", None)
    except Exception as e:  # noqa: BLE001 - surfaced as a check failure
        return {"_toolerror": f"{type(e).__name__}: {e}"}


async def wait_terminal(client, job_id, timeout=240):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = await call(client, "get_job_status", {"job_id": job_id})
        if isinstance(last, dict) and last.get("status") in TERMINAL:
            return last
        await asyncio.sleep(2)
    return last or {"status": "timeout"}


async def main() -> int:
    async with Client(SERVER) as client:
        tools = await client.list_tools()
        record("tool discovery", len(tools) == EXPECTED_TOOLS, f"{len(tools)} tools")

        good = await call(client, "validate_rna_input_files", {"input_file": "examples/data/seq.a3m"})
        record("validate good input", (good or {}).get("validation", {}).get("input_file", {}).get("valid") is True)

        bad = await call(client, "validate_rna_input_files", {"input_file": "examples/data/NOPE.a3m"})
        record("validate bad input reports invalid",
               (bad or {}).get("validation", {}).get("input_file", {}).get("valid") is False)

        good2 = await call(client, "validate_rna_input_files",
                           {"input_file": "examples/data/seq.a3m",
                            "ss_file": "examples/data/seq_fixed.dbn"})
        v = (good2 or {}).get("validation", {})
        record("validate with ss_file", v.get("input_file", {}).get("valid") is True
               and v.get("ss_file", {}).get("valid") is True)

        info = await call(client, "get_example_data_info")
        record("get_example_data_info", (info or {}).get("status") == "success")

        # Declared limitation BUG-N: sync tools need torch, absent from ./env.
        sync = await call(client, "predict_rna_geometry",
                          {"input_file": "examples/data/seq.a3m",
                           "output_file": "results/_e2e_sync_geo.npz"})
        record("sync predict_rna_geometry",
               (sync or {}).get("status") == "success" and bool(sync.get("output_file")),
               f"{len(json.dumps(sync, default=str))} bytes")
        bad_fmt = await call(client, "predict_rna_geometry", {"input_file": "examples/data/seq.fasta"})
        record("predict rejects non-.a3m (BUG-Y)", (bad_fmt or {}).get("status") == "error",
               str((bad_fmt or {}).get("error"))[:60])
        sync2 = await call(client, "predict_rna_with_msa",
                           {"input_file": "examples/data/seq.a3m",
                            "ss_file": "examples/data/seq_fixed.dbn",
                            "output_file": "results/_e2e_sync_msa.npz"})
        record("sync predict_rna_with_msa", (sync2 or {}).get("status") == "success",
               f"{len(json.dumps(sync2, default=str))} bytes")
        sync3 = await call(client, "verify_rna_setup", {"test_model_loading": True})
        record("sync verify_rna_setup (6/6)",
               (sync3 or {}).get("status") == "success"
               and (sync3 or {}).get("summary", {}).get("total") == 6,
               str((sync3 or {}).get("summary")))

        geometry_job = None
        for label, tool, args, artifact in [
            ("geometry", "submit_rna_geometry_prediction",
             {"input_file": "examples/data/seq.a3m"}, True),
            ("msa", "submit_rna_msa_prediction",
             {"input_file": "examples/data/seq.a3m", "ss_file": "examples/data/seq_fixed.dbn"}, True),
        ]:
            sub = await call(client, tool, args)
            if (sub or {}).get("status") != "submitted":
                record(f"{label} submit", False, json.dumps(sub, default=str)[:120])
                continue
            jid = sub["job_id"]
            if label == "geometry":
                geometry_job = jid
            st = await wait_terminal(client, jid)
            ok = st.get("status") == "completed"
            detail = f"job {jid} -> {st.get('status')}"
            if ok:
                res = await call(client, "get_job_result", {"job_id": jid})
                size = (res or {}).get("result", {}).get("file_size", 0)
                ok = (res or {}).get("status") == "success" and size > 0
                detail += f", result {size}B"
            record(f"{label} lifecycle", ok, detail)

        # Batch (BUG-R): two inputs must complete and yield one NPZ each.
        with tempfile.TemporaryDirectory() as td:
            fixtures = []
            for name in ("a.a3m", "b.a3m"):
                dst = Path(td) / name
                shutil.copyfile(ROOT / "examples" / "data" / "seq.a3m", dst)
                fixtures.append(str(dst))
            batch = await call(client, "submit_batch_rna_prediction",
                               {"input_files": fixtures, "prediction_type": "geometry",
                                "job_name": "e2e_batch2"})
            jid = (batch or {}).get("job_id")
            if jid:
                st = await wait_terminal(client, jid)
                arts = sorted((ROOT / "jobs" / jid / "result").glob("*.npz"))
                record("batch (two files) lifecycle",
                       st.get("status") == "completed" and len(arts) == 2,
                       f"job {jid} -> {st.get('status')}, {len(arts)} artifacts")

        jobs = await call(client, "list_jobs")
        record("list_jobs", (jobs or {}).get("status") == "success" and isinstance(jobs.get("jobs"), list))

        if geometry_job:
            log6 = await call(client, "get_job_log", {"job_id": geometry_job, "tail": 6})
            record("get_job_log tail=6",
                   (log6 or {}).get("status") == "success"
                   and len((log6 or {}).get("log_lines", [])) > 0,
                   f"{len((log6 or {}).get('log_lines', []))} lines")
            logall = await call(client, "get_job_log", {"job_id": geometry_job, "tail": 0})
            record("get_job_log tail=0 returns all lines",
                   (logall or {}).get("status") == "success"
                   and len((logall or {}).get("log_lines", [])) == (logall or {}).get("total_lines"),
                   f"{len((logall or {}).get('log_lines', []))}/{ (logall or {}).get('total_lines')}")

        for status_filter in ["pending", "running", "completed", "failed", "cancelled"]:
            r = await call(client, "list_jobs", {"status": status_filter})
            record(f"list_jobs(status={status_filter})",
                   (r or {}).get("status") == "success" and isinstance(r.get("jobs"), list))

        cancel = await call(client, "cancel_job", {"job_id": "does-not-exist"})
        record("cancel unknown job -> error", (cancel or {}).get("status") == "error")

        # cancel the path for a job that may still be running (race-tolerant:
        # either it is cancelled, or it already completed).
        sub = await call(client, "submit_rna_geometry_prediction",
                         {"input_file": "examples/data/seq.a3m", "job_name": "e2e_cancel"})
        cjid = (sub or {}).get("job_id")
        if cjid:
            c = await call(client, "cancel_job", {"job_id": cjid})
            st = await wait_terminal(client, cjid)
            cancel_ok = isinstance(c, dict) and "status" in c and (
                (c.get("status") == "success" and st.get("status") == "cancelled")
                or (c.get("status") == "error" and st.get("status") in {"completed", "failed"})
            )
            record("cancel_job (running job path)", cancel_ok,
                   f"cancel={c.get('status')}, terminal={st.get('status')}")

    failed = [r for r in _results if not r[1]]
    print(f"\n{len(_results) - len(failed)}/{len(_results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
