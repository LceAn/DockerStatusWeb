from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

import requests

from app import initapp
from app.models.model import get_container_info


class SamplingTests(TestCase):
    def test_list_mounts_avoid_extra_calls_and_stopped_containers_need_no_stats(self):
        rows = [{"Id": "a1", "State": "exited", "Mounts": [{"Destination": "/data"}]},
                {"Id": "b2", "State": "running", "Mounts": []}]
        with patch("app.models.model._get_json", side_effect=[rows, {"networks": {}}]) as read:
            output = get_container_info()
        self.assertEqual(read.call_count, 2)
        self.assertEqual(output[0]["volumes"], rows[0]["Mounts"])
        self.assertEqual(output[0]["stats_status"], "inactive")
        self.assertEqual(output[1]["stats_status"], "ok")

    def test_failed_sample_and_disappearing_container_leave_neighbours_usable(self):
        def respond(session, path):
            if "all=true" in path:
                return [{"Id": "a", "State": "running"}, {"Id": "b", "State": "running", "Mounts": []}]
            if "/a/" in path:
                raise requests.Timeout("unavailable")
            return {"memory_stats": {"usage": 3, "limit": 4}}

        with patch("app.models.model._get_json", side_effect=respond):
            one, two = get_container_info()
        self.assertEqual(one["stats_status"], "unavailable")
        self.assertFalse(one["mounts_available"])
        self.assertEqual(two["memory_usage_percent"], 75)
        self.assertTrue(two["mounts_available"])

    def test_limited_parallel_sampling_preserves_listing_order(self):
        barrier = Barrier(2, timeout=3)
        def respond(session, path):
            if "all=true" in path:
                return [{"Id": str(i), "Mounts": []} for i in range(6)]
            barrier.wait()
            return {"cpu_stats": {}}
        with patch("app.models.model._get_json", side_effect=respond):
            output = get_container_info(workers=2)
        self.assertEqual([row["id"] for row in output], list("012345"))

    def test_malformed_metrics_and_invalid_listing_are_isolated(self):
        with patch("app.models.model._get_json", side_effect=[
            [{"Id": "a", "Names": [], "Mounts": []}],
            {"networks": {"eth0": None}, "memory_stats": {"usage": "invalid"}},
        ]):
            row, = get_container_info()
        self.assertEqual(row["stats_status"], "unavailable")
        with patch("app.models.model._get_json", return_value={"error": "bad list"}):
            self.assertEqual(initapp().test_client().get("/api/containers").status_code, 503)

    def test_concurrent_readers_share_samples_and_failures_do_not_poison_cache(self):
        app = initapp()
        def request():
            return app.test_client().get("/api/containers").status_code
        with patch("app.views.main.get_container_info", side_effect=[
                requests.Timeout("busy"), [{"name": "app"}]]) as gather:
            self.assertEqual(request(), 503)
            with ThreadPoolExecutor(4) as pool:
                self.assertEqual(list(pool.map(lambda _: request(), range(4))), [200] * 4)
            self.assertEqual(gather.call_count, 2)

    def test_refresh_after_cache_expiry(self):
        with patch("app.views.main.monotonic", return_value=0) as clock:
            client = initapp().test_client()
            with patch("app.views.main.get_container_info", side_effect=[[], [{"id": "next"}]]) as read:
                self.assertEqual(client.get("/api/containers").get_json(), [])
                self.assertEqual(client.get("/api/containers").get_json(), [])
                clock.return_value = 100
                self.assertEqual(client.get("/api/containers").get_json(), [{"id": "next"}])
                self.assertEqual(read.call_count, 2)

    def test_dashboard_assets_are_served_by_the_flask_app(self):
        client = initapp().test_client()
        html = client.get("/").get_data(as_text=True)
        for asset in ("dashboard.css", "dashboard.js"):
            link = "/static/" + asset
            self.assertIn(link, html)
            with client.get(link) as response:
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.data)
