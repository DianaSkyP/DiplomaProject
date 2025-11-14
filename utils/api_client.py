"""
API клиент для YouGile
"""
import json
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

        self.headers = {
            "Content-Type": "application/json"
        }

        if "/api-v1" in self.base_url or "/data/api-v1" in self.base_url:
            self.headers["Authorization"] = (
                f"YOUGILE-KEY {self.token}"
            )
        elif "/api-v2" in self.base_url:
            self.headers["Authorization"] = f"Bearer {self.token}"
        else:
            self.headers["Authorization"] = f"Bearer {self.token}"

        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.session.timeout = settings.API_TIMEOUT

        self.session.cookies.set(
            "user_key",
            self.token,
            domain=".ru.yougile.com"
        )

        if "/data" in self.base_url or "/api-v2" in self.base_url:
            self._initialize_session()

    @allure.step("Инициализация сессии")
    def _initialize_session(self) -> None:
        """Инициализировать сессию через /data/init"""
        try:
            init_url = settings.DATA_INIT_URL
            response = self.session.get(init_url, timeout=settings.API_TIMEOUT)
            if response.status_code == 200:
                pass
        except Exception:
            pass

    @allure.step("Авторизация через логин и пароль")
    def _authenticate(self, email: str, password: str) -> str:
        """Авторизация через email и пароль для получения API ключа"""
        auth_endpoint = "/auth/keys"
        login_data = {
            "login": email,
            "password": password
        }

        company_id = settings.COMPANY_ID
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

        print(f"\nDEBUG: {method.upper()} {url}")
        print(f"Headers: {dict(self.session.headers)}")
        print(f"Cookies: {dict(self.session.cookies)}")
        if data:
            print(f"Data: {json.dumps(data, ensure_ascii=False)}")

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
            pass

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

            print(f"Response Status: {response.status_code}")
            print(f"Response: {response.text[:500]}")

            try:
                allure.attach(
                    str(response.status_code),
                    name="Response Status Code",
                    attachment_type=allure.attachment_type.TEXT
                )
                if response.text:
                    try:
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
                        allure.attach(
                            response.text[:1000],
                            name="Response Body",
                            attachment_type=allure.attachment_type.TEXT
                        )
            except Exception:
                pass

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
        """Получить сообщение об ошибке"""
        try:
            response_data = response.json()
            if "error" in response_data:
                return response_data.get("error", "Unknown error")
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
        return self._make_request("POST", "/projects", project_data)

    @allure.step("Получить проект по ID: {project_id}")
    def get_project(self, project_id: str) -> requests.Response:
        """Получить проект по ID"""
        self._validate_project_id(project_id)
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
        return self._make_request(
            "PUT", f"/projects/{project_id}", project_data
        )

    @allure.step("Удалить проект: {project_id}")
    def delete_project(self, project_id: str) -> requests.Response:
        """Удалить проект (пометить как удаленный)"""
        self._validate_project_id(project_id)
        return self._make_request(
            "PUT", f"/projects/{project_id}", {"deleted": True}
        )

    @allure.step("Получить все проекты")
    def get_all_projects(self) -> requests.Response:
        """Получить все проекты"""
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
        max_attempts: int = 3,
        initial_delay: float = 0.2
    ) -> bool:
        """Ожидать удаления проекта с экспоненциальной задержкой

        Проверяет существование проекта без задержки на первой попытке,
        затем использует экспоненциальную задержку между попытками.
        """
        import time

        for attempt in range(max_attempts):
            if not self.project_exists(project_id):
                return True

            if attempt < max_attempts - 1:
                delay = initial_delay * (2 ** attempt)
                time.sleep(min(delay, 1.0))

        return False

    @allure.step("Создать карточку: {title}")
    def create_task(
        self,
        title: str,
        description: str = "",
        column_id: str = None,
        project_id: str = None,  # Параметр для совместимости
        board_id: str = None  # Новый параметр для досок
    ) -> requests.Response:
        """Создать карточку (task) в проекте или на доске

        Args:
            title: Название карточки
            description: Описание карточки
            column_id: ID колонки (опционально)
            project_id: ID проекта (для совместимости, не используется)
            board_id: ID доски (для досок)

        Returns:
            Response с созданной карточкой
        """
        task_data = {"title": title}

        if description:
            task_data["description"] = description

        if column_id:
            task_data["columnId"] = column_id

        if board_id and not column_id:
            task_data["boardId"] = board_id

        return self._make_request("POST", "/tasks", task_data)

    @allure.step("Получить карточку: {task_id}")
    def get_task(self, task_id: str) -> requests.Response:
        """Получить информацию о карточке"""
        return self._make_request("GET", f"/tasks/{task_id}")

    @allure.step("Обновить карточку: {task_id}")
    def update_task(
        self,
        task_id: str,
        title: str = None,
        description: str = None,
        column_id: str = None
    ) -> requests.Response:
        """Обновить карточку"""
        task_data = {}

        if title is not None:
            task_data["title"] = title

        if description is not None:
            task_data["description"] = description

        if column_id is not None:
            task_data["columnId"] = column_id

        return self._make_request("PUT", f"/tasks/{task_id}", task_data)

    @allure.step("Удалить карточку: {task_id}")
    def delete_task(self, task_id: str) -> requests.Response:
        """Удалить карточку (пометить как удаленную)"""
        return self._make_request(
            "PUT", f"/tasks/{task_id}", {"deleted": True}
        )

    @allure.step("Получить все карточки проекта: {project_id}")
    def get_project_tasks(self, project_id: str) -> requests.Response:
        """Получить все карточки проекта"""
        return self._make_request(
            "GET", f"/tasks?stickerId={project_id}"
        )

    @allure.step("Получить колонки проекта: {project_id}")
    def get_project_columns(self, project_id: str) -> requests.Response:
        """Получить колонки (columns) проекта"""
        return self._make_request("GET", f"/columns?boardId={project_id}")

    @allure.step("Создать доску: {board_data}")
    def create_board(self, board_data: Dict[str, Any]) -> requests.Response:
        """Создать доску (board)

        Args:
            board_data: Данные доски, например {"title": "Название доски"}

        Returns:
            Response с созданной доской
        """
        if not isinstance(board_data, dict):
            raise ValueError("Board data must be a dictionary")
        return self._make_request("POST", "/boards", board_data)

    @allure.step("Получить доску по ID: {board_id}")
    def get_board(self, board_id: str) -> requests.Response:
        """Получить доску по ID

        Args:
            board_id: ID доски

        Returns:
            Response с данными доски
        """
        if not board_id or not isinstance(board_id, str):
            raise ValueError("Board ID must be a non-empty string")
        return self._make_request("GET", f"/boards/{board_id}")

    @allure.step("Обновить доску {board_id}")
    def update_board(
        self, board_id: str, board_data: Dict[str, Any]
    ) -> requests.Response:
        """Обновить доску

        Args:
            board_id: ID доски
            board_data: Новые данные доски

        Returns:
            Response с обновленной доской
        """
        if not board_id or not isinstance(board_id, str):
            raise ValueError("Board ID must be a non-empty string")
        if not isinstance(board_data, dict):
            raise ValueError("Board data must be a dictionary")
        return self._make_request(
            "PUT", f"/boards/{board_id}", board_data
        )

    @allure.step("Удалить доску: {board_id}")
    def delete_board(self, board_id: str) -> requests.Response:
        """Удалить доску (пометить как удаленную)

        Args:
            board_id: ID доски

        Returns:
            Response с результатом удаления
        """
        if not board_id or not isinstance(board_id, str):
            raise ValueError("Board ID must be a non-empty string")
        return self._make_request(
            "PUT", f"/boards/{board_id}", {"deleted": True}
        )

    @allure.step("Получить колонки доски: {board_id}")
    def get_board_columns(self, board_id: str) -> requests.Response:
        """Получить колонки (columns) доски

        Args:
            board_id: ID доски

        Returns:
            Response со списком колонок доски
        """
        if not board_id or not isinstance(board_id, str):
            raise ValueError("Board ID must be a non-empty string")
        return self._make_request(
            "GET", f"/columns?boardId={board_id}"
        )

    @allure.step("Создать доску и получить её ID")
    def create_board_and_get_id(self, board_data: Dict[str, Any]) -> str:
        """Создать доску и вернуть её ID

        Args:
            board_data: Данные доски

        Returns:
            ID созданной доски

        Raises:
            Exception: Если не удалось создать доску или получить ID
        """
        response = self.create_board(board_data)
        if not self.is_successful_response(response, [201]):
            raise Exception(
                f"Failed to create board: "
                f"{self.get_error_message(response)}"
            )

        board_id = response.json().get("id")
        if not board_id:
            raise Exception("Board ID not found in response")

        return board_id
