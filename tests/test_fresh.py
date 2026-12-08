import unittest

from buddy.daemon import rolled_over


def run(steps):
    """steps: (now, reported reset, % used) per updater tick. Returns the times it celebrated."""
    window, hits = None, []
    for now, reset, pct in steps:
        celebrate, window = rolled_over(window, reset, pct, now)
        if celebrate:
            hits.append(now)
    return hits


class FreshLimits(unittest.TestCase):
    def test_once_when_nothing_is_reported_after_the_reset(self):
        # the stuck "Fresh limits!": no 5h window in the status line until the next message
        self.assertEqual(run([(90, 100, 40), (101, None, None), (102, None, None), (900, None, None)]), [101])

    def test_once_when_the_old_time_is_still_reported(self):
        self.assertEqual(run([(90, 100, 40), (101, 100, 0), (102, 100, 0), (103, None, None)]), [101])

    def test_once_when_the_next_window_is_already_there(self):
        self.assertEqual(run([(90, 100, 40), (101, 18100, 1), (102, 18100, 2)]), [101])

    def test_not_after_a_barely_used_window(self):
        self.assertEqual(run([(90, 100, 5), (101, None, None)]), [])

    def test_not_for_a_window_that_ended_before_the_updater_started(self):
        self.assertEqual(run([(500, 100, 0), (501, None, None)]), [])

    def test_a_gap_before_the_reset_is_not_one(self):
        self.assertEqual(run([(50, 100, 40), (60, None, None), (70, 100, 41), (101, None, None)]), [101])


if __name__ == "__main__":
    unittest.main()
