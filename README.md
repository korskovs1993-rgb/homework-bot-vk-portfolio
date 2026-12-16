# VK-бот Практикума

Бот опрашивает API Яндекс Практикума, отслеживает статус проверки домашней работы и отправляет уведомления во ВКонтакте.

## Локальный запуск

Команды для Windows и Git Bash.

```bash
git clone https://github.com/korskovs1993-rgb/homework-bot-vk-portfolio.git
cd homework-bot-vk-portfolio
python -m venv venv
source venv/Scripts/activate
python -m pip install -r requirements.txt
```

В локальном файле `.env` укажи `PRACTICUM_TOKEN` (токен Практикума), `VK_TOKEN` (токен ВКонтакте) и `VK_USER_ID` (ID получателя). Храни файл вне коммитов.

```bash
python homework.py
```

## Тесты

Тесты подменяют сетевые вызовы. Для тестового запуска можно задать временные значения вместо настоящих токенов.

```bash
PRACTICUM_TOKEN=test VK_TOKEN=test VK_USER_ID=0 python -m pytest
```
