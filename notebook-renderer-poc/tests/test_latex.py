import unittest
from notebook_poc.latex import escape, markdown, block_texts


class LatexTests(unittest.TestCase):
    def test_tex_commands_are_literal_source_text(self):
        value = r"\input{/etc/passwd} & 50% $4 #1 _ { }"
        out = escape(value)
        self.assertNotIn(r"\input{", out)
        self.assertIn(r"\textbackslash{}input\{", out)

    def test_code_fence_is_escaped_even_with_latex_terminator(self):
        out = markdown("```\n\\end{document}\n```")
        self.assertNotIn(r"\end{document}", out)

    def test_table_keeps_source_cells_and_repeats_header(self):
        out = markdown("| Trial | Result |\n| --- | --- |\n| 1 | 2 jams |")
        self.assertIn("longtable", out)
        self.assertIn("endhead", out)
        self.assertEqual(block_texts("| A | B |\n| --- | --- |\n| 1 | 2 |"), ["A", "B", "1", "2"])

    def test_malformed_table_is_rejected(self):
        with self.assertRaises(ValueError):
            markdown("| A | B |\n| --- | --- |\n| 1 |")

    def test_unclosed_fence_is_rejected(self):
        with self.assertRaises(ValueError):
            markdown("```\nunclosed")
