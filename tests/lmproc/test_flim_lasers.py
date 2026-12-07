# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Reilly J. Perovich
"""
Tests of the excitation lines that lmproc.flim reads from the LAS X settings of an acquisition, and of the satellite
note built from them (no microscopy data needed; the XML is synthetic and follows the LAS X HardwareSetting layout).

Run from the repository root in conda env `lmproc`:
    python -m unittest discover -s tests/lmproc -p test_flim_lasers.py -v
Credit: Reilly Perovich, https://orcid.org/0009-0002-2767-9060
"""
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from lmproc import flim as F  # noqa: E402


def image_xml(aotfs, sequential=None):
    """A LAS X image element. aotfs: list of AOTFs, each a list of (LaserLine, IntensityDev).
    sequential: optional list of such AOTF lists, one per sequential setting (main setting then omitted)."""
    def defn(aotf_list):
        d = ET.Element("ATLConfocalSettingDefinition")
        al = ET.SubElement(d, "AotfList")
        for lines in aotf_list:
            a = ET.SubElement(al, "Aotf")
            for wl, it in lines:
                ET.SubElement(a, "LaserLineSetting", LaserLine=str(wl), IntensityDev=str(it))
        return d
    root = ET.Element("Element")
    att = ET.SubElement(ET.SubElement(ET.SubElement(root, "Data"), "Image"), "Attachment", Name="HardwareSetting")
    if sequential is None:
        att.append(defn(aotfs))
    else:
        blk = ET.SubElement(att, "LDM_Block_Sequential")
        ET.SubElement(blk, "LDM_Block_Sequential_Master").append(defn(aotfs))
        lst = ET.SubElement(blk, "LDM_Block_Sequential_List")
        for s in sequential:
            lst.append(defn(s))
    return root


SEL = {"t1_ns": 9.5, "t0_ns": 1.6, "r_satellite": 0.0333}


class TestRecordedLaserLines(unittest.TestCase):
    def test_only_active_lines_highest_first(self):
        xe = image_xml([[(405, 0)], [(638, 0)], [(1045, 16.6305)], [(920, 1.0004)]])
        lines = F.recorded_laser_lines(xe)
        self.assertEqual([l["wavelength_nm"] for l in lines], [1045, 920])
        self.assertEqual(F.format_laser_lines(lines), "1045 nm at 16.6 % and 920 nm at 1 %")

    def test_single_line(self):
        lines = F.recorded_laser_lines(image_xml([[(405, 0)], [(920, 10.0)]]))
        self.assertEqual(F.format_laser_lines(lines), "920 nm at 10 %")

    def test_sequential_settings_are_read_and_deduplicated(self):
        xe = image_xml([[(920, 9.0)]], sequential=[[[(920, 9.0)]], [[(1045, 2.0)]]])
        self.assertEqual(F.format_laser_lines(F.recorded_laser_lines(xe)), "920 nm at 9 % and 1045 nm at 2 %")

    def test_same_line_in_several_settings_counts_once(self):
        # LAS X stores the active line in the main and in each sequential setting with slightly different values
        xe = image_xml([[(920, 10.0004)]], sequential=[[[(920, 9.99999)]]])
        lines = F.recorded_laser_lines(xe)
        self.assertEqual(len(lines), 1)
        self.assertEqual(F.format_laser_lines(lines), "920 nm at 10 %")
        n = F.satellite_note(SEL, lines)
        self.assertIn(" NOTE: only one excitation line is recorded active (920 nm at 10 %)", n)

    def test_line_at_different_intensities_is_a_range(self):
        xe = image_xml([[(920, 8.0)]], sequential=[[[(920, 10.0)]]])
        self.assertEqual(F.format_laser_lines(F.recorded_laser_lines(xe)), "920 nm at 8-10 %")

    def test_absent_settings(self):
        self.assertEqual(F.recorded_laser_lines(None), [])
        self.assertEqual(F.recorded_laser_lines(ET.Element("Element")), [])


class TestSatelliteNote(unittest.TestCase):
    def test_two_lines_hypothesis_names_the_recorded_lines(self):
        lines = F.recorded_laser_lines(image_xml([[(1045, 2.0)], [(920, 1.05)]]))
        n = F.satellite_note(SEL, lines)
        self.assertTrue(n.startswith("satellite peak at t1 = 9.500 ns (t1 - t0 = 7.90 ns, r = 0.0333)."))
        self.assertIn(" HYPOTHESIS (not established; facility to confirm)", n)
        self.assertIn("recorded active lines 1045 nm at 2 % and 920 nm at 1.05 %", n)

    def test_one_line_no_second_laser_hypothesis(self):
        n = F.satellite_note(SEL, F.recorded_laser_lines(image_xml([[(920, 10.0)]])))
        self.assertNotIn("HYPOTHESIS", n)
        self.assertIn(" NOTE: only one excitation line is recorded active (920 nm at 10 %)", n)

    def test_no_line_recorded(self):
        self.assertIn(" NOTE: no active excitation line is recorded", F.satellite_note(SEL, []))

    def test_no_instrument_text_is_assumed(self):
        for lines in ([], F.recorded_laser_lines(image_xml([[(920, 10.0)]]))):
            n = F.satellite_note(SEL, lines)
            self.assertNotIn("1045", n)
            self.assertNotIn("InSight", n)

    def test_qc_keeps_the_peak_sentence_of_old_and_new_notes(self):
        # lmproc.qc.lifetime keeps the text before ' HYPOTHESIS' or ' NOTE' (same expression as in that module)
        keep = lambda s: re.split(r" (?:HYPOTHESIS|NOTE)\b", s)[0].strip()
        peak = "satellite peak at t1 = 9.500 ns (t1 - t0 = 7.90 ns, r = 0.0333)."
        for lines in ([], F.recorded_laser_lines(image_xml([[(920, 10.0)]])),
                      F.recorded_laser_lines(image_xml([[(1045, 16.6)], [(920, 1.0)]]))):
            self.assertEqual(keep(F.satellite_note(SEL, lines)), peak)
        old = peak + " HYPOTHESIS (not established; facility to confirm): the second laser ..."
        self.assertEqual(keep(old), peak)


if __name__ == "__main__":
    unittest.main()
