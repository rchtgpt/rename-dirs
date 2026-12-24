import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rename_dirs import __main__ as app


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        mock = patch.object(app, "HOME", self.home)
        mock.start()
        self.addCleanup(mock.stop)
        self.src = self.home / "My Mixed_Name.PDF"
        self.src.write_text("original")
        self.dst = self.home / "my-mixed-name.PDF"

    def rows(self):
        return list(app.scan([self.home], 6, 0))

    def test_styles(self):
        for style, example in enumerate(app.STYLES, 1):
            self.assertEqual(app.proposed(Path("EXAMPLE_file.PDF"), style).name,
                             example + ".PDF")

    def test_confirmation(self):
        self.assertEqual(list(app.scan([self.home], 6, 3600)), [])
        with patch("builtins.input", return_value=""):
            app.review(self.rows(), 6, 0, plain=True)
        self.assertTrue(self.src.exists())
        with patch("builtins.input", return_value="y"):
            app.review(self.rows(), 6, 0, plain=True)
        self.assertEqual(self.dst.read_text(), "original")

    def test_stale(self):
        rows = self.rows()
        self.src.write_text("updated")
        with patch("builtins.input", return_value="y"):
            app.review(rows, 6, 0, plain=True)
        self.assertTrue(self.src.exists())

    def test_conflict(self):
        self.dst.write_text("existing")
        self.assertFalse(self.rows())
        with self.assertRaises(FileExistsError):
            app.move(self.src, self.dst)
        self.assertEqual(self.dst.read_text(), "existing")
        self.dst.unlink()
        (self.home / "My_Mixed Name.PDF").touch()
        self.assertFalse(self.rows())

    def test_exclusions(self):
        for folder in ["Library", "Demo.app", ".hidden", "node_modules", "repo", "ignore"]:
            base = self.home / folder
            base.mkdir()
            (base / "My File.txt").touch()
        (self.home / "repo/.git").mkdir()
        (self.home / "ignore/.rename-dirs-ignore").touch()
        (self.home / "My Link.txt").symlink_to(self.src)
        (self.home / "My File.sh").touch()
        self.assertEqual(len(self.rows()), 1)
        os.link(self.src, self.home / "Hard Link.pdf")
        self.assertFalse(self.rows())

    def test_notifications(self):
        with patch.object(app, "STATE", self.home / ".seen"), patch.object(app.subprocess, "run") as run:
            app.notify(self.rows())
            app.notify(self.rows())
            run.assert_called_once()
            self.assertNotIn(self.src.name, app.STATE.read_text())
            self.assertTrue(self.src.exists())

    def test_settings_and_nested_projects(self):
        (self.home / ".vscode").mkdir()
        folder = self.home / "Downloads"
        folder.mkdir()
        (folder / "My File.txt").touch()
        self.assertEqual(len(self.rows()), 2)
        (folder / ".git").mkdir()
        self.assertEqual(len(self.rows()), 1)
        self.assertFalse(list(app.scan([folder], 6, 0)))

    def test_scheduler(self):
        plist = self.home / "agent.plist"
        with patch.object(app, "AGENT", plist), patch.object(app.sys, "platform", "darwin"), patch.object(app.subprocess, "run"):
            app.service(True)
            config = app.plistlib.loads(plist.read_bytes())
            self.assertEqual(config["StartInterval"], 3600)
            self.assertEqual(config["ProgramArguments"][-1], "notify")
            with patch.object(app, "STATE", self.home / "state"):
                app.service(False)
            self.assertFalse(plist.exists())

    def pick(self, keys, rows):
        from rename_dirs.review import choose
        from unittest.mock import Mock
        screen = Mock()
        screen.getmaxyx.return_value = (14, 70)
        screen.getch.side_effect = map(ord, keys) if isinstance(keys, str) else iter(keys)
        with patch("rename_dirs.review.palette", return_value=(0, 0, 0, 0)):
            return choose(screen, rows)

    def test_approve_all_and_cancel(self):
        rows = self.rows()
        self.assertEqual(self.pick("na\ny", rows), rows)
        self.assertEqual(self.pick("\n\nq", rows), [])
        self.assertEqual(self.pick("n\nyq", rows), [])
        self.assertTrue(self.src.exists())

    def test_dialog_navigation(self):
        import curses
        rows = self.rows()
        enter = curses.KEY_ENTER
        right = curses.KEY_RIGHT
        left = curses.KEY_LEFT
        self.assertEqual(self.pick([enter, right, enter], rows), rows)
        self.assertEqual(self.pick([13, right, left, 13, ord("y"), ord("q")], rows), [])
        self.assertEqual(self.pick([10, right, 27, 10, 10, ord("y"), ord("q")], rows), [])
        self.assertEqual(self.pick("\n\ty", rows), rows)
        self.assertEqual(self.pick("\n\t\n", rows), rows)

    def test_dialog_preserves_selection(self):
        (self.home / "Second File.txt").touch()
        rows = self.rows()
        self.assertEqual(self.pick(" \n\nj\n\t\n", rows), rows[1:])

    def test_scroll_and_skip(self):
        for i in range(12):
            (self.home / f"New File {i}.txt").touch()
        rows = self.rows()
        self.assertEqual(self.pick("G g j \ny", rows), rows[2:-1])
        self.assertEqual(self.pick("\nn j\ny", rows), rows[1:])

    def test_batch_recheck(self):
        stale = self.home / "New Report.txt"
        stale.touch()
        conflict = self.home / "New Letter.txt"
        conflict.touch()
        excluded = self.home / "Another File.txt"
        excluded.touch()
        rows = self.rows()
        chosen = self.pick(" \ny", rows)
        stale.write_text("changed")
        target = self.home / "new-letter.txt"
        target.write_text("existing")
        with patch("rename_dirs.review.pick", return_value=chosen):
            app.review(rows, 6, 0)
        self.assertTrue(excluded.exists())
        self.assertEqual(self.dst.read_text(), "original")
        self.assertEqual(stale.read_text(), "changed")
        self.assertEqual(target.read_text(), "existing")
        self.assertTrue(conflict.exists())

    def test_help_preserves_batch_and_ignores_edits(self):
        (self.home / "Second File.txt").touch()
        rows = self.rows()
        self.assertEqual(self.pick(" ?a n y?\n\t\n", rows), rows[1:])
        self.assertEqual(self.pick("?\nq", rows), [])
        self.assertEqual(self.pick("", []), [])
