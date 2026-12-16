import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("test-iso-uefi.py")
SPEC = importlib.util.spec_from_file_location("iso_uefi", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class BootSequenceTests(unittest.TestCase):
    def test_default_grub_entry_is_started_before_desktop_wait(self):
        events = []
        old_command = MODULE.command
        old_wait = MODULE.wait_for_live_desktop
        MODULE.command = lambda monitor, text, delay=1: events.append(("key", text))
        MODULE.wait_for_live_desktop = lambda process, seconds: events.append(("wait", seconds))
        try:
            MODULE.boot_live_desktop(object(), object(), 17, boot_menu_attempts=3, interval=0)
        finally:
            MODULE.command = old_command
            MODULE.wait_for_live_desktop = old_wait
        self.assertEqual(events, [("key", "sendkey ret")] * 3 + [("wait", 17)])

    def test_frame_difference_ratio_counts_changed_pixels(self):
        header = b"P6\n2 1\n255\n"
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "first.ppm"
            second = Path(temporary) / "second.ppm"
            first.write_bytes(header + bytes([0, 0, 0, 0, 0, 0]))
            second.write_bytes(header + bytes([0, 0, 0, 255, 255, 255]))
            self.assertEqual(MODULE.frame_difference_ratio(first, first), 0.0)
            self.assertEqual(MODULE.frame_difference_ratio(first, second), 0.5)

    def test_key_sequence_translates_text_for_the_qemu_monitor(self):
        self.assertEqual(MODULE.key_sequence("installeren"), "i-n-s-t-a-l-l-e-r-e-n")
        self.assertEqual(MODULE.key_sequence("ls /etc/xdg"), "l-s-spc-slash-e-t-c-slash-x-d-g")
        self.assertEqual(MODULE.key_sequence("a_b-c"), "a-shift-minus-b-minus-c")
        with self.assertRaises(ValueError):
            MODULE.key_sequence("&")

    def test_console_probe_types_the_right_commands(self):
        typed, captures = [], []
        old_command, old_capture, old_send = MODULE.command, MODULE.capture, MODULE.send_text
        MODULE.command = lambda monitor, text, delay=1: typed.append(text)
        MODULE.capture = lambda monitor, out, stem: captures.append(stem)
        MODULE.send_text = lambda monitor, text: typed.append(f"TEXT:{text}")
        try:
            MODULE.text_console_probe(object(), object(), "user")
        finally:
            MODULE.command, MODULE.capture, MODULE.send_text = old_command, old_capture, old_send
        self.assertIn("TEXT:user", typed)
        self.assertIn("TEXT:pkexec true", typed)
        self.assertIn("TEXT:systemctl is-active werdens-live-rechten", typed)
        self.assertIn("tty-4-polkit", captures)

    def test_frame_is_desktop_needs_a_rendered_screen(self):
        black = b"\x00\x00\x00" * (800 * 600)
        self.assertEqual(MODULE.count_colours(black), 1)
        self.assertFalse(MODULE.frame_is_desktop(800, 600, black))

        boot_text = b"".join(b"\x00\x00\x00" if index % 2 else b"\xff\xff\xff"
                             for index in range(800 * 600))
        self.assertLess(MODULE.count_colours(boot_text), MODULE.READY_MIN_COLOURS)
        self.assertFalse(MODULE.frame_is_desktop(800, 600, boot_text))

        desktop = b"".join(bytes(((index * 7) % 256, (index * 13) % 256, (index * 29) % 256))
                           for index in range(800 * 600))
        self.assertTrue(MODULE.frame_is_desktop(800, 600, desktop))
        self.assertFalse(MODULE.frame_is_desktop(640, 480, desktop))

    def test_display_is_ready_only_after_the_graphical_screen(self):
        self.assertFalse(MODULE.display_is_ready(640, 480))
        self.assertTrue(MODULE.display_is_ready(800, 600))
        self.assertTrue(MODULE.display_is_ready(1280, 800))

    def test_frame_difference_ratio_rejects_mismatched_sizes(self):
        with tempfile.TemporaryDirectory() as temporary:
            wide = Path(temporary) / "wide.ppm"
            tall = Path(temporary) / "tall.ppm"
            wide.write_bytes(b"P6\n2 1\n255\n" + bytes(6))
            tall.write_bytes(b"P6\n1 2\n255\n" + bytes(6))
            with self.assertRaises(ValueError):
                MODULE.frame_difference_ratio(wide, tall)


if __name__ == "__main__":
    unittest.main()
