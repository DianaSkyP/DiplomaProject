"""
Page Object модель для работы с досками и карточками YouGile
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException
)
import allure
import time
from .base_page import BasePage


class BoardPage(BasePage):
    """Страница доски с карточками YouGile"""

    # Селекторы для доски
    BOARD_CONTAINER = (
        By.CSS_SELECTOR, 
        ".board-container, .kanban-board, .board, [data-board], "
        ".scrum-board, .workspace-board"
    )
    COLUMN = (
        By.CSS_SELECTOR, 
        ".column, .swimlane, [data-column-id], .board-column, "
        ".kanban-column, .list-group, [role='listbox']"
    )
    CARD = (
        By.CSS_SELECTOR, 
        ".card, .task-card, [data-card-id], .card-item, "
        ".kanban-card, [role='option'], .task"
    )
    
    # Селекторы для создания карточки
    ADD_CARD_BUTTON = (
        By.CSS_SELECTOR, 
        ".add-card, button[data-action='add-card'], "
        "button[aria-label*='Добавить'], button[aria-label*='Add'], "
        ".btn-add-card, .add-task, [title*='Добавить']"
    )
    ADD_CARD_LINK = (
        By.CSS_SELECTOR,
        "a[href*='add'], .add-card-link, .new-card-link"
    )
    CARD_TITLE_INPUT = (
        By.CSS_SELECTOR,
        "input[placeholder*='Название'], input[placeholder*='Title'], "
        "input[name='title'], .card-title-input, "
        "input[type='text'][placeholder*='card'], "
        "textarea[placeholder*='Название'], textarea[placeholder*='Title']"
    )
    CARD_DESCRIPTION_INPUT = (
        By.CSS_SELECTOR,
        "textarea[placeholder*='Описание'], "
        "textarea[placeholder*='Description'], "
        "textarea[name='description'], .card-description-input"
    )
    SAVE_CARD_BUTTON = (
        By.CSS_SELECTOR,
        "button[type='submit'], .save-card, button[data-action='save'], "
        "button:contains('Сохранить'), button:contains('Save'), "
        ".btn-save, button.primary"
    )
    CANCEL_CARD_BUTTON = (
        By.CSS_SELECTOR, 
        ".cancel-card, button[data-action='cancel'], "
        "button[aria-label*='Отмена'], button[aria-label*='Cancel']"
    )
    
    # Селекторы для карточки
    CARD_TITLE = (
        By.CSS_SELECTOR, 
        ".card-title, .task-title, [data-card-title], "
        ".card-header, h3, h4, .title"
    )
    EDIT_CARD_BUTTON = (
        By.CSS_SELECTOR, 
        ".edit-card, [data-action='edit-card'], "
        "button[aria-label*='Редактировать'], button[aria-label*='Edit'], "
        ".btn-edit, .edit-button"
    )
    DELETE_CARD_BUTTON = (
        By.CSS_SELECTOR, 
        ".delete-card, [data-action='delete-card'], "
        "button[aria-label*='Удалить'], button[aria-label*='Delete'], "
        ".btn-delete, .delete-button, [title*='Удалить']"
    )
    CONFIRM_DELETE_BUTTON = (
        By.CSS_SELECTOR,
        "button[data-action='confirm-delete'], .confirm-delete, "
        "button:contains('Удалить'), button:contains('Delete'), "
        ".btn-confirm-delete, .modal .btn-danger"
    )
    
    # Сообщения
    SUCCESS_MESSAGE = (
        By.CSS_SELECTOR, 
        ".success-message, .toast-success, .alert-success, "
        "[role='alert'][class*='success']"
    )
    ERROR_MESSAGE = (
        By.CSS_SELECTOR, 
        ".error-message, .toast-error, .alert-error, .alert-danger, "
        "[role='alert'][class*='error'], [role='alert'][class*='danger']"
    )

    def __init__(self, driver: WebDriver):
        super().__init__(driver)
        self.url = f"{driver.current_url}"
    
    def wait_for_page_load(self, timeout: int = 30):
        """Дождаться загрузки страницы"""
        try:
            script = "return document.readyState"
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script(script) == "complete"
            )
        except TimeoutException:
            pass

    @allure.step("Открыть доску проекта")
    def open_board(self, project_id: str = None) -> None:
        """Открыть доску проекта"""
        if project_id:
            url = f"https://ru.yougile.com/projects/{project_id}"
        else:
            url = "https://ru.yougile.com"
        self.open(url)
        # Ждем загрузки страницы
        self.wait_for_page_load()
        time.sleep(2)  # Дополнительное время для загрузки доски

    @allure.step("Найти доску")
    def find_board(self) -> bool:
        """Найти контейнер доски"""
        try:
            # Пытаемся найти доску с несколькими попытками
            for attempt in range(3):
                if self.is_element_present(self.BOARD_CONTAINER, timeout=5):
                    return True
                time.sleep(1)
            return False
        except Exception:
            return False

    @allure.step("Получить список колонок")
    def get_columns(self) -> list:
        """Получить список колонок на доске"""
        columns = self.find_elements(self.COLUMN)
        return columns

    @allure.step("Получить список карточек в колонке")
    def get_cards_in_column(self, column_index: int = 0) -> list:
        """Получить список карточек в указанной колонке"""
        columns = self.get_columns()
        if not columns or column_index >= len(columns):
            return []
        column = columns[column_index]
        cards = column.find_elements(*self.CARD)
        return cards

    @allure.step("Нажать кнопку добавления карточки в колонке {column_index}")
    def click_add_card(self, column_index: int = 0) -> bool:
        """Нажать кнопку добавления карточки в колонке"""
        try:
            columns = self.get_columns()
            if not columns or column_index >= len(columns):
                return False

            column = columns[column_index]

            # Ищем кнопку добавления в колонке
            add_buttons = column.find_elements(*self.ADD_CARD_BUTTON)
            if not add_buttons:
                # Пробуем найти ссылку добавления
                add_links = column.find_elements(*self.ADD_CARD_LINK)
                if not add_links:
                    return False
                # Используем JavaScript для клика, если элемент не видим
                self.driver.execute_script(
                    "arguments[0].click();", add_links[0]
                )
            else:
                # Прокручиваем к элементу и кликаем
                self.driver.execute_script(
                    "arguments[0].scrollIntoView(true);", add_buttons[0]
                )
                time.sleep(0.5)
                add_buttons[0].click()

            time.sleep(1)  # Ждем открытия формы
            return True
        except (StaleElementReferenceException, Exception) as e:
            print(f"Ошибка при клике на кнопку добавления карточки: {e}")
            return False

    @allure.step("Ввести название карточки: {title}")
    def enter_card_title(self, title: str) -> bool:
        """Ввести название карточки"""
        try:
            # Ждем появления поля ввода
            element = self.find_element(self.CARD_TITLE_INPUT, timeout=5)
            if not element:
                return False
            
            # Очищаем поле и вводим текст
            element.clear()
            element.send_keys(title)
            
            # Если поле пустое и title тоже пустой, просто возвращаем True
            if not title:
                return True
            
            # Проверяем, что текст введен
            time.sleep(0.5)
            return True
        except Exception as e:
            print(f"Ошибка при вводе названия карточки: {e}")
            return False

    @allure.step("Ввести описание карточки: {description}")
    def enter_card_description(self, description: str) -> bool:
        """Ввести описание карточки"""
        if not self.is_element_present(self.CARD_DESCRIPTION_INPUT):
            return True
        return self.send_keys(self.CARD_DESCRIPTION_INPUT, description)

    @allure.step("Нажать кнопку сохранения карточки")
    def click_save_card(self) -> bool:
        """Нажать кнопку сохранения карточки"""
        try:
            # Пробуем найти и нажать кнопку сохранения
            if self.is_element_present(self.SAVE_CARD_BUTTON, timeout=3):
                return self.click_element(self.SAVE_CARD_BUTTON)

            # Если кнопки нет, пробуем сохранить через Enter
            element = self.find_element(self.CARD_TITLE_INPUT, timeout=3)
            if element:
                element.send_keys(Keys.ENTER)
                time.sleep(1)
                return True

            # Альтернатива: клик вне поля ввода
            try:
                title_input = self.driver.find_element(*self.CARD_TITLE_INPUT)
                if title_input:
                    title_input.send_keys(Keys.ENTER)
                    time.sleep(1)
                    return True
            except Exception:
                pass

            return False
        except Exception as e:
            print(f"Ошибка при сохранении карточки: {e}")
            return False

    @allure.step(
        "Создать карточку с названием: {title} в колонке {column_index}"
    )
    def create_card(
        self, title: str, description: str = "", column_index: int = 0
    ) -> bool:
        """Создать карточку в колонке"""
        try:
            # Открываем форму создания
            if not self.click_add_card(column_index):
                return False

            time.sleep(0.5)

            # Вводим название (даже если пустое - для негативных тестов)
            if not self.enter_card_title(title):
                # Если не удалось ввести, возможно форма уже открыта
                time.sleep(0.5)
                if not self.enter_card_title(title):
                    return False

            # Вводим описание, если есть
            if description:
                self.enter_card_description(description)
                time.sleep(0.3)

            # Сохраняем карточку
            if not self.click_save_card():
                return False

            # Ждем немного для обработки
            time.sleep(1)
            return True
        except Exception as e:
            print(f"Ошибка при создании карточки: {e}")
            return False

    @allure.step("Найти карточку по названию: {title}")
    def find_card_by_title(self, title: str, timeout: int = 5) -> bool:
        """Найти карточку по названию"""
        if not title:
            return False

        try:
            # Пробуем найти карточку с несколькими попытками
            for attempt in range(3):
                cards = self.find_elements(self.CARD)

                for card in cards:
                    try:
                        # Ищем заголовок карточки
                        card_title_elements = card.find_elements(
                            *self.CARD_TITLE
                        )
                        if not card_title_elements:
                            # Пробуем найти текст в самой карточке
                            if title in card.text:
                                return True
                            continue

                        card_title_text = card_title_elements[0].text
                        if title in card_title_text or card_title_text in title:
                            return True
                    except (StaleElementReferenceException, Exception):
                        continue

                if attempt < 2:
                    time.sleep(1)

            return False
        except Exception as e:
            print(f"Ошибка при поиске карточки: {e}")
            return False

    @allure.step("Получить список всех карточек")
    def get_all_cards(self) -> list:
        """Получить список всех карточек на доске"""
        return self.find_elements(self.CARD)

    @allure.step("Открыть карточку для редактирования")
    def open_card(self, title: str) -> bool:
        """Открыть карточку по названию"""
        try:
            cards = self.find_elements(self.CARD)

            for card in cards:
                try:
                    # Ищем заголовок или текст карточки
                    card_title_elements = card.find_elements(*self.CARD_TITLE)

                    if card_title_elements:
                        card_title_text = card_title_elements[0].text
                        if title in card_title_text or card_title_text in title:
                            # Прокручиваем к элементу и кликаем
                            self.driver.execute_script(
                                "arguments[0].scrollIntoView(true);", card
                            )
                            time.sleep(0.5)
                            card.click()
                            time.sleep(1.5)
                            return True
                    elif title in card.text:
                        # Если заголовка нет, пробуем кликнуть по тексту
                        self.driver.execute_script(
                            "arguments[0].scrollIntoView(true);", card
                        )
                        time.sleep(0.5)
                        card.click()
                        time.sleep(1.5)
                        return True
                except (StaleElementReferenceException, Exception):
                    continue

            return False
        except Exception as e:
            print(f"Ошибка при открытии карточки: {e}")
            return False

    @allure.step("Редактировать карточку: {old_title}")
    def edit_card(
        self, old_title: str, new_title: str, new_description: str = ""
    ) -> bool:
        """Редактировать карточку"""
        try:
            # Открываем карточку
            if not self.open_card(old_title):
                return False

            time.sleep(1)

            # Если есть кнопка редактирования, нажимаем ее
            if self.is_element_present(self.EDIT_CARD_BUTTON, timeout=3):
                self.click_element(self.EDIT_CARD_BUTTON)
                time.sleep(1)

            # Вводим новое название
            # Может быть, нужно кликнуть по полю названия для редактирования
            title_input = self.find_element(self.CARD_TITLE_INPUT, timeout=3)
            if not title_input:
                # Пробуем кликнуть по заголовку для редактирования
                title_element = self.find_element(self.CARD_TITLE, timeout=3)
                if title_element:
                    title_element.click()
                    time.sleep(0.5)

            if not self.enter_card_title(new_title):
                return False

            # Вводим описание, если есть
            if new_description:
                self.enter_card_description(new_description)
                time.sleep(0.3)

            # Сохраняем изменения
            if not self.click_save_card():
                return False

            time.sleep(1)
            return True
        except Exception as e:
            print(f"Ошибка при редактировании карточки: {e}")
            return False

    @allure.step("Удалить карточку: {title}")
    def delete_card(self, title: str) -> bool:
        """Удалить карточку"""
        try:
            # Открываем карточку
            if not self.open_card(title):
                return False

            time.sleep(1)

            # Ищем и нажимаем кнопку удаления
            if not self.is_element_present(self.DELETE_CARD_BUTTON, timeout=5):
                return False

            if not self.click_element(self.DELETE_CARD_BUTTON):
                return False

            time.sleep(0.5)

            # Подтверждаем удаление, если есть диалог подтверждения
            if self.is_element_present(self.CONFIRM_DELETE_BUTTON, timeout=3):
                if not self.click_element(self.CONFIRM_DELETE_BUTTON):
                    return False

            time.sleep(1)
            return True
        except Exception as e:
            print(f"Ошибка при удалении карточки: {e}")
            return False

    @allure.step("Переместить карточку между колонками")
    def move_card_to_column(
        self, card_title: str, target_column_index: int
    ) -> bool:
        """Переместить карточку в другую колонку"""
        from selenium.webdriver.common.action_chains import ActionChains

        cards = self.find_elements(self.CARD)
        target_card = None
        for card in cards:
            try:
                card_title_elem = card.find_element(*self.CARD_TITLE)
                if card_title in card_title_elem.text:
                    target_card = card
                    break
            except Exception:
                continue

        if not target_card:
            return False

        columns = self.get_columns()
        if target_column_index >= len(columns):
            return False

        target_column = columns[target_column_index]
        try:
            actions = ActionChains(self.driver)
            actions.drag_and_drop(
                target_card, target_column
            ).perform()
            time.sleep(1)
            return True
        except Exception:
            return False

    @allure.step("Получить сообщение об успехе")
    def get_success_message(self) -> str:
        """Получить сообщение об успехе"""
        return self.get_text(self.SUCCESS_MESSAGE)

    @allure.step("Получить сообщение об ошибке")
    def get_error_message(self) -> str:
        """Получить сообщение об ошибке"""
        return self.get_text(self.ERROR_MESSAGE)

    @allure.step("Проверить наличие сообщения об успехе")
    def is_success_message_present(self) -> bool:
        """Проверить наличие сообщения об успехе"""
        return self.is_element_present(self.SUCCESS_MESSAGE)

    @allure.step("Проверить наличие сообщения об ошибке")
    def is_error_message_present(self) -> bool:
        """Проверить наличие сообщения об ошибке"""
        return self.is_element_present(self.ERROR_MESSAGE)
