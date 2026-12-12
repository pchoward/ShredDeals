"""Pre-order deposits aren't deals (owner, 2026-12-12)."""

import unittest

import sports
from filters import filter_reason


class PreorderDeposits(unittest.TestCase):
    def test_deposits_and_preorders_are_left_out(self):
        with sports.BMX.active():
            for name in ("Profile Racing x native cory collab Seats *pre order deposit*",
                         "Profile racing elite x native cory wrapped hubs *pre order deposit*",
                         "Cult Control Frame (Pre-Order)", "Kink Gap Bike - Preorder"):
                self.assertEqual(filter_reason(name, "Seating", price_new="50", price_old="300"),
                                 "catalog scope: pre-order deposit", name)

    def test_ordinary_listings_are_kept(self):
        with sports.BMX.active():
            self.assertIsNone(filter_reason("Profile Racing Elite Rear Hub", "Wheel Parts", price_new="250", price_old="300"))


if __name__ == "__main__":
    unittest.main()
