from app.features.settings.repository import SettingsRepository


def get_settings_repo() -> SettingsRepository:
    return SettingsRepository()
