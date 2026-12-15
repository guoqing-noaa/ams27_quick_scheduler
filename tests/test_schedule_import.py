import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ScheduleImportTests(unittest.TestCase):
    def test_backup_import_and_dataset_validation(self):
        runtime = shutil.which("node") or shutil.which("jsc")
        mac_jsc = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc")
        if not runtime and mac_jsc.exists():
            runtime = str(mac_jsc)
        if not runtime:
            self.skipTest("Node.js or JavaScriptCore is required")

        html = (ROOT / "index.html").read_text()
        script = html.split("  <!-- Application Logic -->", 1)[1].split("<script>", 1)[1].split("</script>", 1)[0]
        checks = """
        const alerts = [];
        const document = {getElementById: () => ({classList: {add() {}}})};
        const alert = message => alerts.push(message);
        class FileReader {
          readAsText(file) { this.onload({target: {result: file.content}}); }
        }
        function assert(condition, message) { if (!condition) throw new Error(message); }
        function eventFor(data) {
          return {target: {files: [{content: JSON.stringify(data)}], value: 'file.json'}};
        }
        const backup = {
          selected_conferences: ['JCSDA'], selected_days: ['2027-01-12'],
          schedule: {'2027-01-12_15:00': {date: '2027-01-12', talk_ids: ['495136']}}
        };
        let initialized = false;
        onDataReady = () => { initialized = true; };
        PROGRAM_DATA = null;
        const wrongDataset = eventFor(backup);
        loadDataFromFile(wrongDataset);
        assert(PROGRAM_DATA === null && !initialized, 'backup accepted as program data');
        assert(alerts.pop().includes('not a program dataset'), 'missing guidance for wrong file');
        assert(wrongDataset.target.value === '', 'dataset picker was not reset');

        USER_SCHEDULE = {original: {talk_ids: ['existing']}};
        const prematureImport = eventFor(backup);
        importScheduleJSON(prematureImport);
        assert(USER_SCHEDULE.original.talk_ids[0] === 'existing', 'premature import changed schedule');
        assert(alerts.pop().includes('Load ams_program.json first'), 'missing dataset guidance');

        const dataset = {
          conferences: [{id: '1974', code: 'JCSDA', session_ids: []}],
          sessions: {}, papers: {'495136': {
            id: '495136', conference_id: '1974', date: '2027-01-12', start_time: '15:00:00'
          }}
        };
        loadDataFromFile(eventFor(dataset));
        assert(initialized && PROGRAM_DATA.papers['495136'], 'valid dataset rejected');
        buildSessionConferenceIndex();
        saveStateToStorage = () => {};
        initDateCards = initDaysDropdown = renderConferenceAbbreviationButtons = () => {};
        initSetupConferenceTable = renderBrowseConfsView = updateFooterCounts = () => {};
        updateScheduledCount = renderScheduleView = () => {};
        SELECTED_CONFERENCES = new Set();
        SELECTED_DAYS = new Set();
        importScheduleJSON(eventFor(backup));
        assert(getSlotTalkIds(USER_SCHEDULE['2027-01-12_15:00'])[0] === '495136', 'backup lost talk');
        assert(SELECTED_CONFERENCES.has('1974') && SELECTED_DAYS.has('2027-01-12'), 'backup lost scope');
        assert(alerts.pop().includes('Schedule successfully loaded'), 'backup import failed');

        importScheduleJSON(eventFor({
          '2027-01-12_15:00': {date: '2027-01-12', primary: '495136'}
        }));
        assert(getSlotTalkIds(USER_SCHEDULE['2027-01-12_15:00'])[0] === '495136', 'legacy slot lost talk');
        assert(alerts.pop().includes('Schedule successfully loaded'), 'legacy import failed');
        """
        source = "const window = {addEventListener() {}};\n" + script + "\n" + checks
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "schedule_import.js"
            path.write_text(source)
            result = subprocess.run([runtime, str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
