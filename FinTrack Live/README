FinTrack Live это сайт сделанный командой AbuBank
в целя сдачи проекта в IT RUN
сайт был сделан в некоммерческих целях для подсчета бюджет, экономии трат и распорядка бюджета
так же на нем можно считать кредиты и ипотеки и получать курсы валют в реальном времени

структура сайта:

CSS:
    static
      |  |__
      |    |
      |    V
      |    bank.css | стиль и анимации
      |    bank.js  |
      V
      fonts
         |__
           |
           V
           Arial.ttf      | ХЗ
           Arial.Bold.ttf |
HTML's:

    login.html   | регистрация и создание профиля
    profile.html |
         |__
           |
           V
        main.html    |
        cabinet.html |
        about.html   | главное меню, о сайте и личный кабинет, история трат
        history.html |
        library.html |
            |____
                |
                V
                expanses_page.html     |
                credit.html            | подсчеты кредитов и ипотек, калькулятор бюджета
                ipoteca.html           |
                budget_calculator.html |

структура логики и бекэнда:
py.файлы:

main.py     # Главный файл
 |   |__
 |     |
 |     V
 |     AbuBank.db   # Главная база данных
 |               |__
 |                 |
 |                 V
 |              Логика базы данных:
 |              database.py |
 |                          |__
 |                            |
 |                            V
 |                          credit_database.py | под-базы данных (кредиты и профиля и логи)
 |                          log_database.py    |
 |
 V
вспомогательные файлы:
                  |__
                    |
                    V
                    credit_calculator.py | Логика счета кредитов и ипотек
                    pdf_reports.py       | Создание пдф

библиотеки и функции из них:

Инструменты:
from credit_calculator import total_credit
from pdf_reports import make_report
from datetime import datetime
from io import BytesIO
import requests
import uvicorn
import re

ФастАпи и его инструменты:
from fastapi import FastAPI,Request,Form,HTTPException
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

функции для базы данных:
from database import (create_db,
                      create_expense,
                      get_last_balance,
                      get_expenses,
                      update_balance
                      )

функции для кредитной базы данных:
from credit_database import (credit_create_db,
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
                             delete_ipoteca_by_id)

функции для работы с базой данных логинов и профилей:
from log_database import (log_create_table,
                          profile_table,
                          create_account,
                          authenticate_account,
                          add_profile,
                          get_profile,
                          about_me,
                          add_am,
                          update_am,
                          get_am)

для создания пдф:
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



from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle




