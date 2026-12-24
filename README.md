# FinTrack Live
 
**FinTrack Live** — сайт, сделанный командой **AbuBank** для сдачи проекта в **IT RUN**.
 
Сайт создан в некоммерческих целях: для подсчёта и распределения бюджета и экономии трат. Также на нём можно рассчитывать кредиты и ипотеку и получать курсы валют в реальном времени.
 
## Установка и запуск
 
```bash
pip install fastapi uvicorn jinja2 python-multipart requests reportlab
uvicorn main:app --reload
```
 
После запуска откройте http://127.0.0.1:8000
 
## Структура сайта
 
### Стили, скрипты и шрифты
 
```text
static/
├── bank.css              # стили и анимации
├── bank.js               # скрипты
└── fonts/
    ├── Arial.ttf         # шрифты (предположительно для PDF)
    └── Arial.Bold.ttf
```
 
### HTML-страницы
 
```text
login.html, profile.html          # регистрация и создание профиля
└── main.html                     # главное меню
    ├── cabinet.html              # личный кабинет
    ├── about.html                # о сайте
    ├── history.html              # история трат
    └── library.html              # переход к расчётам
        ├── expanses_page.html    # расходы
        ├── credit.html           # расчёт кредита
        ├── ipoteca.html          # расчёт ипотеки
        └── budget_calculator.html  # калькулятор бюджета
```
 
## Библиотеки и функции
 
### Инструменты
 
```python
from credit_calculator import total_credit
from pdf_reports import make_report
from datetime import datetime
from io import BytesIO
import requests
import uvicorn
import re
```
 
### FastAPI и его инструменты
 
```python
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
```
 
### База данных расходов
 
```python
from database import (
    create_db,
    create_expense,
    get_last_balance,
    get_expenses,
    update_balance,
)
```
 
### База данных кредитов и ипотек
 
```python
from credit_database import (
    credit_create_db,
    add_credit,
    get_credits,
    ipoteca_create_db,
    add_ipoteca,
    get_ipotecas,
    get_specific_credit,
    get_specific_ipotecas,
    complete_credit,
    complete_ipoteca,
    delete_credit_by_id,
    delete_ipoteca_by_id,
)
```
 
### База данных логинов и профилей
 
```python
from log_database import (
    log_create_table,
    profile_table,
    create_account,
    authenticate_account,
    add_profile,
    get_profile,
    about_me,
    add_am,
    update_am,
    get_am,
)
```
 
### Создание PDF
 
```python
from html import escape
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
```
 
