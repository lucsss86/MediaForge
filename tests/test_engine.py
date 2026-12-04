import unittest
from engine import parse_links, _safe
class TestLinks(unittest.TestCase):
    def test_mixed(self):
        self.assertEqual(parse_links("hello https://youtu.be/abcdefghijk?t=2, https://www.youtube.com/watch?v=abcdefghijk\nhttps://example.org/a.mp4."),["https://www.youtube.com/watch?v=abcdefghijk","https://example.org/a.mp4"])
    def test_invalid(self):
        self.assertEqual(parse_links("http://example.org https://u:p@example.org/a"),[])
    def test_names(self):
        self.assertEqual(_safe("CON"),"_CON")
if __name__=="__main__": unittest.main()
