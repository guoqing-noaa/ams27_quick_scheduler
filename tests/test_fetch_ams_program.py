import contextlib
import io
import json
import tempfile
import unittest
import warnings
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import fetch_ams_program


class FetchProgramTests(unittest.TestCase):
    def test_extraction_timestamp_is_utc_without_deprecation(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "program.json"
            with patch.object(fetch_ams_program, "fetch_confex_endpoint", return_value=[]):
                with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
                    warnings.simplefilter("error", DeprecationWarning)
                    dataset = fetch_ams_program.build_program_dataset(output_path=output)
            timestamp = dataset["metadata"]["extracted_at"]
            self.assertTrue(timestamp.endswith("Z"))
            self.assertEqual(datetime.fromisoformat(timestamp[:-1] + "+00:00").utcoffset(),
                             timezone.utc.utcoffset(None))
            self.assertEqual(json.loads(output.read_text())["metadata"]["extracted_at"], timestamp)


if __name__ == "__main__":
    unittest.main()
