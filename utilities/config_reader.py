import json
import os
from dotenv import load_dotenv


class ConfigReader:
    @staticmethod
    def read_config():
        project_root = os.path.dirname(os.path.dirname(__file__))
        load_dotenv(os.path.join(project_root, ".env"))

        config_path = os.path.join(project_root, "testdata", "config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as file:
                config = json.load(file)
        except FileNotFoundError:
            raise Exception(f"Configuration file not found at: {config_path}")
        except json.JSONDecodeError:
            raise Exception("Error parsing config.json. Please ensure it is valid JSON.")

        local_config_path = os.path.join(project_root, "testdata", "config.local.json")
        if os.path.exists(local_config_path):
            with open(local_config_path, "r", encoding="utf-8") as local_file:
                config.update(json.load(local_file))

        if os.environ.get("BROWSER"):
            config["browser"] = os.environ["BROWSER"]
        if os.environ.get("BASE_URL"):
            config["base_url"] = os.environ["BASE_URL"]

        if os.environ.get("TEST_USERNAME"):
            config["default_user"] = os.environ["TEST_USERNAME"]
        if os.environ.get("TEST_PASSWORD"):
            config["default_password"] = os.environ["TEST_PASSWORD"]

        if not config.get("default_user") or not config.get("default_password"):
            raise ValueError(
                "Missing TEST_USERNAME or TEST_PASSWORD. Copy .env.example to .env and set your credentials."
            )

        headless_env = os.environ.get("HEADLESS")
        if headless_env is not None:
            config["headless"] = headless_env.strip().lower() in ("1", "true", "yes")
        elif os.environ.get("CI", "").strip().lower() == "true":
            config["headless"] = True

        return config
