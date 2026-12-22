import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from stan_coding_context import build_request,reference_topics
from stan_coding_documents import folder_context
from stan_official_reference import search_official
from stan_user_preferences import set_network

class PreviewTests(unittest.TestCase):
    def setUp(self): set_network(False)
    def test_history(self):
        val=build_request(SimpleNamespace(),"Сделай кнопку паузы",[{"role":"user","content":"Моя игра на Godot 4"}],auto_reference=False)
        self.assertIn("Godot 4",val)
        self.assertTrue(val.startswith("Сделай кнопку паузы"))
        self.assertIn(("Godot","pause"),reference_topics("пауза","Godot 4",[]))
    def test_search_fallback(self):
        rows=search_official("Godot","pause")
        self.assertTrue(rows)
        self.assertIn("docs.godotengine.org",rows[0][1])
    def test_selected_project(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"project.godot").write_text("project metadata",encoding="utf-8")
            (root/"menu.gd").write_text("func pause_menu(): pass\npassword = 'secret-value'",encoding="utf-8")
            (root/".env").write_text("pause SECRET",encoding="utf-8")
            (root/"token.txt").write_text("pause hidden-value",encoding="utf-8")
            rows,_=folder_context(root,"pause")
            self.assertEqual(rows,[("menu.gd","func pause_menu(): pass")])
            val=build_request(SimpleNamespace(root=root),"pause menu",auto_reference=False,project_search=True)
            self.assertIn("Godot",val)
            self.assertIn("menu.gd",val)
            self.assertNotIn("secret-value",val)
            self.assertNotIn("hidden-value",val)
    def test_bounded_context(self):
        val=build_request(SimpleNamespace(),"current request",[{"role":"user","content":"x"*15000}]*20,auto_reference=False)
        self.assertLessEqual(len(val),7000)
        self.assertTrue(val.startswith("current request"))
    def test_offline(self):
        with patch("stan_official_reference.build_opener",side_effect=AssertionError("network called")):
            self.assertTrue(search_official("Godot","pause"))
if __name__=="__main__": unittest.main()
