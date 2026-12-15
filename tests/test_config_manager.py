from src.config_manager import ConfigManager


def test_default_config_has_hotkeys_and_language_defaults(tmp_path):
    manager = ConfigManager(config_path=tmp_path / "config.json")

    config = manager.load()

    assert config["source_language"] == "auto"
    assert config["target_language"] == "zh"
    assert config["hotkeys"]["translate"] == "<ctrl>+<shift>+t"


def test_save_does_not_write_credentials_to_json(tmp_path):
    manager = ConfigManager(config_path=tmp_path / "config.json")

    manager.save({"translation_engine": "baidu", "api_key": "secret"})

    assert "secret" not in (tmp_path / "config.json").read_text(encoding="utf-8")


def test_credentials_use_keyring_backend():
    class FakeKeyring:
        values = {}

        def set_password(self, service, user, value):
            self.values[(service, user)] = value

        def get_password(self, service, user):
            return self.values.get((service, user))

    backend = FakeKeyring()
    manager = ConfigManager(keyring_backend=backend)

    manager.set_credential("baidu", {"app_id": "id", "secret_key": "secret"})

    assert manager.get_credential("baidu") == {"app_id": "id", "secret_key": "secret"}
