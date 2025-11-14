#!/usr/bin/env python3
"""
Скрипт для получения API токена YouGile через аутентификацию
Согласно документации API: POST /api-v2/auth/keys
"""
import requests
import json
import sys
from config.settings import settings


def get_yougile_token(
    email: str, password: str, company_id: str = None
) -> str:
    """
    Получить API токен YouGile через email и password

    Args:
        email: Email пользователя
        password: Пароль пользователя
        company_id: ID компании (опционально)

    Returns:
        API токен
    """
    api_url = settings.API_AUTH_URL

    auth_data = {
        "login": email,
        "password": password
    }

    if company_id:
        auth_data["companyId"] = company_id

    print(f"Попытка аутентификации для: {email}")
    print(f"URL: {api_url}")

    try:
        response = requests.post(
            api_url,
            json=auth_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )

        print(f"Статус ответа: {response.status_code}")

        if response.status_code == 201:
            data = response.json()
            token = data.get("key")

            if token:
                print("Токен успешно получен!")
                print(f"Токен: {token}")
                print("\n" + "="*60)
                print("Для использования токена выполните:")
                print(f'export YOUGILE_TOKEN="{token}"')
                print("\nИли добавьте в файл .env:")
                print(f"YOUGILE_TOKEN={token}")
                print("="*60)
                return token
            else:
                print("Токен не найден в ответе")
                print(
                    f"Ответ: {json.dumps(data, indent=2, ensure_ascii=False)}"
                )
                return None
        else:
            print(f"Ошибка аутентификации: {response.status_code}")
            try:
                error_data = response.json()
                print(
                    f"Детали ошибки: "
                    f"{json.dumps(error_data, indent=2, ensure_ascii=False)}"
                )
            except Exception:
                print(f"Текст ответа: {response.text}")
            return None

    except requests.exceptions.RequestException as e:
        print(f"Ошибка сети: {e}")
        return None
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
        return None


def main():
    """Основная функция"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Получение API токена YouGile через аутентификацию'
    )
    parser.add_argument(
        '--email', '-e', required=True, help='Email пользователя'
    )
    parser.add_argument(
        '--password', '-p', required=True, help='Пароль пользователя'
    )
    parser.add_argument(
        '--company-id', '-c', help='ID компании (опционально)'
    )
    parser.add_argument(
        '--save', '-s', action='store_true',
        help='Сохранить токен в .env файл'
    )

    args = parser.parse_args()

    print("="*60)
    print("Получение API токена YouGile")
    print("="*60)
    print()

    email = args.email
    password = args.password
    company_id = args.company_id

    token = get_yougile_token(
        email, password, company_id if company_id else None
    )

    if token:
        if args.save:
            try:
                with open('.env', 'a') as f:
                    f.write(f"\n# YouGile API токен (получен {email})\n")
                    f.write(f"YOUGILE_TOKEN={token}\n")
                    f.write(f"TEST_EMAIL={email}\n")
                    f.write(f"TEST_PASSWORD={password}\n")
                    if company_id:
                        f.write(f"COMPANY_ID={company_id}\n")
                print("\nТокен сохранен в .env файл")
                print("Важно: Не коммитьте .env файл в git!")
            except Exception as e:
                print(f"\nОшибка при сохранении в .env: {e}")

        sys.exit(0)
    else:
        print("\nНе удалось получить токен")
        sys.exit(1)


if __name__ == "__main__":
    main()
