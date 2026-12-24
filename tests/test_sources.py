"""python -m unittest tests.test_sources"""

import textwrap
import unittest

from notice.sources import find


def groups(text):
    return find(textwrap.dedent(text), "test_x.py")


def numbers(text):
    return [n for g in groups(text) for n in g.numbers]


class Expected(unittest.TestCase):
    def test_answers_are_found_and_inputs_are_not(self):
        self.assertEqual(numbers("""
            def test_a():
                assert rate(21.55, 40.31) == approx(3.065, rel=0.0125)
                assert_allclose(rate(18.02), [1.234, 5.678], rtol=1.25e-3)
                assert abs(rate(18.03) - 2.718) < 0.00125
        """), ["3.065", "1.234", "5.678", "2.718"])

    def test_names_that_say_expected(self):
        self.assertEqual(numbers("""
            def test_a():
                temperature = 21.55
                expected = pd.Series([3.065, 4.121], index=days)
                expected["sum"] = 7.186
                assert_series_equal(rate(temperature), expected)
        """), ["3.065", "4.121", "7.186"])

    def test_only_the_answer_columns_of_a_table(self):
        self.assertEqual(numbers("""
            @pytest.mark.parametrize("temperature, expected", [(21.55, 3.065), pytest.param(22.65, 4.121)])
            def test_a(temperature, expected):
                assert rate(temperature) == approx(expected)
        """), ["3.065", "4.121"])

    def test_limits_and_round_numbers_are_left_out(self):
        self.assertEqual(numbers("""
            def test_a():
                assert 3.125 < rate(20.0) < 3.215
                assert rate(20.0) == 10.0
                assert count() == 1250
        """), [])

    def test_an_input_handed_back_is_not_an_answer(self):
        self.assertEqual(numbers("""
            def test_a():
                place = read(latitude=44.4675, longitude=-73.2075)
                assert place["latitude"] == 44.4675
                assert place["longitude"] == -73.2075
                assert place["height"] == 41.25
        """), ["41.25"])


class Sources(unittest.TestCase):
    def source(self, text):
        (group,) = groups(text)
        return group.source

    def test_a_source_in_a_comment_or_a_docstring(self):
        self.assertEqual(self.source("""
            def test_a():
                # Allen et al. (1998), example 17
                assert rate() == approx(3.065)
        """), "et al")
        self.assertEqual(self.source("""
            def test_a():
                \"\"\"Numbers off a spreadsheet.\"\"\"
                assert rate() == approx(3.065)
        """), "spreadsheet")
        self.assertEqual(self.source("""
            # https://example.org/values
            @fixture
            def expected():
                return [3.065]
        """), "https://")

    def test_more_ways_to_say_it(self):
        for words, found in [("hand-calculated solution", "hand"), ("Values archived from the first run", "Values archived from"),
                             ("Checked against MATLAB 1.4", "Checked against"), ("Haude 1955, October", "Haude 1955"),
                             ("grass, as in Penman (1948)", "(1948)")]:
            self.assertEqual(self.source(f"""
                def test_a():
                    # {words}
                    assert rate() == approx(3.065)
            """), found)

    def test_at_the_top_of_the_file_or_the_class(self):
        self.assertEqual(self.source("""
            \"\"\"Compared with JASP.\"\"\"

            def test_a():
                assert rate() == approx(3.065)
        """), "Compared")
        self.assertEqual(self.source("""
            class TestRate:
                \"\"\"Example 17 on page 72.\"\"\"

                def test_a(self):
                    assert rate() == approx(3.065)
        """), "page")

    def test_a_date_is_not_a_source(self):
        self.assertEqual(self.source("""
            def test_a():
                # sunrise on 2015-01-02, and again in June 2016
                assert rate() == approx(3.065)
        """), "")

    def test_nothing_said(self):
        self.assertEqual(self.source("""
            # Somebody else's test, from 1998.
            x = 1

            def test_a():
                # the usual case
                assert rate() == approx(3.065)
        """), "")


if __name__ == "__main__":
    unittest.main()
