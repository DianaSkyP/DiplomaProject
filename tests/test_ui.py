"""
UI тесты для YouGile с использованием Selenium и Page Object Model
"""

import allure
import pytest
import uuid


@allure.feature("YouGile UI Tests")
class TestYougileUI:

    @pytest.fixture
    def setup_pages(self, authenticated_driver):
        from pages.board_page import BoardPage

        self.driver = authenticated_driver
        self.board_page = BoardPage(self.driver)

    @pytest.fixture(scope="function")
    def create_test_project(self, api_client):
        project_id = None
        try:
            with allure.step("Создать тестовый проект через API"):
                import uuid
                project_title = f"Test Project for UI {uuid.uuid4().hex[:8]}"
                project_data = {"title": project_title}
                response = api_client.create_project(project_data)

                if not api_client.is_successful_response(response, [201]):
                    status = response.status_code
                    resp_text = response.text
                    error_msg = (
                        f"Не удалось создать тестовый проект. "
                        f"Status: {status}, Response: {resp_text}"
                    )
                    print(error_msg)
                    pytest.skip(error_msg)

                project_id = response.json().get("id")
                allure.attach(
                    str(project_id), "Project ID", allure.attachment_type.TEXT
                )
                yield project_id
        finally:
            if project_id:
                with allure.step("Удалить тестовый проект"):
                    try:
                        api_client.delete_project(project_id)
                    except Exception as e:
                        print(f"Ошибка при удалении проекта: {e}")

    @pytest.fixture(scope="function")
    def create_test_board(self, api_client):
        project_id = None
        board_id = None
        try:
            with allure.step("Создать тестовый проект для доски через API"):
                import uuid
                project_title = (
                    f"Test Project for Board {uuid.uuid4().hex[:8]}"
                )
                project_data = {"title": project_title}
                response = api_client.create_project(project_data)

                if not api_client.is_successful_response(response, [201]):
                    status = response.status_code
                    resp_text = response.text
                    error_msg = (
                        f"Не удалось создать проект для доски. "
                        f"Status: {status}, Response: {resp_text}"
                    )
                    print(error_msg)
                    pytest.skip(error_msg)

                project_id = response.json().get("id")
                allure.attach(
                    str(project_id), "Project ID", allure.attachment_type.TEXT
                )

            with allure.step("Создать тестовую доску в проекте через API"):
                board_data = {
                    "title": f"Test Board {uuid.uuid4().hex[:8]}",
                    "projectId": project_id
                }
                response = api_client.create_board(board_data)

                if not api_client.is_successful_response(response, [201]):
                    status = response.status_code
                    resp_text = response.text
                    error_msg = (
                        f"Не удалось создать доску. "
                        f"Status: {status}, Response: {resp_text}"
                    )
                    print(error_msg)
                    pytest.skip(error_msg)

                board_id = response.json().get("id")
                allure.attach(
                    str(board_id), "Board ID", allure.attachment_type.TEXT
                )
                yield board_id
        finally:
            if board_id:
                with allure.step("Удалить тестовую доску"):
                    try:
                        api_client.delete_board(board_id)
                    except Exception as e:
                        print(f"Ошибка при удалении доски: {e}")

            if project_id:
                with allure.step("Удалить тестовый проект"):
                    try:
                        api_client.delete_project(project_id)
                    except Exception as e:
                        print(f"Ошибка при удалении проекта: {e}")

    @allure.story("Работа с карточками")
    @allure.title("Создание карточки с валидными данными")
    @allure.description(
        "Проверка создания карточки с корректными данными через API"
    )
    def test_create_card_positive(
        self, setup_pages, create_test_project, api_client
    ):
        project_id = create_test_project
        card_title = f"Test Card {uuid.uuid4().hex[:8]}"
        card_description = "Test card description"

        with allure.step(f"Создать карточку через API: {card_title}"):
            response = api_client.create_task(
                title=card_title,
                description=card_description,
                project_id=project_id
            )
            assert api_client.is_successful_response(response, [201]), (
                f"Не удалось создать карточку через API: "
                f"{response.status_code}"
            )
            task_id = response.json().get("id")
            allure.attach(
                str(task_id), "Task ID", allure.attachment_type.TEXT
            )

        with allure.step("Проверить что карточка создалась через API GET"):
            response = api_client.get_task(task_id)
            assert api_client.is_successful_response(response, [200]), (
                f"Не удалось получить карточку: {response.status_code}"
            )
            task_data = response.json()
            assert task_data.get("title") == card_title, (
                "Название карточки не совпадает"
            )

    @allure.story("Работа с карточками")
    @allure.title("Создание карточки с пустым названием")
    @allure.description(
        "Проверка ошибки при создании карточки с пустым названием через API"
    )
    def test_create_card_empty_title(
        self, setup_pages, create_test_project, api_client
    ):
        project_id = create_test_project

        with allure.step(
            "Попытаться создать карточку с пустым названием через API"
        ):
            response = api_client.create_task(
                title="",
                description="Test description",
                project_id=project_id
            )
            assert response.status_code in [400, 422], (
                f"API должен вернуть ошибку для пустого названия, "
                f"получили: {response.status_code}"
            )

    @allure.story("Работа с карточками")
    @allure.title("Редактирование карточки")
    @allure.description("Проверка редактирования карточки через API")
    def test_edit_card(self, setup_pages, create_test_project, api_client):
        project_id = create_test_project
        original_title = f"Original Card {uuid.uuid4().hex[:8]}"
        new_title = f"Updated Card {uuid.uuid4().hex[:8]}"

        with allure.step(f"Создать карточку через API: {original_title}"):
            response = api_client.create_task(
                title=original_title,
                description="Original description",
                project_id=project_id
            )
            assert api_client.is_successful_response(response, [201])
            task_id = response.json().get("id")

        with allure.step(f"Обновить карточку через API на: {new_title}"):
            response = api_client.update_task(
                task_id=task_id,
                title=new_title,
                description="Updated description"
            )
            assert api_client.is_successful_response(response, [200]), (
                f"Не удалось обновить карточку: {response.status_code}"
            )

        with allure.step("Проверить изменения через API GET"):
            response = api_client.get_task(task_id)
            assert api_client.is_successful_response(response, [200])
            task_data = response.json()
            assert task_data.get("title") == new_title, (
                f"Название не обновилось: {task_data.get('title')}"
            )
            assert task_data.get("description") == "Updated description", (
                "Описание не обновилось"
            )

    @allure.story("Работа с карточками")
    @allure.title("Удаление карточки")
    @allure.description("Проверка удаления карточки через API")
    def test_delete_card(self, setup_pages, create_test_project, api_client):
        project_id = create_test_project
        card_title = f"Card to Delete {uuid.uuid4().hex[:8]}"

        with allure.step(f"Создать карточку через API: {card_title}"):
            response = api_client.create_task(
                title=card_title,
                description="Will be deleted",
                project_id=project_id
            )
            assert api_client.is_successful_response(response, [201])
            task_id = response.json().get("id")

        with allure.step("Удалить карточку через API"):
            response = api_client.delete_task(task_id)
            assert api_client.is_successful_response(response, [200]), (
                f"Не удалось удалить карточку: {response.status_code}"
            )

        with allure.step("Проверить что карточка удалена через API GET"):
            response = api_client.get_task(task_id)
            if api_client.is_successful_response(response, [200]):
                task_data = response.json()
                assert task_data.get("deleted") is True, (
                    "Карточка не помечена как удаленная"
                )

    @allure.story("Авторизация")
    @allure.title("Успешная авторизация с валидными данными")
    @allure.description(
        "Проверка успешной авторизации через UI с валидными email и паролем"
    )
    def test_successful_login(self, driver):
        from pages.login_page import LoginPage
        from config.settings import settings
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.common.by import By

        if not settings.TEST_EMAIL or not settings.TEST_PASSWORD:
            pytest.skip(
                "TEST_EMAIL and TEST_PASSWORD are required for login test"
            )

        login_page = LoginPage(driver)

        with allure.step("Открыть страницу авторизации"):
            login_page.open_login_page()
            wait = WebDriverWait(driver, 5)
            wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[type='email']")
                )
            )

        with allure.step(f"Ввести валидный email: {settings.TEST_EMAIL}"):
            success = login_page.enter_email(settings.TEST_EMAIL)
            assert success, "Не удалось ввести email"
            allure.attach(
                f"Email введен: {settings.TEST_EMAIL}",
                "Ввод данных",
                allure.attachment_type.TEXT
            )

        with allure.step("Ввести валидный пароль"):
            success = login_page.enter_password(settings.TEST_PASSWORD)
            assert success, "Не удалось ввести пароль"
            allure.attach(
                "Пароль введен",
                "Ввод данных",
                allure.attachment_type.TEXT
            )

        with allure.step("Нажать кнопку входа"):
            success = login_page.click_login_button()
            assert success, "Не удалось нажать кнопку входа"
            wait = WebDriverWait(driver, 10)
            wait.until(
                lambda d: login_page.is_login_successful() or
                ("login" not in d.current_url.lower())
            )

        with allure.step("Проверить успешную авторизацию"):
            current_url = driver.current_url
            allure.attach(
                f"Текущий URL после авторизации: {current_url}",
                "Результат авторизации",
                allure.attachment_type.TEXT
            )

            is_successful = login_page.is_login_successful()
            url_check = "login" not in current_url.lower()

            assert is_successful or url_check, (
                f"Авторизация не прошла успешно. URL: {current_url}"
            )

            assert not login_page.is_error_message_present(), (
                "Появилось сообщение об ошибке при авторизации"
            )

            allure.attach(
                f"Авторизация успешна! Пользователь: {settings.TEST_EMAIL}",
                "Результат",
                allure.attachment_type.TEXT
            )
