import pathlib
import textwrap
import unittest

import jinja2

CONFIG = pathlib.Path(__file__).resolve().parents[1] / "fs" / "usr" / "data" / "config" / "ace" / "ace-macros.cfg"


def render(macro, target, tool_loaded=False):
    text = CONFIG.read_text(encoding="utf-8")
    gcode = text.split("[gcode_macro %s]\n" % macro, 1)[1].split("\n[", 1)[0].split("gcode:\n", 1)[1]
    printer = {"toolhead": {"extruder": "extruder1"}, "extruder1": {"target": target},
               "heater_bed": {"target": 60}, "creator5_toolchanger": {"active_tool": 1},
               "AFC_lane lane2": {"tool_loaded": tool_loaded}}
    env = jinja2.Environment("{%", "%}", "{", "}")
    out = env.from_string(textwrap.dedent(gcode)).render(params={"LANE": "lane2"}, printer=printer)
    return [l.strip() for l in out.splitlines() if l.strip() and not l.strip().startswith("#")]


class LoadButtonTest(unittest.TestCase):
    def test_a_good_load_is_purged(self):
        self.assertIn("C5_TOOL_PURGE KEEP_Z=1", render("_ACE_PURGE", 210, tool_loaded=True))

    def test_a_failed_load_is_not_purged(self):
        self.assertIn("_ACE_PURGE LANE=lane2", render("_ACE_AUTOLOAD", 0))
        self.assertEqual(render("_ACE_PURGE", 0), [])

    def test_the_head_always_cools_before_it_docks(self):
        for target, hotend in ((250, 250), (0, 220)):
            self.assertEqual(render("_ACE_AUTOLOAD_DOCK", target),
                             # C5_COOL_FOR_DOCK refuses to run without the nozzle Z
                             ["C5_AUTO_NOZZLE_Z T=1 HOTEND=%d BED=60 FIRST_LAYER_HEIGHT=0.2" % hotend,
                              "C5_COOL_FOR_DOCK HOTEND=%d" % hotend, "AFC_UNSELECT_TOOL",
                              "SET_HEATER_TEMPERATURE HEATER=extruder1 TARGET=0"])


if __name__ == "__main__":
    unittest.main()
