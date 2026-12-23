from credit_calculator import total_credit
from pdf_reports import make_report
from datetime import datetime
from io import BytesIO
import requests
import uvicorn
import random
import re
#Инструменты

#Фаст апи
from fastapi import (FastAPI,
                     Request,
                     Form,
                     HTTPException)

#Инструменты из фастапи
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

# функции для базы данных
from database import (create_db,
                      create_expense,
                      get_last_balance,
                      get_expenses,
                      update_balance,
                      migrate_legacy_expenses
                      )

# функции для кредитной базы данных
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
                             delete_ipoteca_by_id,
                             migrate_legacy_products)

# функции для работы с базой данных логинов и профилей
from log_database import (log_create_table,
                          profile_table,
                          create_account,
                          authenticate_account, get_account_id,
                          create_session_token, get_session_account_id,
                          get_legacy_owner_id, migrate_legacy_profiles,
                          add_profile,
                          get_profile,
                          about_me,
                          add_am,
                          update_am,
                          get_am)

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

#создание таблиц
create_db()
log_create_table()
credit_create_db()
ipoteca_create_db()
profile_table()
about_me()
_legacy_owner = get_legacy_owner_id()
migrate_legacy_profiles(_legacy_owner)
migrate_legacy_products(_legacy_owner)
migrate_legacy_expenses(_legacy_owner)

CURRENCIES = ["USD", "EUR", "RUB", "TJS", "UZS", "KZT", "KGS", "CNY", "GBP", "TRY", "AED", "JPY"]

def get_random_currency_rates(base_currency: str):
    candidates = [currency for currency in CURRENCIES if currency != base_currency]
    selected = random.sample(candidates, min(3, len(candidates)))
    try:
        response = requests.get(f"https://open.er-api.com/v6/latest/{base_currency}", timeout=5)
        response.raise_for_status()
        rates = response.json().get("rates", {})
        return [{"currency": currency, "rate": rates[currency]} for currency in selected if currency in rates]
    except (requests.RequestException, ValueError, KeyError):
        return []

@app.get('/login')
def login_page(request: Request):

    if get_session_account_id(request.cookies.get("log_in")) is not None:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(request=request, name="login.html")

@app.post('/login')
def login(request: Request, login_name: str = Form(...), password: str = Form(...), action: str = Form("login")):

    login_name = login_name.strip()

    if not login_name or not password:
        error = "Заполни логин и пароль."
    elif action == "register":
        if not re.fullmatch(r"[A-Za-zА-Яа-яЁё0-9_.-]{3,24}", login_name):
            error = "Логин: от 3 до 24 символов, только буквы, цифры, точка, дефис и подчёркивание."
        elif len(password) < 12:
            error = "Для нового аккаунта пароль должен содержать не менее 12 символов."
        elif len(password) > 128:
            error = "Пароль слишком длинный: максимум 128 символов."
        else:
            error = None if create_account(login_name, password) else "Такой логин уже зарегистрирован. Войди в аккаунт."
    elif action == "login":
        error = None if authenticate_account(login_name, password) else "Логин или пароль не подошёл."
    else:
        error = "Неизвестное действие."
    if error:
        return templates.TemplateResponse(request=request, name="login.html", context={"error": error}, status_code=400)

    account_id = get_account_id(login_name)
    destination = "/profile" if action == "register" else ("/" if get_profile(account_id) else "/profile")
    response = RedirectResponse(url=destination, status_code=303)
    response.set_cookie(key="log_in", value=create_session_token(account_id), httponly=True, samesite="lax", max_age=2592000)
    return response

@app.get('/profile')
def profile_page(request: Request):
    """GET для открытия страницы профиля без логина не пройти"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login",status_code=303)
    return templates.TemplateResponse(request=request,name="profile.html")

@app.post('/profile')
def profile(request: Request,
            name: str = Form(...),
            surname: str = Form(...),
            age: int = Form(...),
            balance: int = Form(...),
            currency: str = Form(...)):
    """POST для получения данных с профиля и отправки их в базу банных"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)
    add_profile(account_id, name, surname, age, balance, currency)

    data = datetime.now().isoformat()
    create_expense(data, balance, currency, None, None, None, None, account_id)

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="profile_success", value="yes", httponly=True,
                     samesite="lax")
    return response

