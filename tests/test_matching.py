"""Перевіряє індексований пошук за допомогою збереженого прямого пошуку."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from text_matching import (
    MATCH_LANGUAGE, contains_item, item_matcher, mask_item, stem_tokens,
)
from language_packs import ConceptIndex, independent_support


class MatchingTests(unittest.TestCase):
    def test_concept_index_preserves_masked_multilingual_and_hyphen_matches(self):
        forms = ["суд", "морський", "морський порт", "нагляду", "порт",
                 "военно-морской", "naval port", "porto", "lučka uprava"]
        title = "суд військово-морський порт военно-морской naval port porto lučka uprava"
        for language in ("uk", "ru", "en", "it", "hr"):
            token = MATCH_LANGUAGE.set(language)
            try:
                index = ConceptIndex([{"id": "test", "terms": forms}], language)
                tokens = stem_tokens(title)
                for masked in (tokens, mask_item(tokens, "порт")):
                    result = index.find(masked, title)
                    self.assertEqual({form for _, form in result["test"]},
                                     {form for form in forms if contains_item(masked, form)})
            finally:
                MATCH_LANGUAGE.reset(token)

    def test_independent_passages_get_separate_credit(self):
        groups = [{(0, 3)}, {(1, 3)}, {(4, 5)}, {(4, 5)}]
        self.assertEqual(independent_support(groups), 2)
        self.assertEqual(independent_support(list(reversed(groups))), 2)

    def test_index_matches_direct_search(self):
        randomizer = random.Random(230)
        words = ['суд', 'судно', 'військово-морський', 'военно-морской',
                 'морський', 'морской', 'навчальний', 'округ', 'школа',
                 'карантин', 'лікарня', 'больница', 'ремонт', '1850', '__masked__']
        for language in ('uk', 'ru'):
            token = MATCH_LANGUAGE.set(language)
            try:
                for _ in range(120):
                    tokens = stem_tokens(' '.join(randomizer.choices(words, k=randomizer.randrange(20))))
                    matches = item_matcher(tokens)
                    items = ['', '!!!', *words] + [
                        ' '.join(randomizer.choices(words, k=randomizer.randrange(2, 5)))
                        for _ in range(15)
                    ]
                    for item in items:
                        with self.subTest(language=language, tokens=tokens, item=item):
                            expected = contains_item(tokens, item)
                            self.assertEqual(matches(item), expected)
                            self.assertEqual(matches(item), expected)  # repeated lookup
            finally:
                MATCH_LANGUAGE.reset(token)

    def test_category_masks_have_separate_indexes(self):
        tokens = stem_tokens('метрична книга і ремонт лікарні')
        unmasked = item_matcher(tokens)
        masked = item_matcher(mask_item(tokens, 'метрична книга'))
        self.assertTrue(unmasked('книга'))
        self.assertFalse(masked('книга'))
        self.assertTrue(masked('ремонт лікарні'))
        self.assertTrue(unmasked('книга'))

    def test_language_is_captured_for_each_index(self):
        matchers = []
        for language in ('uk', 'ru'):
            token = MATCH_LANGUAGE.set(language)
            try:
                matchers.append(item_matcher(stem_tokens('карантинного режима')))
            finally:
                MATCH_LANGUAGE.reset(token)
        for _ in range(2):
            for language, matches in zip(('uk', 'ru'), matchers):
                token = MATCH_LANGUAGE.set(language)
                try:
                    expected = contains_item(stem_tokens('карантинного режима'), 'режим')
                finally:
                    MATCH_LANGUAGE.reset(token)
                self.assertEqual(matches('режим'), expected)


if __name__ == '__main__':
    unittest.main()
