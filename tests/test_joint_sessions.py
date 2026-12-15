import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class JointSessionTests(unittest.TestCase):
    def test_scoped_search_and_schedule(self):
        runtime = shutil.which("node") or shutil.which("jsc")
        mac_jsc = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if not runtime and mac_jsc.exists():
            runtime = str(mac_jsc)
        if not runtime:
            self.skipTest("Node.js or JavaScriptCore is required")

        data = json.loads((ROOT / "ams_program.json").read_text())
        poster = data["papers"]["495136"]
        session_id = poster["session_id"]
        conferences = [
            {"id": c["id"], "code": c["code"], "session_ids": [session_id],
             "paper_ids": [poster["id"]] if c["id"] == poster["conference_id"] else []}
            for c in data["conferences"]
            if c["id"] in {"1972", "1973", "1974"}
        ]
        self.assertEqual(len(conferences), 3)
        self.assertTrue(all(session_id in c["session_ids"] for c in data["conferences"]
                            if c["id"] in {"1972", "1973", "1974"}))
        fixture = {
            "conferences": conferences,
            "sessions": {session_id: {"paper_ids": [poster["id"]]}},
            "papers": {poster["id"]: poster},
        }

        html = (ROOT / "index.html").read_text()
        script = html.split("  <!-- Application Logic -->", 1)[1].split("<script>", 1)[1].split("</script>", 1)[0]
        checks = """
        const elements = {
          searchInput: {value: ''}, filterDay: {value: ''}, filterType: {value: ''},
          filteredPapersCount: {textContent: ''}
        };
        const document = {getElementById: id => elements[id] || null};
        function assert(condition, message) { if (!condition) throw new Error(message); }
        PROGRAM_DATA = FIXTURE;
        buildSessionConferenceIndex();
        buildAuthorAliasMap();
        renderPapersList = () => {};
        saveStateToStorage = () => {};
        SEARCH_SCOPE = 'scope';
        SELECTED_DAYS = new Set(['2027-01-12']);
        for (const conference of PROGRAM_DATA.conferences) {
          SELECTED_CONFERENCES = new Set([conference.id]);
          for (const query of ['Guoqing Ge', 'yamltools4jedi']) {
            elements.searchInput.value = query;
            onSearchOrFilterChange();
            assert(FILTERED_PAPERS.length === 1 && FILTERED_PAPERS[0].id === '495136',
                   conference.code + ' search failed for ' + query);
          }
          assert(countAvailableTalksInSlot('2027-01-12', '15:00:00', '16:30:00') === 1,
                 conference.code + ' slot count failed');
          assert(getConferencePaperCount(conference) === 1, conference.code + ' count failed');
          USER_SCHEDULE = {'2027-01-12_15:00': {date: '2027-01-12', talk_ids: ['495136']}};
          inferScopeFromUserSchedule();
          assert(SELECTED_CONFERENCES.size === 1 && SELECTED_CONFERENCES.has(conference.id),
                 conference.code + ' schedule changed the selected conference');
        }
        SELECTED_CONFERENCES = new Set(['unrelated']);
        onSearchOrFilterChange();
        assert(FILTERED_PAPERS.length === 0, 'unrelated conference included poster');
        SEARCH_SCOPE = 'global';
        onSearchOrFilterChange();
        assert(FILTERED_PAPERS.length === 1, 'global search excluded poster');
        elements.filterType.value = 'Oral';
        onSearchOrFilterChange();
        assert(FILTERED_PAPERS.length === 0, 'format filter excluded incorrectly');
        assert(isPaperInSelectedConferences({}) === true, 'unassigned paper excluded');
        assert(isPaperInSelectedConferences({conference_id: 'other'}) === false,
               'unrelated single-conference paper included');
        """
        source = (
            "const window = {addEventListener() {}};\n"
            + "const FIXTURE = " + json.dumps(fixture) + ";\n"
            + script + "\n" + checks
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "joint_sessions.js"
            path.write_text(source)
            result = subprocess.run([runtime, str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