@app.get("/")
def main_page(request: Request):
    """GET для открытия главной старницы"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last = get_last_balance(account_id)
    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    random_rates = get_random_currency_rates(last["currency"])

    specific = get_specific_credit(account_id)
    specific_ipo = get_specific_ipotecas(account_id)

    return templates.TemplateResponse(
        request=request,
        name="main.html",
        context={
            "balance": last["balance"],
            "currency": last["currency"],
            "specific": specific,
            "specific_ipo": specific_ipo,
            "random_rates": random_rates,
        },
    )

@app.post("/")
def main(request: Request, curr: str = Form(...)):
    """POST для получения данных о валютах и дальнейшей конвертации в другие валюты"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last = get_last_balance(account_id)
    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    resp = requests.get(f"https://open.er-api.com/v6/latest/{last['currency']}", timeout=5)
    rate = resp.json()["rates"][curr]
    converted = round(last["balance"] * rate, 2)

    return templates.TemplateResponse(
        request=request, name="main.html",
        context={"balance": last["balance"],
                 "currency": last["currency"],
                 "converted": converted,
                 "curr": curr,
                 "random_rates": get_random_currency_rates(last["currency"]),
                 "specific": get_specific_credit(account_id),
                 "specific_ipo": get_specific_ipotecas(account_id),
                 },
    )

@app.post("/track_cur")
def track_cur(request: Request, look_cur: str = Form(...)):
    """POST для получения курса отслеживаемой валюты"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    response=RedirectResponse(url="/profile", status_code=303)
    response.set_cookie(key="track_cur", value="yes", httponly=True,samesite="lax")

    last = get_last_balance(account_id)
    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    response = requests.get(
        f"https://open.er-api.com/v6/latest/{look_cur}",
        timeout=5,
    )
    data = response.json()

    return templates.TemplateResponse(
        request=request,
        name="main.html",
        context={
            "balance": last["balance"],
            "currency": last["currency"],
            "look_cur": look_cur,
            "look_reps": data["rates"],
            "random_rates": get_random_currency_rates(last["currency"]),
            "specific": get_specific_credit(account_id),
            "specific_ipo": get_specific_ipotecas(account_id),
        },
    )

@app.get('/option_page')
def option_page(request: Request):
    """GET для открытия старницы с функциями"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last = get_last_balance(account_id)

    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    return templates.TemplateResponse(
        request=request, name="expaneses_page.html",
        context={"balance": last["balance"],
                 "currency": last["currency"]},
    )

@app.post('/option_page')
def option(request: Request):
    """POST для отображения баланса в меню функций"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last = get_last_balance(account_id)
    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    return templates.TemplateResponse(request=request, name="expaneses_page.html"
                                      ,context={"balance": last["balance"],
                                                "currency": last["currency"]
                                                }
                                      )

@app.get("/credit_page")
def credit_page(request: Request):
    """GET для открытия кредитной страницы"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(request=request, name="credit.html",context={"balance": get_last_balance(account_id)})

@app.post('/credit_page')
def credit(request: Request,
           name_of_credit:str = Form(...),
           num_of_credit:int = Form(...),
           time_of_credit:int = Form(...),
           procent_of_credit:int = Form(...),
           type_of_credit:str = Form(...),
           special:str = Form(...)
           ):
    """POST для отправки данных о кредите в базу данных"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)
    last = get_last_balance(account_id)
    if last is None:
        return RedirectResponse(url="/profile", status_code=303)

    add_credit(account_id, name_of_credit, #<-- Функция для добавления кредита
               num_of_credit,
               procent_of_credit,
               time_of_credit,
               type_of_credit,
               special)

    creditss = get_credits(account_id) #<-- Функция для получения информации о кредитах
    months = time_of_credit

    tot_credit = total_credit( #<-- Функция для подсчета кредита
        num_of_credit,
        months,
        procent_of_credit,
        type_of_credit,
    )

    total_paid = sum(tot_credit)
    losted_money=total_paid-num_of_credit

    return templates.TemplateResponse(
        request=request,
        name="credit.html",
        context={
            "losted_money": losted_money,
            "balance": last,
            "tot_credit": tot_credit,
            "creditss": creditss,
            "type_of_credit": type_of_credit,
            "monthly_payment": tot_credit[0],
            "total_paid": total_paid,
        },
    )

@app.get("/ipoteca_page")
def ipoteca_page(request: Request):
    """GET для открытия страницы для ипотек"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="ipoteca.html",
        context={"result": False},
    )

