from pathlib import Path
import yaml


class Config:
    """Loads application configuration from YAML."""

    def __init__(self, config_path: str = "config/companies.yaml"):
        self.config_path = Path(config_path)

        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as file:
            self.config = yaml.safe_load(file)

    @property
    def greenhouse_companies(self):
        return self.config.get("greenhouse", [])

    @property
    def keywords(self):
        return self.config.get("keywords", [])

    @property
    def locations(self):
        return self.config.get("locations", [])

    @property
    def max_experience(self):
        return self.config.get("experience", {}).get("max_years", 3)
    
    @property
    def lever_companies(self):
        return self.config.get("lever", [])
