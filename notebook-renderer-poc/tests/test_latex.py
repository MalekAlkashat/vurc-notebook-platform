import unittest
from notebook_poc.latex import escape, markdown, block_texts


class LatexTests(unittest.TestCase):
    def test_bare_links_allow_wrapping_without_changing_source(self):
        link = "https://example.org/" + "x"*65 + "?a=1&b=2"
        self.assertIn(r"\allowbreak{}", markdown(link))
        self.assertEqual(block_texts(link), [link])

    def test_page_boundary_keeps_body_and_literal_punctuation(self):
        from notebook_poc.verify import body_texts, normal
        manifest = {"edition": {"edition_id": "ed-1"}, "team": {"name": "Test"}}
        pages = ["Test | Engineering notebook\nwon't\ned-1 1", "Test | Engineering notebook\nskip\ned-1 2"]
        self.assertEqual(normal("".join(body_texts(pages, manifest))), "won'tskip")
        self.assertEqual(body_texts(["text\ned-1 7"], manifest), ["text\ned-1 7"])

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
