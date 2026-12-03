import json
import os


class ConfigReader:
    @staticmethod
    def read_config():
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "testdata", "config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as file:
                config = json.load(file)
        except FileNotFoundError:
            raise Exception(f"Configuration file not found at: {config_path}")
        except json.JSONDecodeError:
            raise Exception("Error parsing config.json. Please ensure it is valid JSON.")

        if os.environ.get("BROWSER"):
            config["browser"] = os.environ["BROWSER"]
        if os.environ.get("BASE_URL"):
            config["base_url"] = os.environ["BASE_URL"]

        headless_env = os.environ.get("HEADLESS")
        if headless_env is not None:
            config["headless"] = headless_env.strip().lower() in ("1", "true", "yes")
        elif os.environ.get("CI", "").strip().lower() == "true":
            config["headless"] = True

        return config
