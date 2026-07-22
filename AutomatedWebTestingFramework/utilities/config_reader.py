import json
import os

class ConfigReader:
    @staticmethod
    def read_config():
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "testdata", "config.json")
        try:
            with open(config_path, 'r') as file:
                config = json.load(file)
            return config
        except FileNotFoundError:
            raise Exception(f"Configuration file not found at: {config_path}")
        except json.JSONDecodeError:
            raise Exception("Error parsing config.json. Please ensure it is valid JSON.")
