import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from random import Random

import avatar_generator as app


class AvatarGeneratorTests(unittest.TestCase):
    def test_generated_matrices_are_symmetric_and_bounded(self) -> None:
        for seed in range(100):
            matrix = app.generate_matrix(Random(seed))
            self.assertTrue(app.is_left_right_symmetric(matrix))
            self.assertGreaterEqual(app.filled_count(matrix), app.MIN_FILLED)
            self.assertLessEqual(app.filled_count(matrix), app.MAX_FILLED)

    def test_static_svg_renders_only_filled_cells(self) -> None:
        matrix = [
            [0, 1, 0, 1, 0],
            [1, 0, 1, 0, 1],
            [0, 0, 1, 0, 0],
            [1, 1, 0, 1, 1],
            [0, 0, 0, 0, 0],
        ]
        svg = app.render_static_svg(matrix, "#123abc", 128)
        root = ET.fromstring(svg)
        rects = root.findall("{http://www.w3.org/2000/svg}rect")

        self.assertEqual(len(rects), app.filled_count(matrix))
        self.assertEqual(root.attrib["width"], "128")
        self.assertEqual(root.attrib["height"], "128")
        self.assertTrue(all(rect.attrib["fill"] == "#123abc" for rect in rects))

    def test_dynamic_svg_animates_one_inverted_row_per_slot(self) -> None:
        matrix = [
            [0, 1, 0, 1, 0],
            [1, 0, 1, 0, 1],
            [0, 0, 1, 0, 0],
            [1, 1, 0, 1, 1],
            [0, 0, 0, 0, 0],
        ]
        svg = app.render_dynamic_svg(matrix, "#123abc", 64)
        root = ET.fromstring(svg)
        rects = root.findall("{http://www.w3.org/2000/svg}rect")
        animations = root.findall(".//{http://www.w3.org/2000/svg}animate")

        self.assertEqual(len(rects), 25)
        self.assertEqual(len(animations), 25)
        self.assertIn('dur="1.5s"', svg)
        self.assertIn('keyTimes="0;0.2;0.4;0.6;0.8;1"', svg)
        self.assertIn('values="1;0;0;0;0;0"', svg)
        self.assertIn('values="0;1;1;1;1;1"', svg)
        self.assertIn('values="1;1;0;1;1;1"', svg)

    def test_build_avatar_writes_static_and_dynamic_svgs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = app.build_avatar(
                output_dir=Path(temp_dir),
                name="agent",
                seed="fixed",
                color="#abcdef",
                size=256,
            )

            self.assertTrue(result.static_path.exists())
            self.assertTrue(result.dynamic_path.exists())
            self.assertEqual(result.color, "#abcdef")
            ET.parse(result.static_path)
            ET.parse(result.dynamic_path)

    def test_validation_rejects_out_of_range_size(self) -> None:
        with self.assertRaises(ValueError):
            app.render_static_svg(
                [[0] * app.GRID_SIZE for _ in range(app.GRID_SIZE)],
                "#000000",
                4,
            )

    def test_color_normalization(self) -> None:
        self.assertEqual(app.normalize_color("123abc"), "#123abc")
        self.assertEqual(app.normalize_color("#123ABC"), "#123ABC")
        with self.assertRaises(ValueError):
            app.normalize_color("blue")


if __name__ == "__main__":
    unittest.main()
