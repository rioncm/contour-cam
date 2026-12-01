#!/usr/bin/env python3

import unittest

from dxf2gcode.postpro.postprocessor import MyPostProcessor


class ElektroteksDialectTest(unittest.TestCase):
    def test_shape_number_is_repeated_only_on_xy_motion(self):
        block = "G0 X1.0000 Y2.0000\nM7 \nG1 X2.0000 Y3.0000\nM87 \n"
        actual = MyPostProcessor.make_shape_numbered_block(block, 7)
        self.assertEqual(
            actual,
            "N7 G0 X1.0000 Y2.0000\nM7 \n"
            "N7 G1 X2.0000 Y3.0000\nM87 \n",
        )

    def test_non_xy_gcode_is_not_shape_numbered(self):
        block = "G90\nG1 Z-1.0000\nM7 \n"
        self.assertFalse(MyPostProcessor.contains_xy_motion(block))
        self.assertEqual(
            MyPostProcessor.make_shape_numbered_block(block, 3), block
        )

    def test_empty_records_are_removed_but_trailing_spaces_are_preserved(self):
        block = "\nM87 \n\nN1 G0 X0.0000 Y0.0000\n\nM02"
        self.assertEqual(
            MyPostProcessor.remove_empty_lines(block),
            "M87 \nN1 G0 X0.0000 Y0.0000\nM02",
        )

    def test_profile_without_z_commands_cannot_emit_depth_passes(self):
        program = {"rap_pos_depth": "", "lin_mov_depth": ""}
        self.assertFalse(MyPostProcessor.emits_depth_motion(program))

    def test_milling_profile_with_z_command_can_emit_depth_passes(self):
        program = {
            "rap_pos_depth": "G0 Z%ZE%nl",
            "lin_mov_depth": "G1 Z%ZE%nl",
        }
        self.assertTrue(MyPostProcessor.emits_depth_motion(program))


if __name__ == "__main__":
    unittest.main()
