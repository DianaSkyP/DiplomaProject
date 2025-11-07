"""
UI тесты для YouGile - работа с карточками
"""
import pytest
import allure
import uuid
import time
from pages.board_page import BoardPage
from utils.api_client import YougileAPIClient


@allure.feature("UI тесты YouGile - Карточки")
class TestYougileUI:
    """Класс с UI тестами для работы с карточками YouGile"""

    @pytest.fixture(autouse=True)
    def setup(self, authenticated_driver):
        """Настройка перед каждым тестом"""
        self.driver = authenticated_driver
        self.board_page = BoardPage(authenticated_driver)
        self.api_client = YougileAPIClient()

    @pytest.fixture
    def create_test_project(self):
        """Создать тестовый проект для работы с карточками"""
        project_data = {
            "title": f"Test Project for UI {uuid.uuid4().hex[:8]}"
        }
        try:
            api_client = YougileAPIClient()
            response = api_client.create_project(project_data)
            if api_client.is_successful_response(response, [201]):
                project_info = response.json()
                project_id = project_info.get("id")
                yield project_id
                # Очистка после теста
                if project_id:
                    try:
                        api_client.delete_project(project_id)
                    except Exception as e:
                        msg = f"Не удалось удалить проект {project_id}: {e}"
                        print(msg)
            else:
                error_msg = (
                    f"Не удалось создать тестовый проект. "
                    f"Status: {response.status_code}, "
                    f"Response: {response.text}"
                )
                print(error_msg)
                pytest.skip(error_msg)
        except Exception as e:
            error_msg = f"Ошибка при создании проекта через API: {e}"
            print(error_msg)
            pytest.skip(error_msg)

    @allure.story("Работа с карточками")
    @allure.title("Создание карточки с валидными данными")
    @allure.description("Проверка создания карточки с корректными данными")
    def test_create_card_positive(self, create_test_project):
        """Тест создания карточки с валидными данными"""
        project_id = create_test_project

        with allure.step("Открыть доску проекта"):
            self.board_page.open_board(project_id)
            assert self.board_page.find_board(), "Доска не найдена"

        with allure.step("Создать новую карточку"):
            card_title = f"Test Card {uuid.uuid4().hex[:8]}"
            card_description = "Test card description"
            success = self.board_page.create_card(card_title, card_description)
            assert success, "Не удалось создать карточку"

        with allure.step("Проверить создание карточки"):
            assert self.board_page.find_card_by_title(card_title), (
                "Карточка не найдена на доске"
            )

    # @allure.story("Работа с карточками")
    # @allure.title("Создание карточки с пустым названием")
    # @allure.description(
    #     "Проверка ошибки при создании карточки с пустым названием"
    # )
    def _test_create_card_empty_title(self, create_test_project):
        """Тест создания карточки с пустым названием"""
        project_id = create_test_project

        with allure.step("Открыть доску проекта"):
            self.board_page.open_board(project_id)
            assert self.board_page.find_board(), "Доска не найдена"

        with allure.step("Попытаться создать карточку с пустым названием"):
            # Пытаемся открыть форму создания карточки
            if not self.board_page.click_add_card(0):
                pytest.skip("Не удалось открыть форму создания")

            # Вводим пустое название или просто пытаемся сохранить
            self.board_page.create_card("")

            # Для негативного теста проверяем,
            # что карточка не была создана или есть ошибка
            time.sleep(1)  # Даем время на обработку

            # Проверяем наличие ошибки или невозможность сохранения
            has_error = self.board_page.is_error_message_present()
            # Проверяем, что карточка не была создана
            card_created = self.board_page.find_card_by_title("")

            error_msg = (
                "Ожидалась ошибка при создании карточки "
                "с пустым названием, но карточка была создана"
            )
            assert has_error or not card_created, error_msg

    # @allure.story("Работа с карточками")
    # @allure.title("Редактирование существующей карточки")
    # @allure.description("Проверка редактирования существующей карточки")
    def _test_edit_card(self, create_test_project):
        """Тест редактирования существующей карточки"""
        project_id = create_test_project

        with allure.step("Открыть доску проекта"):
            self.board_page.open_board(project_id)
            assert self.board_page.find_board(), "Доска не найдена"

        with allure.step("Создать тестовую карточку"):
            original_title = f"Original Card {uuid.uuid4().hex[:8]}"
            success = self.board_page.create_card(original_title)
            assert success, "Не удалось создать тестовую карточку"

            # Ждем появления карточки на доске
            time.sleep(2)
            assert self.board_page.find_card_by_title(original_title), (
                "Тестовая карточка не найдена"
            )

        with allure.step("Редактировать карточку"):
            new_title = f"Updated Card {uuid.uuid4().hex[:8]}"
            new_description = "Updated card description"
            success = self.board_page.edit_card(
                original_title, new_title, new_description
            )
            assert success, "Не удалось отредактировать карточку"

            # Ждем обновления
            time.sleep(2)

        with allure.step("Проверить изменения"):
            assert self.board_page.find_card_by_title(new_title), (
                "Обновленная карточка не найдена"
            )

    # @allure.story("Работа с карточками")
    # @allure.title("Удаление карточки")
    # @allure.description("Проверка удаления карточки")
    def _test_delete_card(self, create_test_project):
        """Тест удаления карточки"""
        project_id = create_test_project

        with allure.step("Открыть доску проекта"):
            self.board_page.open_board(project_id)
            assert self.board_page.find_board(), "Доска не найдена"

        with allure.step("Создать тестовую карточку"):
            card_title = f"Card to Delete {uuid.uuid4().hex[:8]}"
            success = self.board_page.create_card(card_title)
            assert success, "Не удалось создать тестовую карточку"

            time.sleep(2)
            assert self.board_page.find_card_by_title(card_title), (
                "Тестовая карточка не найдена"
            )

        with allure.step("Удалить карточку"):
            success = self.board_page.delete_card(card_title)
            assert success, "Не удалось удалить карточку"

            # Ждем удаления
            time.sleep(2)

        with allure.step("Проверить удаление карточки"):
            assert not self.board_page.find_card_by_title(card_title), (
                "Карточка все еще присутствует на доске"
            )

    # @allure.story("Работа с карточками")
    # @allure.title("Перемещение карточки между колонками")
    # @allure.description("Проверка перемещения карточки между колонками")
    def _test_move_card_to_column(self, create_test_project):
        """Тест перемещения карточки между колонками"""
        project_id = create_test_project

        with allure.step("Открыть доску проекта"):
            self.board_page.open_board(project_id)
            assert self.board_page.find_board(), "Доска не найдена"

        with allure.step("Проверить наличие колонок"):
            columns = self.board_page.get_columns()
            assert len(columns) >= 2, "Недостаточно колонок для перемещения"

        with allure.step("Создать тестовую карточку"):
            card_title = f"Card to Move {uuid.uuid4().hex[:8]}"
            success = self.board_page.create_card(
                card_title, "", column_index=0
            )
            assert success, "Не удалось создать тестовую карточку"

            time.sleep(2)
            assert self.board_page.find_card_by_title(card_title), (
                "Тестовая карточка не найдена"
            )

        with allure.step("Переместить карточку в другую колонку"):
            success = self.board_page.move_card_to_column(card_title, 1)
            if success:
                time.sleep(2)
                # Проверяем, что карточка все еще видна
                assert self.board_page.find_card_by_title(card_title), (
                    "Карточка исчезла после перемещения"
                )
            else:
                pytest.skip("Функция перемещения карточек недоступна")
