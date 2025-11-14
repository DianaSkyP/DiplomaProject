"""
Конфигурационные настройки для автоматизации тестирования
"""
import os
from typing import Optional


class Settings:
    """Настройки приложения для тестирования"""

    # Базовые URL
    BASE_URL: str = os.getenv("BASE_URL", "https://ru.yougile.com")
    API_URL: str = os.getenv(
        "API_URL",
        "https://yougile.com/api-v2"
    )
    API_AUTH_URL: str = os.getenv(
        "API_AUTH_URL",
        "https://yougile.com/api-v2/auth/keys"
    )
    DATA_INIT_URL: str = os.getenv(
        "DATA_INIT_URL",
        "https://yougile.com/data/init"
    )

    # Пути страниц
    LOGIN_PAGE_PATH: str = os.getenv(
        "LOGIN_PAGE_PATH", "/team/settings-account"
    )
    PROJECTS_PAGE_PATH: str = os.getenv("PROJECTS_PAGE_PATH", "/projects")

    # Настройки браузера
    BROWSER: str = os.getenv("BROWSER", "chrome")
    HEADLESS: bool = os.getenv("HEADLESS", "false").lower() == "true"
    WINDOW_SIZE: tuple = (1920, 1080)

    # Таймауты
    IMPLICIT_WAIT: int = 10
    EXPLICIT_WAIT: int = 20
    PAGE_LOAD_TIMEOUT: int = 60

    # Тестовые данные (из переменных окружения)
    TEST_EMAIL: str = os.getenv("TEST_EMAIL", "")
    TEST_PASSWORD: str = os.getenv("TEST_PASSWORD", "")
    COMPANY_ID: str = os.getenv("COMPANY_ID", "")

    # API настройки
    API_TOKEN: Optional[str] = os.getenv("YOUGILE_TOKEN")
    API_TIMEOUT: int = 30

    # Пути до директорий
    SCREENSHOTS_DIR: str = os.getenv("SCREENSHOTS_DIR", "screenshots")
    REPORTS_DIR: str = os.getenv("REPORTS_DIR", "reports")
    ALLURE_RESULTS_DIR: str = os.getenv("ALLURE_RESULTS_DIR", "allure-results")


settings = Settings()
