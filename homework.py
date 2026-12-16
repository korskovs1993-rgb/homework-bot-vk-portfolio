
import logging
import os
import sys
import time
from http import HTTPStatus

import requests
import vk_api
from dotenv import load_dotenv
from vk_api.utils import get_random_id


load_dotenv()

PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
VK_TOKEN = os.getenv('VK_TOKEN')
VK_USER_ID = os.getenv('VK_USER_ID')

RETRY_PERIOD = 600
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}

HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.'
}


def check_tokens():
    """Проверить наличие обязательных переменных окружения."""
    tokens = {
        'PRACTICUM_TOKEN': PRACTICUM_TOKEN,
        'VK_TOKEN': VK_TOKEN,
        'VK_USER_ID': VK_USER_ID
    }

    missing_tokens = [
        name for name, value in tokens.items() if not value
    ]

    if missing_tokens:
        logging.critical(
            'Отсутствуют обязательные переменные окружения: %s',
            ', '.join(missing_tokens)
        )

    return not missing_tokens


def send_message(vk, message):
    """Отправить сообщение пользователю ВКонтакте."""
    try:
        vk.messages.send(
            user_id=int(VK_USER_ID),
            message=message,
            random_id=get_random_id()
        )
    except Exception as error:
        logging.error(
            'Не удалось отправить сообщение в VK: %s',
            error
        )
        return False

    logging.debug('Сообщение успешно отправлено в VK')
    return True


def get_api_answer(timestamp):
    """Получить ответ API Практикум Домашка."""
    params = {'from_date': timestamp}

    logging.debug(
        'Отправляем запрос к API: %s, параметры: %s',
        ENDPOINT,
        params
    )

    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params=params,
            timeout=10
        )
    except requests.RequestException as error:
        raise ConnectionError(
            f'Ошибка при запросе к API: {error}'
        ) from error

    if response.status_code != HTTPStatus.OK:
        raise ValueError(
            f'Эндпоинт {ENDPOINT} недоступен. '
            f'Код ответа API: {response.status_code}'
        )

    result = response.json()

    logging.debug(
        'Успешно получен ответ от API: %s',
        ENDPOINT
    )

    return result


def check_response(response):
    """Проверить структуру ответа API."""
    logging.debug('Начата проверка ответа API')

    if not isinstance(response, dict):
        raise TypeError(
            'Ответ API должен быть словарём, '
            f'получен тип: {type(response).__name__}'
        )

    if 'homeworks' not in response:
        raise KeyError('В ответе отсутствует ключ homeworks')

    homeworks = response['homeworks']

    if not isinstance(homeworks, list):
        raise TypeError(
            'Значение homeworks должно быть списком, '
            f'получен тип: {type(homeworks).__name__}'
        )

    logging.debug('Проверка ответа API завершена успешно')
    return homeworks


def parse_status(homework):
    """Получить статус домашней работы и подготовить сообщение."""
    logging.debug('Начата проверка статуса домашней работы')

    if 'homework_name' not in homework:
        raise KeyError('Отсутствует ключ homework_name')

    if 'status' not in homework:
        raise KeyError('Отсутствует ключ status')

    homework_name = homework['homework_name']
    status = homework['status']

    if status not in HOMEWORK_VERDICTS:
        raise ValueError(
            f'Неизвестный статус домашней работы: {status}'
        )

    verdict = HOMEWORK_VERDICTS[status]

    logging.debug(
        'Успешно обработан статус %s домашней работы "%s"',
        status,
        homework_name
    )

    return (
        f'Изменился статус проверки работы '
        f'"{homework_name}". {verdict}'
    )


def main():
    """Основная логика работы бота."""
    if not check_tokens():
        return

    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()

    timestamp = int(time.time())
    last_message = None

    while True:
        try:
            response = get_api_answer(timestamp)
            homeworks = check_response(response)

            if not homeworks:
                logging.debug('В ответе API нет новых статусов')
            else:
                message = parse_status(homeworks[0])

                if send_message(vk, message):
                    last_message = message
                else:
                    continue

            timestamp = response.get(
                'current_date', int(time.time())
            )

        except Exception as error:
            error_message = f'Сбой в работе программы: {error}'
            logging.error('%s', error_message)

            if error_message != last_message:
                if send_message(vk, error_message):
                    last_message = error_message

        finally:
            time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.DEBUG,
        format=(
            '%(asctime)s [%(levelname)s] '
            '%(funcName)s:%(lineno)d - %(message)s'
        ),
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

    main()
