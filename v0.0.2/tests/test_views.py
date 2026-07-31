import unittest
from unittest.mock import patch

import requests

from app import initapp


class ContainerRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = initapp().test_client()

    @patch("app.views.main.get_container_info")
    def test_docker_failure_returns_structured_503(self, get_container_info):
        get_container_info.side_effect = requests.ConnectionError("offline")

        response = self.client.get("/api/containers")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["error"], "docker_api_unavailable")


if __name__ == "__main__":
    unittest.main()
