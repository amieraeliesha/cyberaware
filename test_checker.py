"""Automatic checks. Run with: python -m unittest"""
import unittest

import checker
import experiment


class Tests(unittest.TestCase):
    def level(self, password):
        return checker.check(password)["name"]

    def test_common_tricks_stay_weak(self):
        for password in ("password", "P@ssw0rd1!", "qwerty123", "Aina2003!",
                         "12/05/2003", "aaaaaaaaaaaa", "Nasilemak@99"):
            self.assertEqual(self.level(password), "Very weak", password)

    def test_long_random_ones_are_strong(self):
        self.assertEqual(self.level("kT9#vLq2@xWzP4m!"), "Strong")
        self.assertEqual(self.level("orbit cactus violin maple tundra"), "Strong")

    def test_pieces_rebuild_the_password(self):
        for password in ("Sayang123!", "a", "x y z", "P@ssw0rd-2024-qwerty"):
            pieces = checker.check(password)["pieces"]
            self.assertEqual("".join(text for text, _ in pieces), password)

    def test_a_longer_password_is_never_easier(self):
        for password in ("kucing", "Tr0ub4dor&3", "blue-river-92"):
            shorter = checker.check(password)["guesses"]
            self.assertGreaterEqual(checker.check(password + "#v")["guesses"], shorter)

    def test_leaked_passwords_are_new_to_the_checker(self):
        known = set(checker.read("common_passwords.txt"))
        self.assertFalse(known & set(checker.read("test_leaked.txt")))

    def test_old_rule(self):
        self.assertTrue(checker.old_rule("P@ssw0rd1!"))
        self.assertFalse(checker.old_rule("orbit cactus violin maple tundra"))

    def test_groups(self):
        groups = experiment.make_groups()
        self.assertEqual([len(g) for g in groups.values()], [1000, 200, 200, 200])


if __name__ == "__main__":
    unittest.main()
