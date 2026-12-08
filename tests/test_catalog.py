import unittest

from tools.catalog import check_graph


class ExternalProviderTests(unittest.TestCase):
    target = "linux.apt"

    def setUp(self):
        self.rule = {
            "environments": ["native"],
            "provides": "docker",
            "wsl_provider": "windows-docker-desktop",
            "methods": {"docker-ce": {"install_requires": ["curl"]}},
        }
        self.items = {
            "app": {self.target: {"requires": ["docker"]}},
            "docker": {self.target: self.rule},
            "curl": {self.target: {"environments": ["native"]}},
        }

    def test_wsl_consumer_can_use_docker_with_native_install_tools(self):
        check_graph(self.items, self.target)

    def test_implicit_method_tool_only_needs_install_environments(self):
        self.rule["methods"] = {"cargo": {}}
        self.items["rust-toolchain"] = {self.target: {"environments": ["native"]}}
        check_graph(self.items, self.target)

    def test_rule_dependency_must_cover_wsl(self):
        self.rule["requires"] = ["curl"]
        with self.assertRaisesRegex(ValueError, "incompatible environments app -> docker -> curl"):
            check_graph(self.items, self.target)

    def test_install_tool_must_cover_actual_install_environment(self):
        self.items["curl"][self.target]["environments"] = ["wsl"]
        with self.assertRaisesRegex(ValueError, "incompatible environments app -> docker -> curl"):
            check_graph(self.items, self.target)
