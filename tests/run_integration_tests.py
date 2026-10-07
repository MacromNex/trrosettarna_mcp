#!/usr/bin/env python3
"""Automated integration test runner for trRosettaRNA MCP server."""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CONNECTED_MARKS = ("✓", "✔")  # ✓ / ✔ check marks


def server_is_connected(output: str, name: str = "trRosettaRNA_v1_1") -> bool:
    """True if `name` appears on a line reporting a successful connect.

    Accepts both U+2713 and U+2714 check marks and treats an explicit
    "Failed to connect" (or a cross mark) as a failure.
    """
    for line in output.splitlines():
        if name not in line:
            continue
        if "Failed to connect" in line or "✗" in line or "✘" in line:
            return False
        return any(mark in line for mark in CONNECTED_MARKS)
    return False


class MCPTestRunner:
    def __init__(self, server_path: str):
        self.server_path = Path(server_path)
        self.results = {
            "test_date": datetime.now().isoformat(),
            "server_name": "trRosettaRNA_v1_1",
            "server_path": str(server_path),
            "tests": {},
            "issues": [],
            "summary": {}
        }

    def test_server_startup(self) -> bool:
        """Test that server starts without errors."""
        print("Testing server startup...")
        try:
            # Use the correct env path
            env_python = str(Path.cwd() / "env" / "bin" / "python")
            result = subprocess.run(
                [env_python, "-c", "from src.server import mcp; print('OK')"],
                capture_output=True, text=True, timeout=30
            )
            success = result.returncode == 0
            self.results["tests"]["server_startup"] = {
                "status": "passed" if success else "failed",
                "output": result.stdout,
                "error": result.stderr
            }
            return success
        except Exception as e:
            self.results["tests"]["server_startup"] = {"status": "error", "error": str(e)}
            return False

    def test_claude_integration(self) -> bool:
        """Test that Claude can see and connect to the server."""
        print("Testing Claude integration...")
        try:
            result = subprocess.run(
                ["claude", "mcp", "list"],
                capture_output=True, text=True, timeout=30
            )
            output = result.stdout
            success = server_is_connected(output, "trRosettaRNA_v1_1")
            self.results["tests"]["claude_integration"] = {
                "status": "passed" if success else "failed",
                "output": output,
                "error": result.stderr
            }
            return success
        except Exception as e:
            self.results["tests"]["claude_integration"] = {"status": "error", "error": str(e)}
            return False

    def test_example_data_validation(self) -> bool:
        """Test that example data files are valid."""
        print("Testing example data validation...")
        success = True
        examples_dir = Path("examples/data")

        if not examples_dir.exists():
            self.results["tests"]["example_data"] = {
                "status": "failed",
                "error": "Examples directory not found"
            }
            return False

        required_files = ["seq.a3m", "seq_fixed.dbn", "seq.fasta"]
        found_files = []
        missing_files = []

        for file in required_files:
            file_path = examples_dir / file
            if file_path.exists():
                found_files.append(file)
            else:
                missing_files.append(file)
                success = False

        self.results["tests"]["example_data"] = {
            "status": "passed" if success else "failed",
            "found_files": found_files,
            "missing_files": missing_files,
            "total_files": len(list(examples_dir.glob("*")))
        }
        return success

    def generate_report(self) -> str:
        """Generate JSON report."""
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"].values() if t.get("status") == "passed")
        self.results["summary"] = {
            "total_tests": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A"
        }
        return json.dumps(self.results, indent=2)

def main() -> int:
    runner = MCPTestRunner("src/server.py")

    tests = [
        runner.test_server_startup,
        runner.test_claude_integration,
        runner.test_example_data_validation,
    ]

    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"Test failed with exception: {e}")

    report = runner.generate_report()
    report_file = Path("reports/step7_integration.json")
    report_file.parent.mkdir(exist_ok=True)
    report_file.write_text(report)

    summary = runner.results["summary"]
    failed = summary["failed"]
    overall = "PASS" if failed == 0 else "FAIL"
    print(f"\nTest Summary (overall: {overall}):")
    print(f"Total tests: {summary['total_tests']}")
    print(f"Passed: {summary['passed']}")
    print(f"Failed: {failed}")
    print(f"Pass rate: {summary['pass_rate']}")
    print(f"\nFull report saved to: {report_file}")

    # Exit code is a machine contract: any failure -> non-zero.
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
