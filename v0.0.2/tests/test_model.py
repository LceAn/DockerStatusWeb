import unittest
from unittest.mock import Mock, call

from app.models.model import get_container_info


class ContainerInfoTests(unittest.TestCase):
    def test_requests_use_timeout_and_validate_status(self):
        session = Mock()
        list_response = Mock()
        list_response.json.return_value = [{"Id": "abc", "Names": ["/demo"]}]
        stats_response = Mock()
        stats_response.json.return_value = {
            "cpu_stats": {"cpu_usage": {"total_usage": 30}, "system_cpu_usage": 100, "online_cpus": 2},
            "precpu_stats": {"cpu_usage": {"total_usage": 10}, "system_cpu_usage": 50},
            "memory_stats": {"usage": 1048576, "limit": 2097152},
            "networks": {"eth0": {"rx_bytes": 1024, "tx_bytes": 2048}},
        }
        details_response = Mock()
        details_response.json.return_value = {"Mounts": []}
        session.get.side_effect = [list_response, stats_response, details_response]

        result = get_container_info(session=session)

        self.assertEqual(result[0]["name"], "demo")
        self.assertEqual(result[0]["cpu_usage"], 80.0)
        self.assertEqual(session.get.call_count, 3)
        for response in (list_response, stats_response, details_response):
            response.raise_for_status.assert_called_once_with()
        for request_call in session.get.call_args_list:
            self.assertIn("timeout", request_call.kwargs)

    def test_missing_cpu_stats_uses_single_cpu_limit(self):
        session = Mock()
        list_response = Mock()
        list_response.json.return_value = [{"Id": "abc", "Names": ["/demo"]}]
        stats_response = Mock()
        stats_response.json.return_value = {
            "memory_stats": {},
            "networks": {},
        }
        details_response = Mock()
        details_response.json.return_value = {"Mounts": []}
        session.get.side_effect = [list_response, stats_response, details_response]

        result = get_container_info(session=session)

        self.assertEqual(result[0]["cpu_usage"], 0.0)
        self.assertEqual(result[0]["cpu_limit"], 100)

    def test_stopped_container_needs_no_stats_and_preserves_mounts(self):
        session = Mock()
        listing, details = Mock(), Mock()
        listing.json.return_value = [{"Id": "0123456789abcdef", "Names": [], "State": "exited"}]
        details.json.return_value = {"Mounts": [{"Destination": "/data"}]}
        session.get.side_effect = [listing, details]
        item, = get_container_info(session)
        self.assertEqual(item["name"], "0123456789ab")
        self.assertEqual(item["state"], "exited")
        self.assertEqual(item["memory_usage"], 0)
        self.assertEqual(item["volumes"], details.json.return_value["Mounts"])
        self.assertEqual(session.get.call_count, 2)
        self.assertTrue(session.get.call_args_list[-1].args[0].endswith("/json"))

    def test_partial_stats_do_not_break_running_container(self):
        session = Mock()
        listing, stats, details = Mock(), Mock(), Mock()
        listing.json.return_value = [{"Id": "demo", "State": "running", "Names": ["/app"]}]
        stats.json.return_value = {"cpu_stats": {}, "precpu_stats": {},
                                   "networks": {"eth0": {"rx_bytes": 2048}}}
        details.json.return_value = {}
        session.get.side_effect = [listing, stats, details]
        item, = get_container_info(session)
        self.assertEqual(item["cpu_usage"], 0)
        self.assertEqual(item["memory_usage_percent"], 0)
        self.assertEqual(item["network_rx_rate"], 2)
        self.assertEqual(item["network_tx_rate"], 0)


if __name__ == "__main__":
    unittest.main()
