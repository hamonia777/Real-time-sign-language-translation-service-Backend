"""Run inside sign-backend after startup to restore existing learning seed data."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def initialize_database(request, expected, sentences):
    counts = {}
    for category, titles in expected.items():
        path = '/api/v1/learning/lessons?category=' + category
        rows = request('GET', path)['items']
        missing = titles - {row['title'] for row in rows}
        incomplete = False
        if category == 'sentence' and not missing:
            for row in rows:
                if row['title'] not in sentences:
                    continue
                words = request('GET', '/api/v1/learning/sentences/' + str(row['lesson_id']) + '/words')['words']
                if [(w['word_order'], w['title']) for w in words] != list(enumerate(sentences[row['title']], 1)):
                    incomplete = True
                    break
        if missing or incomplete:
            seed = 'sentences' if category == 'sentence' else category
            result = request('POST', '/api/v1/learning/seed/' + seed)
            if result.get('missing_words'):
                raise RuntimeError('Sentence seed contains unresolved word references')
            rows = request('GET', path)['items']
        if titles - {row['title'] for row in rows}:
            raise RuntimeError('Learning initialization incomplete: ' + category)
        if category == 'sentence':
            for row in rows:
                if row['title'] not in sentences:
                    continue
                words = request('GET', '/api/v1/learning/sentences/' + str(row['lesson_id']) + '/words')['words']
                if [(w['word_order'], w['title']) for w in words] != list(enumerate(sentences[row['title']], 1)):
                    raise RuntimeError('Sentence learning word mappings are incomplete')
        counts[category] = len(rows)
    request('GET', '/api/v1/users/ranking')
    return {'lessons': counts, 'sentence_mappings_verified': True, 'ranking_verified': True}


def main():
    def request(method, path):
        with urlopen(Request('http://127.0.0.1:8000' + path, method=method), timeout=120) as response:
            return json.load(response)

    for attempt in range(90):
        try:
            request('GET', '/api/v1/learning/lessons?category=fingerspell')
            break
        except (HTTPError, URLError, TimeoutError, OSError):
            if attempt == 89:
                raise RuntimeError('Application did not become database-ready') from None
            time.sleep(2)

    from main.domain.learning.service.lesson_service import (
        KOREAN_CONSONANTS, KOREAN_VOWELS, WORD_CATEGORY_MAP,
        SENTENCES_TXT_PATH, SENTENCE_WORD_ALIASES,
    )
    sentences = {}
    for line in SENTENCES_TXT_PATH.read_text(encoding='utf-8').splitlines():
        if line.strip().startswith('#') or '=' not in line:
            continue
        words, title = line.split('=', 1)
        words = [SENTENCE_WORD_ALIASES.get(word.strip(), word.strip()) for word in words.split(',') if word.strip()]
        if title.strip() and words:
            sentences[title.strip()] = words
    if not sentences:
        raise RuntimeError('Existing sentence curriculum is empty')
    expected = {'fingerspell': set(KOREAN_CONSONANTS + KOREAN_VOWELS), 'word': set(WORD_CATEGORY_MAP), 'sentence': set(sentences)}
    print(json.dumps(initialize_database(request, expected, sentences), ensure_ascii=False))


if __name__ == '__main__':
    main()
