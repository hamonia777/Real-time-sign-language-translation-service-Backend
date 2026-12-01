"""Verify recovery handles both an empty DB and an interrupted initialization."""
import importlib.util
from pathlib import Path
import unittest


class DatabaseBootstrapTests(unittest.TestCase):
    def setUp(self):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'bootstrap_database.py'
        self.assertTrue(script.is_file(), 'Database bootstrap has not been implemented')
        spec = importlib.util.spec_from_file_location('bootstrap_database', script)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.expected = {'fingerspell': {'ㄱ', 'ㄴ'}, 'word': {'저는', '학생'}, 'sentence': {'저는 학생입니다'}}
        self.sentences = {'저는 학생입니다': ['저는', '학생']}
        self.rows = {category: [] for category in self.expected}
        self.mapping = []
        self.posts = []

    def request(self, method, path):
        if method == 'POST':
            self.posts.append(path)
            category = path.rsplit('/', 1)[-1]
            category = 'sentence' if category == 'sentences' else category
            self.rows[category] = [{'title': title, 'lesson_id': index + 1} for index, title in enumerate(sorted(self.expected[category]))]
            if category == 'sentence':
                self.mapping = [{'title': title, 'word_order': index + 1} for index, title in enumerate(self.sentences['저는 학생입니다'])]
            return {}
        if 'lessons?category=' in path:
            return {'items': self.rows[path.split('category=')[1]]}
        if path.endswith('/words'):
            return {'words': self.mapping}
        if path.endswith('/ranking'):
            return []
        self.fail('Unexpected API call: ' + path)

    def test_empty_database_seeds_real_categories_and_sentence_words(self):
        result = self.module.initialize_database(self.request, self.expected, self.sentences)
        self.assertEqual(len(self.posts), 3)
        self.assertEqual(result['lessons'], {'fingerspell': 2, 'word': 2, 'sentence': 1})
        self.assertTrue(result['sentence_mappings_verified'])

    def test_redeploy_leaves_complete_learning_content_unchanged(self):
        self.module.initialize_database(self.request, self.expected, self.sentences)
        self.posts.clear()
        self.module.initialize_database(self.request, self.expected, self.sentences)
        self.assertEqual(self.posts, [])

    def test_partial_seed_and_sentence_mapping_are_repaired(self):
        self.module.initialize_database(self.request, self.expected, self.sentences)
        self.rows['word'].pop()
        self.mapping.pop()
        self.posts.clear()
        self.module.initialize_database(self.request, self.expected, self.sentences)
        self.assertEqual(self.posts, ['/api/v1/learning/seed/word', '/api/v1/learning/seed/sentences'])

    def test_failed_seed_does_not_report_success(self):
        def ineffective_seed(method, path):
            return {} if method == 'POST' else self.request(method, path)
        with self.assertRaisesRegex(RuntimeError, 'fingerspell'):
            self.module.initialize_database(ineffective_seed, self.expected, self.sentences)
