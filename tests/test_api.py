"""
API тесты для YouGile
"""
import pytest
import allure
import uuid
from typing import Dict, Any
from utils.api_client import YougileAPIClient


@allure.feature("API тесты YouGile")
class TestYougileAPI:
    """Класс с API тестами для YouGile"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Настройка перед каждым тестом"""
        self.api_client = YougileAPIClient()

    @pytest.fixture
    def test_project_data(self) -> Dict[str, Any]:
        """Тестовые данные для проекта"""
        unique_name = f"Test Project {uuid.uuid4().hex[:8]}"
        return {
            "title": unique_name
        }

    @pytest.fixture
    def created_project(self, test_project_data):
        """Создать проект для тестирования
        и автоматически удалить после теста
        """
        project_id = None
        try:
            with allure.step("Создать тестовый проект"):
                response = self.api_client.create_project(test_project_data)

                assert self.api_client.is_successful_response(
                    response, [201]
                ), (
                    f"Failed to create project: {response.status_code}. "
                    f"Error: {self.api_client.get_error_message(response)}"
                )

                project_data = response.json()
                project_id = project_data.get("id")

                assert project_id, "Project ID is missing in response"
                assert isinstance(
                    project_id, str
                ), "Project ID should be a string"
                assert project_id.strip(), (
                    "Project ID should not be empty"
                )

                # Получаем полную информацию о проекте через GET
                with allure.step("Получить полную информацию о проекте"):
                    get_response = (
                        self.api_client.get_project(project_id)
                    )
                    assert self.api_client.is_successful_response(
                        get_response, [200]
                    ), "Failed to get created project"
                    full_project_data = get_response.json()

                yield {
                    "id": project_id,
                    "data": full_project_data,
                    "original_request": test_project_data
                }
        finally:
            if project_id:
                with allure.step("Удалить тестовый проект"):
                    cleanup_response = (
                        self.api_client.delete_project(project_id)
                    )
                    valid_codes = [200, 204, 404]
                    if cleanup_response.status_code not in valid_codes:
                        allure.attach(
                            f"Failed to cleanup project {project_id}: "
                            f"{cleanup_response.status_code}",
                            name="Cleanup Warning",
                            attachment_type=allure.attachment_type.TEXT
                        )

    @allure.story("Управление проектами")
    @allure.title("Создание проекта с валидными данными")
    @allure.description(
        "Проверка создания проекта с корректными данными"
    )
    def test_create_project_positive(self, test_project_data):
        """Тест создания проекта с валидными данными"""
        project_id = None
        try:
            with allure.step("Создать проект"):
                response = (
                    self.api_client.create_project(test_project_data)
                )

                # Прикрепляем ответ к отчету
                allure.attach(
                    str(response.status_code),
                    name="Response Status Code",
                    attachment_type=allure.attachment_type.TEXT
                )

            with allure.step("Проверить успешность создания"):
                expected_code = 201
                actual_code = response.status_code
                error_msg = (
                    self.api_client.get_error_message(response)
                )

                assert self.api_client.is_successful_response(
                    response, [expected_code]
                ), (
                    f"Expected {expected_code}, got {actual_code}. "
                    f"Error: {error_msg}"
                )

            with allure.step("Проверить структуру ответа"):
                response_data = response.json()

                # Проверка наличия ID
                assert "id" in response_data, (
                    "Response should contain project ID"
                )
                project_id = response_data["id"]
                assert isinstance(
                    project_id, str
                ), "Project ID should be a string"
                assert project_id.strip(), (
                    "Project ID should not be empty"
                )

                # При создании API возвращает только ID
                # Для проверки title нужно получить проект
                if "title" in response_data:
                    assert response_data["title"] == (
                        test_project_data["title"]
                    ), (
                        f"Expected title '{test_project_data['title']}', "
                        f"got '{response_data.get('title')}'"
                    )
                    assert isinstance(
                        response_data["title"], str
                    ), "Title should be a string"
                else:
                    # Если title нет в ответе создания, проверяем через GET
                    with allure.step("Проверить title через GET запрос"):
                        get_response = (
                            self.api_client.get_project(project_id)
                        )
                        assert self.api_client.is_successful_response(
                            get_response, [200]
                        ), "Failed to get created project"
                        get_data = get_response.json()
                        assert "title" in get_data, (
                            "Project should have title"
                        )
                        assert get_data["title"] == (
                            test_project_data["title"]
                        ), (
                            f"Expected title '{test_project_data['title']}', "
                            f"got '{get_data.get('title')}'"
                        )

        finally:
            if project_id:
                with allure.step("Очистить созданный проект"):
                    cleanup_response = (
                        self.api_client.delete_project(project_id)
                    )
                    valid_codes = [200, 204, 404]
                    assert cleanup_response.status_code in valid_codes, (
                        f"Failed to delete project: "
                        f"{cleanup_response.status_code}"
                    )

    @allure.story("Управление проектами")
    @allure.title("Получение проекта по ID")
    @allure.description(
        "Проверка получения существующего проекта по ID"
    )
    def test_get_project_positive(self, created_project):
        """Тест получения проекта по ID"""
        project_id = created_project["id"]
        original_title = created_project["original_request"]["title"]

        with allure.step("Получить проект по ID"):
            response = self.api_client.get_project(project_id)

        with allure.step("Проверить успешность получения"):
            expected_code = 200
            actual_code = response.status_code
            error_msg = self.api_client.get_error_message(response)

            assert self.api_client.is_successful_response(
                response, [expected_code]
            ), (
                f"Expected {expected_code}, got {actual_code}. "
                f"Error: {error_msg}"
            )

        with allure.step("Проверить корректность данных"):
            response_data = response.json()

            # Проверка ID
            assert response_data["id"] == project_id, (
                f"Project ID mismatch. Expected: {project_id}, "
                f"Got: {response_data.get('id')}"
            )

            # Проверка title
            assert "title" in response_data, (
                "Response should contain project title"
            )
            assert response_data["title"] == original_title, (
                f"Project title mismatch. Expected: {original_title}, "
                f"Got: {response_data.get('title')}"
            )

            # Проверка типа данных
            assert isinstance(
                response_data["id"], str
            ), "ID should be a string"
            assert isinstance(
                response_data["title"], str
            ), "Title should be a string"

    @allure.story("Управление проектами")
    @allure.title("Обновление проекта")
    @allure.description(
        "Проверка обновления существующего проекта"
    )
    def test_update_project_positive(self, created_project):
        """Тест обновления проекта"""
        project_id = created_project["id"]
        original_title = created_project["data"]["title"]
        updated_data = {
            "title": f"Updated Test Project {uuid.uuid4().hex[:8]}"
        }

        with allure.step("Получить исходное состояние проекта"):
            original_response = self.api_client.get_project(project_id)
            assert self.api_client.is_successful_response(
                original_response, [200]
            )

        with allure.step("Обновить проект"):
            response = self.api_client.update_project(
                project_id, updated_data
            )

        with allure.step("Проверить успешность обновления"):
            expected_code = 200
            actual_code = response.status_code
            error_msg = self.api_client.get_error_message(response)

            assert self.api_client.is_successful_response(
                response, [expected_code]
            ), (
                f"Expected {expected_code}, got {actual_code}. "
                f"Error: {error_msg}"
            )

        with allure.step("Проверить корректность обновления"):
            response_data = response.json()

            # Проверка ID - должен остаться тем же
            assert response_data["id"] == project_id, (
                f"Project ID should not change. "
                f"Expected: {project_id}, "
                f"Got: {response_data.get('id')}"
            )

            # При обновлении API возвращает только ID
            # Проверяем title через GET запрос
            if "title" not in response_data:
                with allure.step(
                    "Получить обновленный проект для проверки"
                ):
                    verification_response = (
                        self.api_client.get_project(project_id)
                    )
                    assert self.api_client.is_successful_response(
                        verification_response, [200]
                    )
                    response_data = verification_response.json()

            # Проверка обновленного title
            assert "title" in response_data, (
                "Response should contain project title"
            )
            assert response_data["title"] == updated_data["title"], (
                f"Title was not updated. "
                f"Expected: {updated_data['title']}, "
                f"Got: {response_data.get('title')}"
            )

            # Проверка что title действительно изменился
            assert response_data["title"] != original_title, (
                f"Title should be different from original. "
                f"Original: {original_title}, "
                f"Updated: {response_data.get('title')}"
            )


    @allure.story("Управление проектами")
    @allure.title("Создание проекта с пустыми данными")
    @allure.description(
        "Проверка ошибки при создании проекта с пустыми данными"
    )
    def test_create_project_negative_empty_data(self):
        """Тест создания проекта с пустыми данными"""
        invalid_data = {}

        with allure.step(
            "Попытаться создать проект с пустыми данными"
        ):
            response = self.api_client.create_project(invalid_data)

            # Прикрепляем запрос и ответ для отладки
            allure.attach(
                str(invalid_data),
                name="Request Data",
                attachment_type=allure.attachment_type.JSON
            )
            allure.attach(
                str(response.status_code),
                name="Response Status Code",
                attachment_type=allure.attachment_type.TEXT
            )

        with allure.step("Проверить ошибку валидации"):
            expected_codes = [400, 422]
            actual_code = response.status_code
            error_msg = self.api_client.get_error_message(response)

            assert self.api_client.is_successful_response(
                response, expected_codes
            ), (
                f"Expected status code {expected_codes} for empty data, "
                f"got {actual_code}. Error: {error_msg}"
            )

            # Проверка что ответ не содержит ID проекта
            try:
                response_data = response.json()
                assert "id" not in response_data, (
                    "Project should not be created with empty data. "
                    f"Got project ID: {response_data.get('id')}"
                )
            except (ValueError, KeyError):
                # Если ответ не JSON или пустой - это нормально
                pass

    @allure.story("Управление проектами")
    @allure.title("Получение несуществующего проекта")
    @allure.description(
        "Проверка ошибки при получении несуществующего проекта"
    )
    def test_get_project_negative_nonexistent_id(self):
        """Тест получения несуществующего проекта"""
        # Используем валидный формат UUID, но несуществующий ID
        nonexistent_id = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"

        with allure.step(
            "Попытаться получить несуществующий проект"
        ):
            response = self.api_client.get_project(nonexistent_id)

            # Прикрепляем ID для отладки
            allure.attach(
                nonexistent_id,
                name="Requested Project ID",
                attachment_type=allure.attachment_type.TEXT
            )

        with allure.step("Проверить ошибку 404"):
            expected_code = 404
            actual_code = response.status_code
            error_msg = self.api_client.get_error_message(response)

            assert self.api_client.is_successful_response(
                response, [expected_code]
            ), (
                f"Expected {expected_code} (Not Found) "
                f"for nonexistent project, "
                f"got {actual_code}. Error: {error_msg}"
            )

            # Проверка что ответ не содержит данные проекта
            try:
                response_data = response.json()
                # Если есть данные, проверяем что ID не совпадает
                if "id" in response_data:
                    assert response_data["id"] != nonexistent_id, (
                        "Should not return project data "
                        "for nonexistent ID"
                    )
            except (ValueError, KeyError):
                # Для 404 ошибки пустой JSON - это нормально
                pass
