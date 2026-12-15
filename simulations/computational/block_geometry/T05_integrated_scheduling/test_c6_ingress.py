"""Small negative controls for the ingress gate. No synthetic traffic in C6."""
from collections import Counter
import unittest

from run_h3_l2_integrated_i4b2b3c6_execute import SHARED_RESTORE_TICK, check_ingress


class IngressTests(unittest.TestCase):
    def setUp(self):
        self.stats = Counter(user_accepted=2160, user_invalid=6, user_duplicate=6,
                             native_system_request_hops=1194, fifo_request_departures=1194,
                             fifo_protocol_departures=3936, m1_served_frames=3936,
                             physical_fault_end=SHARED_RESTORE_TICK,
                             physical_fault_eligible_slot_blocks=1, physical_fault_edge_repairs=25)

    def test_overlap_required_only_on_shared_edges(self):
        check_ingress(self.stats, False)
        with self.assertRaisesRegex(AssertionError, "missing natural"):
            check_ingress(self.stats, True)
        self.stats.update(fifo_mixed_choices=1, fifo_mixed_request_first=1)
        check_ingress(self.stats, True)
        with self.assertRaisesRegex(AssertionError, "unexpected overlap"):
            check_ingress(self.stats, False)

    def test_counters_must_reconcile(self):
        self.stats.update(fifo_mixed_choices=1)
        with self.assertRaises(AssertionError):
            check_ingress(self.stats, True)

    def test_no_unpaid_protocol_traffic(self):
        self.stats["fifo_protocol_departures"] -= 1
        with self.assertRaises(AssertionError):
            check_ingress(self.stats, False)


if __name__ == "__main__":
    unittest.main()
