import os
import re
import unittest

class TestMermaidSyntaxCompatibility(unittest.TestCase):
    """Test suite to validate Mermaid diagrams in SDD V18 for GitHub Markdown compatibility."""

    def setUp(self):
        self.sdd_v18_path = os.getenv(
            "SDD_PATH",
            "/usr/local/google/home/jackyt/eleproject/sdd/Enterprise_Agentic_Solution_Design_Document_MVP1_V18.md"
        )
        if not os.path.exists(self.sdd_v18_path):
            # Fallback to local eletest001 path if copied
            self.sdd_v18_path = os.path.join(
                os.path.dirname(__file__), "..", "Enterprise_Agentic_Solution_Design_Document_MVP1_V18.md"
            )
        self.assertTrue(os.path.exists(self.sdd_v18_path), f"File not found: {self.sdd_v18_path}")

        with open(self.sdd_v18_path, "r", encoding="utf-8") as f:
            self.content = f.read()

        # Extract all mermaid blocks
        self.mermaid_blocks = re.findall(r"```mermaid\n(.* philosophy)?(.*?)```", self.content, re.DOTALL)
        self.raw_blocks = [block[1].strip() for block in self.mermaid_blocks]

    def test_mermaid_blocks_exist(self):
        """Ensure SDD contains mermaid diagrams."""
        self.assertGreaterEqual(len(self.raw_blocks), 5, "Expected at least 5 mermaid diagrams in SDD V18")

    def test_no_unquoted_angle_brackets_in_edge_labels(self):
        """Ensure edge labels with < or > or <= or >= are properly quoted to avoid HTML tag collisions on GitHub."""
        unquoted_edge_pattern = re.compile(r"-->\|([^\"|\n]*[<>][^\"|\n]*)\|")
        errors = []
        for idx, block in enumerate(self.raw_blocks):
            for match in unquoted_edge_pattern.finditer(block):
                label = match.group(1)
                errors.append(f"Block {idx + 1}: Unquoted angle bracket in edge label '|{label}|'")
        self.assertEqual(len(errors), 0, "\n".join(errors))

    def test_no_unquoted_angle_brackets_in_node_labels(self):
        """Ensure node labels [...] with < or > are quoted to prevent GitHub Markdown rendering errors."""
        unquoted_node_pattern = re.compile(r"\[([^\]\"\n]*[<>][^\]\"\n]*)\]")
        errors = []
        for idx, block in enumerate(self.raw_blocks):
            for match in unquoted_node_pattern.finditer(block):
                label = match.group(1)
                # Ignore valid html br tags like <br>
                clean_label = re.sub(r"<br\s*/?>", "", label, flags=re.IGNORECASE)
                if "<" in clean_label or ">" in clean_label:
                    errors.append(f"Block {idx + 1}: Unquoted angle bracket in node label '[{label}]'")
        self.assertEqual(len(errors), 0, "\n".join(errors))

    def test_no_arrow_symbols_in_node_or_sequence_text(self):
        """Ensure '->' inside node labels or message text is not plain text to avoid sequence/graph arrow syntax ambiguity."""
        errors = []
        for idx, block in enumerate(self.raw_blocks):
            for line in block.splitlines():
                line_str = line.strip()
                # Check for `->` inside node label [...]
                if "[" in line_str and "]" in line_str:
                    node_content = re.findall(r"\[(.*?)\]", line_str)
                    for n in node_content:
                        if "->" in n and not (n.startswith('"') and n.endswith('"')):
                            errors.append(f"Block {idx + 1}: Unquoted '->' inside node label '[{n}]'")
                # Check for `->` inside sequence diagram message after `:`
                if ":" in line_str and not line_str.startswith("title"):
                    msg = line_str.split(":", 1)[1].strip()
                    if "->" in msg and not (msg.startswith('"') and msg.endswith('"')):
                        errors.append(f"Block {idx + 1}: Unquoted '->' inside message text '{msg}'")
        self.assertEqual(len(errors), 0, "\n".join(errors))

    def test_no_unquoted_angle_brackets_in_sequence_messages(self):
        """Ensure sequence diagram messages after : do not contain unquoted < or > (e.g. SLA <= 5 mins)."""
        errors = []
        for idx, block in enumerate(self.raw_blocks):
            for line in block.splitlines():
                line_str = line.strip()
                if ":" in line_str and not line_str.startswith("title"):
                    msg = line_str.split(":", 1)[1].strip()
                    if ("<" in msg or ">" in msg) and not (msg.startswith('"') and msg.endswith('"')):
                        # Ignore if inside html quotes or valid
                        errors.append(f"Block {idx + 1}: Unquoted '<' or '>' inside sequence message '{msg}'")
        self.assertEqual(len(errors), 0, "\n".join(errors))

    def test_subgraph_syntax_validity(self):
        """Ensure subgraph declarations with spaces or parentheses use valid 'subgraph id [\"Title\"]' or 'subgraph \"Title\"' format."""
        errors = []
        for idx, block in enumerate(self.raw_blocks):
            for line in block.splitlines():
                line_str = line.strip()
                if line_str.startswith("subgraph"):
                    sub_title = line_str[len("subgraph"):].strip()
                    # If sub_title contains space or parenthesis, it must use `id ["Title"]` or `"Title"` format
                    if (" " in sub_title or "(" in sub_title or ")" in sub_title) and not ("[" in sub_title and "]" in sub_title) and not (sub_title.startswith('"') and sub_title.endswith('"')):
                        errors.append(f"Block {idx + 1}: Invalid subgraph declaration '{line_str}'. Must use 'subgraph id [\"Title\"]'")
        self.assertEqual(len(errors), 0, "\n".join(errors))

if __name__ == "__main__":
    unittest.main()
