"""
Unit tests for the password generation and strength logic.

Run with:
    python -m unittest -v
or:
    python test_password_logic.py
"""

import unittest

import password_logic as pl


class GenerationTests(unittest.TestCase):

    def test_length_is_respected(self):
        for length in (8, 12, 20, 64):
            pw = pl.generate_password(
                length, use_lower=True, use_digits=True
            )
            self.assertEqual(len(pw), length)

    def test_rejects_length_below_minimum(self):
        with self.assertRaises(pl.PasswordCriteriaError):
            pl.generate_password(7, use_lower=True, use_upper=True)

    def test_rejects_non_integer_length(self):
        for bad in ("12", 12.0, None, True):
            with self.assertRaises(pl.PasswordCriteriaError):
                pl.generate_password(bad, use_lower=True, use_upper=True)

    def test_requires_at_least_two_types(self):
        with self.assertRaises(pl.PasswordCriteriaError):
            pl.generate_password(12, use_lower=True)  # only one type
        with self.assertRaises(pl.PasswordCriteriaError):
            pl.generate_password(12)  # no types at all

    def test_only_selected_types_appear(self):
        pw = pl.generate_password(
            40, use_lower=True, use_digits=True
        )
        allowed = set(pl.LOWERCASE + pl.DIGITS)
        self.assertTrue(set(pw).issubset(allowed))
        self.assertFalse(any(c in pl.UPPERCASE for c in pw))
        self.assertFalse(any(c in pl.SYMBOLS for c in pw))

    def test_guarantees_one_of_each_selected_type(self):
        # Run many times because selection is random.
        for _ in range(500):
            pw = pl.generate_password(
                8,
                use_upper=True,
                use_lower=True,
                use_digits=True,
                use_symbols=True,
            )
            self.assertTrue(any(c in pl.UPPERCASE for c in pw), pw)
            self.assertTrue(any(c in pl.LOWERCASE for c in pw), pw)
            self.assertTrue(any(c in pl.DIGITS for c in pw), pw)
            self.assertTrue(any(c in pl.SYMBOLS for c in pw), pw)

    def test_exclude_ambiguous(self):
        for _ in range(300):
            pw = pl.generate_password(
                30,
                use_upper=True,
                use_lower=True,
                use_digits=True,
                exclude_ambiguous=True,
            )
            self.assertFalse(
                set(pw) & pl.AMBIGUOUS,
                f"ambiguous char leaked into {pw!r}",
            )

    def test_passwords_are_not_trivially_repeated(self):
        results = {
            pl.generate_password(16, use_upper=True, use_lower=True,
                                 use_digits=True, use_symbols=True)
            for _ in range(50)
        }
        # Vanishingly unlikely to collide; mainly guards against a constant.
        self.assertGreater(len(results), 45)


class PoolTests(unittest.TestCase):

    def test_build_pools_counts(self):
        pools = pl.build_pools(True, True, False, False)
        self.assertEqual([name for name, _ in pools], ["uppercase", "lowercase"])

    def test_build_pools_excludes_ambiguous(self):
        pools = dict(pl.build_pools(True, True, True, False,
                                    exclude_ambiguous=True))
        self.assertNotIn("0", pools["digits"])
        self.assertNotIn("1", pools["digits"])
        self.assertNotIn("O", pools["uppercase"])
        self.assertNotIn("I", pools["uppercase"])
        self.assertNotIn("l", pools["lowercase"])


class StrengthTests(unittest.TestCase):

    def test_known_classifications(self):
        # length 8, single class -> Weak
        self.assertEqual(pl.password_strength("aaaaaaaa")[0], "Weak")
        # length 8, four classes -> Medium
        self.assertEqual(pl.password_strength("aB3$aaaa")[0], "Medium")
        # length 16, four classes -> Strong
        self.assertEqual(pl.password_strength("aB3$aB3$aB3$aB3$")[0], "Strong")

    def test_percent_in_range_and_monotonic_ish(self):
        weak = pl.password_strength("aaaaaaaa")[1]
        strong = pl.password_strength("aB3$aB3$aB3$aB3$")[1]
        self.assertTrue(0 <= weak <= 100)
        self.assertTrue(0 <= strong <= 100)
        self.assertGreater(strong, weak)

    def test_generated_long_diverse_password_is_strong(self):
        pw = pl.generate_password(20, use_upper=True, use_lower=True,
                                  use_digits=True, use_symbols=True)
        self.assertEqual(pl.password_strength(pw)[0], "Strong")


if __name__ == "__main__":
    unittest.main(verbosity=2)