@app.post("/ipoteca_page")
def ipoteca(
    request: Request,
    name_of_ipoteca: str = Form(...),
    sum_of_house: int = Form(...),
    first_sum: int = Form(...),
    type_of_ipoteca: str = Form(...),
    interest_rate: float = Form(...),
    commission: int = Form(0),
    time_of_ipoteca: int = Form(...),
        special:str = Form(...)
):
    """POST для создания и отправки ипотек в базу данных"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    if (
        sum_of_house <= 0
        or first_sum < 0
        or first_sum >= sum_of_house
        or interest_rate < 0
        or commission < 0
        or time_of_ipoteca <= 0
        or type_of_ipoteca not in {"annuity", "dif"}
    ):
        raise HTTPException(status_code=400, detail="Проверьте введённые данные")

    add_ipoteca( # <-- Функция для добавления ипотек в базу данных
        account_id,
        name_of_ipoteca,
        sum_of_house,
        first_sum,
        type_of_ipoteca,
        interest_rate,
        commission,
        time_of_ipoteca,
        special
    )

    inf_of_ipotecas = get_ipotecas(account_id) #<-- Функция для получения ипотек
    loan_sum = sum_of_house - first_sum
    months = time_of_ipoteca * 12
    monthly_rate = interest_rate / 100 / 12

    if type_of_ipoteca == "annuity":
        if monthly_rate == 0:
            monthly_payment = loan_sum / months
        else:
            monthly_payment = (
                    loan_sum
                    * monthly_rate
                    * (1 + monthly_rate) ** months
                    / ((1 + monthly_rate) ** months - 1)
            )

        total_payments = monthly_payment * months
        first_payment = monthly_payment
        last_payment = monthly_payment

    else:  # дифференцированный платёж
        principal_per_month = loan_sum / months
        payments = []

        for month in range(months):
            remaining_debt = loan_sum - principal_per_month * month
            payment = principal_per_month + remaining_debt * monthly_rate
            payments.append(payment)

        total_payments = sum(payments)
        first_payment = payments[0]
        last_payment = payments[-1]
        monthly_payment = None

    total_interest = total_payments - loan_sum
    total_with_commission = total_payments + commission
    full_cost = total_with_commission + first_sum

    return templates.TemplateResponse(
        request=request,
        name="ipoteca.html",
        context={
            "result": True,
            "name_of_ipoteca": name_of_ipoteca,
            "sum_of_house": sum_of_house,
            "first_sum": first_sum,
            "loan_sum": loan_sum,
            "type_of_ipoteca": type_of_ipoteca,
            "interest_rate": interest_rate,
            "time_of_ipoteca": time_of_ipoteca,
            "commission": commission,
            "monthly_payment": monthly_payment,
            "first_payment": first_payment,
            "last_payment": last_payment,
            "total_payments": total_payments,
            "total_interest": total_interest,
            "total_with_commission": total_with_commission,
            "full_cost": full_cost,
        },
    )

@app.get("/library")
def library(request: Request):
    """Показывает активные или завершённые кредиты и ипотеки."""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    tab = request.query_params.get("tab", "active")

    if tab not in {"active", "completed"}:
        tab = "active"

    return templates.TemplateResponse(
        request=request,
        name="library.html",
        context={
            "tab": tab,
            "credits": get_credits(account_id, tab),
            "ipotecas": get_ipotecas(account_id, tab),
        },
    )


@app.post("/library/credit/{credit_id}/complete")
def finish_credit(request: Request, credit_id: int):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    complete_credit(account_id, credit_id)

    return RedirectResponse(url="/library?tab=completed", status_code=303)


@app.post("/library/ipoteca/{ipoteca_id}/complete")
def finish_ipoteca(request: Request, ipoteca_id: int):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    complete_ipoteca(account_id, ipoteca_id)

    return RedirectResponse(url="/library?tab=completed", status_code=303)


@app.post("/library/credit/{credit_id}/delete")
def remove_credit(request: Request, credit_id: int):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    delete_credit_by_id(account_id, credit_id)

    tab = request.query_params.get("tab", "active")

    if tab not in {"active", "completed"}:
        tab = "active"

    return RedirectResponse(url=f"/library?tab={tab}", status_code=303)


@app.post("/library/ipoteca/{ipoteca_id}/delete")
def remove_ipoteca(request: Request, ipoteca_id: int):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    delete_ipoteca_by_id(account_id, ipoteca_id)

    tab = request.query_params.get("tab", "active")
    if tab not in {"active", "completed"}:
        tab = "active"

    return RedirectResponse(url=f"/library?tab={tab}", status_code=303)

@app.get("/cabinet")
def cabinet_page(request: Request):
    """GET личный кабинет где будут показыватся имя фамилия баланс и возраст"""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    identefy_profile = get_profile(account_id)

    if identefy_profile is None:
        return RedirectResponse(url="/profile", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="cabinet.html",
        context={
            "name": identefy_profile["name"],
            "surname": identefy_profile["surname"],
            "age": identefy_profile["age"],
            "balance": identefy_profile["balance"],
            "currency": identefy_profile["currency"],
            "about_me": (get_am(account_id)["about_me"] if get_am(account_id) else ""),
        },
    )

@app.post("/cabinet")
def cabinet(request: Request, about_mee: str = Form(...)):
    """Сохраняет и обновляет справку о себе."""

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    current_about = get_am(account_id)

    if current_about:
        update_am(account_id, about_mee)
    else:
        add_am(account_id, about_mee)

    return RedirectResponse(url="/cabinet", status_code=303)

@app.get("/budget_calculator")
def budget_calculator(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last=get_last_balance(account_id)

    return templates.TemplateResponse(
        request=request,
        name="budget_calculator.html",
        context={"balance": last["balance"],
                 "currency": last["currency"]
                 }
    )

@app.post("/budget_calculator")
def budget_calculator(request: Request,
                      name_of_expanes: str =Form(...),
                      sum_of_expanes: int =Form(...)
                      ):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    last = get_last_balance(account_id)

    new_balance = last["balance"] - sum_of_expanes
    data_of_expenses=datetime.now().isoformat()

    balance = last["balance"]
    currency = last["currency"]

    create_expense(data_of_expenses,
                   balance,
                   currency,
                   name_of_expanes,
                   sum_of_expanes,
                   data_of_expenses,
                   new_balance,
                   account_id)

    update_balance(new_balance, account_id)

    return templates.TemplateResponse(
        request=request,
        name="budget_calculator.html",
        context={
            "name_of_expanes": name_of_expanes,
            "sum_of_expanes": sum_of_expanes,
            "balance": new_balance,
            "currency": last["currency"],
        },
    )

@app.get("/history")
def history(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    rows = [row for row in get_expenses(account_id) if row["name_of_expense"] is not None]

    return templates.TemplateResponse(
        request=request,
        name="history.html",
        context={"rows": rows},
    )

@app.get("/reports/expenses.pdf")
def export_expenses_pdf(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    expenses = [row for row in get_expenses(account_id) if row["name_of_expense"] is not None]
    rows = [[
        str(row["data_of_expenses"] or "-").replace("T", " ")[:19],
        row["name_of_expense"],
        row["expenses"],
        row["currency"],
        row["balance"],
        row["new_balance"],
    ] for row in expenses]
    pdf = make_report("История расходов",
                      ["Дата"
                          , "Расход",
                       "Сумма",
                       "Валюта",
                       "До",
                       "После"]
                      , rows)
    return StreamingResponse(BytesIO(pdf), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=fintrack-expenses.pdf"})


@app.get("/reports/credits.pdf")
def export_credits_pdf(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    credits = get_credits(account_id, "active") + get_credits(account_id, "completed")

    rows = [[row["name"], row["number"],
             f'{row["procent"]}%',
             f'{row["time"]} мес.',
             row["type_of_credit"],
             "Завершён"
             if row["status"] == "completed" else "Активен"] for row in credits]

    pdf = make_report("Отчёт по кредитам",
                      ["Кредит",
                       "Сумма",
                       "Ставка",
                       "Срок",
                       "Платёж",
                       "Статус"],
                      rows)

    return StreamingResponse(BytesIO(pdf), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=fintrack-credits.pdf"})


@app.get("/reports/ipotecas.pdf")
def export_ipotecas_pdf(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)

    mortgages = get_ipotecas(account_id, "active") + get_ipotecas(account_id, "completed")

    rows = [[row["name_of_ipoteca"],
             row["sum_of_house"],
             row["first_sum"],
             f'{row["interest_rate"]}%',
             f'{row["time_of_ipoteca"]} лет',
             row["commission"],
             "Завершена" if row["status"] == "completed" else "Активна"] for row in mortgages]

    pdf = make_report("Отчёт по ипотекам",
                      ["Ипотека",
                       "Цена жилья",
                       "Первый взнос",
                       "Ставка", "Срок",
                       "Комиссия",
                       "Статус"],
                      rows)

    return StreamingResponse(BytesIO(pdf), media_type="application/pdf",
                             headers={"Content-Disposition": "attachment; filename=fintrack-ipotecas.pdf"})


@app.get("/about")
def about(request: Request):

    account_id = get_session_account_id(request.cookies.get("log_in"))
    if account_id is None:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="about.html"
    )

@app.get("/logout")
def logout():

    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("log_in")
    response.delete_cookie("profile_success")

    return response

if __name__ == '__main__':
    uvicorn.run(app, host="127.0.0.1", port=8000)