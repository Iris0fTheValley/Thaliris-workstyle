from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "automation"))
from meter import Meter


RECEIPT = {"input_tokens": 91, "cached_input_tokens": 64, "output_tokens": 12}


def output(*messages, receipt=RECEIPT):
    events = [{"type": "item.completed", "item": {"type": "agent_message", "text": message}}
              for message in messages]
    events.append({"type": "turn.completed", "usage": receipt})
    return b"\xef\xbb\xbf" + "\n".join(map(json.dumps, events)).encode()


class MeterTest(unittest.TestCase):
    def test_final_message_and_usage(self):
        with patch.dict(os.environ, {"WORKSTYLE_MODEL": "selected-model"}):
            meter = Meter()
        stdout = b"unrecognized line\n" + output('{"first": true}', '```JSON\n{"final": true}\n```')
        with patch("meter.subprocess.run", return_value=subprocess.CompletedProcess([], 0, stdout)) as run:
            self.assertEqual(meter("Decide", {"sample": "样本"}), {"final": True})
        command = run.call_args.args[0]
        options = run.call_args.kwargs
        self.assertIn("--json", command)
        self.assertIn("--ephemeral", command)
        self.assertIn("--ignore-user-config", command)
        self.assertIn("read-only", command)
        self.assertIn("selected-model", command)
        self.assertIn('approval_policy="never"', command)
        self.assertIn('web_search="disabled"', command)
        self.assertIn("skip_host_skill_discovery", command)
        self.assertIn("project_doc_max_bytes=0", command)
        self.assertNotIn("-o", command)
        self.assertEqual(options["stdout"], subprocess.PIPE)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)
        self.assertIn("样本".encode(), options["input"])
        self.assertEqual(meter.usage, dict(model="selected-model", effort="medium", calls=1,
                                           missing_usage=0, **RECEIPT))

    def test_concurrent_receipts_and_missing_usage(self):
        meter = Meter()
        with patch("meter.subprocess.run", return_value=subprocess.CompletedProcess([], 0, output("{}"))):
            with ThreadPoolExecutor(4) as workers:
                self.assertEqual(list(workers.map(lambda _: meter("Decide", {}), range(20))), [{}] * 20)
        invalid_receipt = dict(RECEIPT, cached_input_tokens=100)
        for receipt in (None, invalid_receipt):
            with patch("meter.subprocess.run", return_value=subprocess.CompletedProcess(
                    [], 0, output("{}", receipt=receipt))):
                self.assertEqual(meter("Decide", {}), {})
        summary = meter.usage
        self.assertEqual(summary["calls"], 22)
        self.assertEqual(summary["missing_usage"], 2)
        for key, count in RECEIPT.items():
            self.assertEqual(summary[key], count * 20)
        summary["calls"] = 0
        self.assertEqual(meter.usage["calls"], 22)

    def test_failed_calls_do_not_discard_available_receipts(self):
        meter = Meter()
        with patch("meter.subprocess.run", return_value=subprocess.CompletedProcess(
                [], 0, output("{}", "private invalid final response"))):
            with self.assertRaisesRegex(ValueError, "Expected a final JSON object"):
                meter("Decide", {})
        with patch("meter.subprocess.run", side_effect=subprocess.TimeoutExpired([], 240, output=b"private")):
            with self.assertRaises(subprocess.TimeoutExpired) as error:
                meter("Decide", {})
        self.assertIsNone(error.exception.output)
        self.assertEqual(meter.usage["calls"], 2)
        self.assertEqual(meter.usage["missing_usage"], 1)
        self.assertEqual(meter.usage["input_tokens"], RECEIPT["input_tokens"])


if __name__ == "__main__":
    unittest.main()
