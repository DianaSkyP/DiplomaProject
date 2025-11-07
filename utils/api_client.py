"""
API клиент для YouGile
"""
import json
import os
import requests
from typing import Dict, Any, Optional, List
import allure
from config.settings import settings


class YougileAPIClient:
    """API клиент для работы с YouGile"""

    def __init__(
        self,
        token: Optional[str] = None,
        email: Optional[str] = None,
        password: Optional[str] = None
    ):
        self.base_url = settings.API_URL
        self.token = token or settings.API_TOKEN

        # Если токен не предоставлен, но есть email/password,
        # попробуем авторизоваться
        if not self.token and (email or password):
            if email and password:
                self.token = self._authenticate(email, password)
            else:
                raise ValueError(
                    "Either token or both email and password are required"
                )
        elif not self.token:
            raise ValueError(
                "YOUGILE_TOKEN environment variable or "
                "email/password are required. "
                "Please set token or provide credentials."
            )

        # Формат заголовка согласно документации YouGile API:
        # Для api-v1: Authorization: YOUGILE-KEY <ключ API>
        # Для api-v2: используем Bearer token или API ключ
        self.headers = {
            "Content-Type": "application/json"
        }

        # Определяем формат по базовому URL
        if "/api-v1" in self.base_url or "/data/api-v1" in self.base_url:
            self.headers["Authorization"] = (
                f"YOUGILE-KEY {self.token}"
            )
        elif "/api-v2" in self.base_url:
            # Для api-v2 используем Bearer token
            self.headers["Authorization"] = f"Bearer {self.token}"
        else:
            # Для /data endpoints пробуем Bearer token
            self.headers["Authorization"] = f"Bearer {self.token}"

        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.timeout = settings.API_TIMEOUT

        # Устанавливаем cookie с user_key для авторизации
        # Используем только домен ru.yougile.com чтобы избежать дубликатов
        self.session.cookies.set(
            "user_key",
            self.token,
            domain=".ru.yougile.com"
        )

        # Инициализация сессии для /data endpoints
        if "/data" in self.base_url or "/api-v2" in self.base_url:
            self._initialize_session()

    @allure.step("Инициализация сессии")
    def _initialize_session(self) -> None:
        """Инициализировать сессию через /data/init"""
        try:
            init_url = "https://yougile.com/data/init"
            response = self.session.get(init_url, timeout=settings.API_TIMEOUT)
            if response.status_code == 200:
                # Сессия инициализирована, cookies установлены
                pass
        except Exception:
            # Если не удалось инициализировать, продолжаем без этого
            pass

    @allure.step("Авторизация через логин и пароль")
    def _authenticate(self, email: str, password: str) -> str:
        """Авторизация через email и пароль для получения API ключа
        Согласно документации: POST /api-v2/auth/keys
        """
        # Получаем companyId из настроек или пробуем без него
        auth_endpoint = "/auth/keys"
        login_data = {
            "login": email,
            "password": password
        }

        # Если есть companyId в окружении, добавляем его
        company_id = os.getenv("YOUGILE_COMPANY_ID")
        if company_id:
            login_data["companyId"] = company_id

        try:
            url = f"{self.base_url}{auth_endpoint}"
            response = requests.post(
                url,
                json=login_data,
                headers={"Content-Type": "application/json"},
                timeout=settings.API_TIMEOUT
            )

            if response.status_code == 201:
                try:
                    data = response.json()
                    api_key = data.get("key")
                    if api_key:
                        return api_key
                except (ValueError, AttributeError):
                    pass

            error_msg = self.get_error_message(response)
            raise ValueError(
                f"Failed to get API key: {response.status_code}. "
                f"Error: {error_msg}"
            )
        except requests.exceptions.RequestException as e:
            raise ValueError(
                f"Failed to authenticate with email {email}: {e}"
            )

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None
    ) -> requests.Response:
        """Выполнить HTTP запрос"""
        url = f"{self.base_url}{endpoint}"

        # Отладочная информация
        print(f"\n🔍 DEBUG: {method.upper()} {url}")
        print(f"📋 Headers: {dict(self.session.headers)}")
        print(f"🍪 Cookies: {dict(self.session.cookies)}")
        if data:
            print(f"📦 Data: {json.dumps(data, ensure_ascii=False)}")

        # Прикрепляем информацию о запросе к Allure
        try:
            allure.attach(
                f"{method.upper()} {url}",
                name="Request URL",
                attachment_type=allure.attachment_type.TEXT
            )
            if data:
                allure.attach(
                    json.dumps(data, indent=2, ensure_ascii=False),
                    name="Request Body",
                    attachment_type=allure.attachment_type.JSON
                )
        except Exception:
            pass  # Если Allure недоступен, продолжаем выполнение

        try:
            if method.upper() == "GET":
                response = self.session.get(url)
            elif method.upper() == "POST":
                response = self.session.post(url, json=data)
            elif method.upper() == "PUT":
                response = self.session.put(url, json=data)
            elif method.upper() == "DELETE":
                response = self.session.delete(url)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            # Отладочная информация об ответе
            print(f"✅ Response Status: {response.status_code}")
            print(f"📥 Response: {response.text[:500]}")  # первые 500 символов

            # Прикрепляем информацию об ответе к Allure
            try:
                allure.attach(
                    str(response.status_code),
                    name="Response Status Code",
                    attachment_type=allure.attachment_type.TEXT
                )
                if response.text:
                    try:
                        # Попытка форматировать JSON
                        response_json = response.json()
                        allure.attach(
                            json.dumps(
                                response_json,
                                indent=2,
                                ensure_ascii=False
                            ),
                            name="Response Body",
                            attachment_type=allure.attachment_type.JSON
                        )
                    except (ValueError, AttributeError):
                        # Если не JSON, прикрепляем как текст
                        allure.attach(
                            response.text[:1000],  # Ограничиваем размер
                            name="Response Body",
                            attachment_type=allure.attachment_type.TEXT
                        )
            except Exception:
                pass  # Если Allure недоступен, продолжаем выполнение

            return response

        except requests.exceptions.RequestException as e:
            error_msg = f"API request failed: {e}"
            try:
                allure.attach(
                    error_msg,
                    name="Request Error",
                    attachment_type=allure.attachment_type.TEXT
                )
            except Exception:
                pass
            raise Exception(error_msg)

    def _validate_project_data(self, project_data: Dict[str, Any]) -> None:
        """Валидация данных проекта"""
        if not isinstance(project_data, dict):
            raise ValueError("Project data must be a dictionary")

    def _validate_project_id(self, project_id: str) -> None:
        """Валидация ID проекта"""
        if not project_id or not isinstance(project_id, str):
            raise ValueError("Project ID must be a non-empty string")

    @allure.step("Проверить успешность ответа")
    def is_successful_response(
        self,
        response: requests.Response,
        expected_codes: List[int]
    ) -> bool:
        """Проверить успешность ответа"""
        return response.status_code in expected_codes

    @allure.step("Получить сообщение об ошибке")
    def get_error_message(self, response: requests.Response) -> str:
        """Получить сообщение об ошибке
        Согласно документации: ответ содержит result: "error"
        и поле error с описанием
        """
        try:
            response_data = response.json()
            # Согласно документации, ошибка в поле "error"
            if "error" in response_data:
                return response_data.get("error", "Unknown error")
            # Альтернативные форматы
            return (
                response_data.get("message") or
                response_data.get("error") or
                f"HTTP {response.status_code}"
            )
        except Exception:
            return f"HTTP {response.status_code}: {response.text}"

    @allure.step("Создать проект: {project_data}")
    def create_project(
        self, project_data: Dict[str, Any]
    ) -> requests.Response:
        """Создать проект"""
        self._validate_project_data(project_data)
        # Endpoint для создания проекта согласно API v2
        return self._make_request("POST", "/projects", project_data)

    @allure.step("Получить проект по ID: {project_id}")
    def get_project(self, project_id: str) -> requests.Response:
        """Получить проект по ID"""
        self._validate_project_id(project_id)
        # Endpoint для получения проекта согласно API v2
        return self._make_request("GET", f"/projects/{project_id}")

    @allure.step("Обновить проект {project_id}")
    def update_project(
        self,
        project_id: str,
        project_data: Dict[str, Any]
    ) -> requests.Response:
        """Обновить проект"""
        self._validate_project_id(project_id)
        self._validate_project_data(project_data)
        # Согласно документации: /api-v1/{resource}
        return self._make_request(
            "PUT", f"/projects/{project_id}", project_data
        )

    @allure.step("Удалить проект: {project_id}")
    def delete_project(self, project_id: str) -> requests.Response:
        """Удалить проект"""
        self._validate_project_id(project_id)
        # Согласно документации: /api-v1/{resource}
        return self._make_request("DELETE", f"/projects/{project_id}")

    @allure.step("Получить все проекты")
    def get_all_projects(self) -> requests.Response:
        """Получить все проекты"""
        # Согласно документации: /api-v1/{resource}
        return self._make_request("GET", "/projects")

    @allure.step("Создать проект и получить ID")
    def create_project_and_get_id(self, project_data: Dict[str, Any]) -> str:
        """Создать проект и получить ID"""
        response = self.create_project(project_data)
        if not self.is_successful_response(response, [201]):
            error_msg = self.get_error_message(response)
            raise Exception(f"Failed to create project: {error_msg}")
        return response.json()["id"]

    @allure.step("Проверить существование проекта: {project_id}")
    def project_exists(self, project_id: str) -> bool:
        """Проверить существование проекта"""
        try:
            response = self.get_project(project_id)
            return self.is_successful_response(response, [200])
        except Exception:
            return False

    @allure.step("Ожидать удаления проекта: {project_id}")
    def wait_for_project_deletion(
        self,
        project_id: str,
        max_attempts: int = 3
    ) -> bool:
        """Ожидать удаления проекта"""
        import time

        for _ in range(max_attempts):
            if not self.project_exists(project_id):
                return True
            time.sleep(1)

        return False
