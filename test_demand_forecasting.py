import unittest
from demand_forecasting import moving_average


class TestDemandForecasting(unittest.TestCase):

    def test_normal_sales(self):
        self.assertEqual(
            moving_average([10, 15, 12, 18, 15]), 15.0
        )

    def test_insufficient_data(self):
        self.assertIsNone(moving_average([10, 15]))

    def test_zero_sales(self):
        self.assertEqual(moving_average([0, 0, 0]), 0.0)

    def test_custom_window(self):
        self.assertEqual(
            moving_average([10, 20, 30, 40], 4), 25.0
        )

    def test_negative_quantity(self):
        with self.assertRaises(ValueError):
            moving_average([10, -5, 20])

    def test_empty_history(self):
        self.assertIsNone(moving_average([]))

    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            moving_average([10, 20, 30], 0)

    def test_invalid_data_type(self):
        with self.assertRaises(ValueError):
            moving_average([10, "abc", 20])


if __name__ == "__main__":
    unittest.main()