"""Analyses are displayed by name, never by number; measured values are never rewritten."""
from django.test import SimpleTestCase

from delivery.templatetags.idp_labels import idea_name, idea_names, idea_names_list


class AnalysisNameTests(SimpleTestCase):
    def test_number_becomes_name(self):
        self.assertEqual(idea_name('4.09'), 'Chemin critique')
        self.assertEqual(idea_name('1.03'), 'MTTR Prediction')   # historical lab fixture
        self.assertEqual(idea_name('9.99'), '9.99')
        self.assertEqual(idea_names_list(['1.01', '4.09']), 'Suggestion du passage décisif CI, Chemin critique')

    def test_numbers_in_sentences_become_names(self):
        self.assertEqual(idea_names('L’analyse 4.09 montre le chemin.'), 'L’analyse « Chemin critique » montre le chemin.')
        self.assertEqual(idea_names('Les analyses 1.01 et 2.02 confirment.'),
                         'Les analyses « Suggestion du passage décisif CI » et « Hypothèses de cause de panne » confirment.')

    def test_other_numbers_are_kept(self):
        for text in ('Durée 0.020601 min', 'version 2.19.0', 'score 1.075', 'AP 0,524', 'durée 12.03 s', '5.01'):
            self.assertEqual(idea_names(text), text)
