def total_credit(s, n, p, type_of_credit):
    if s <= 0 or n <= 0 or p < 0:
        raise ValueError("Сумма и срок должны быть больше 0, ставка не может быть отрицательной")

    i = p / 100 / 12
    payments = []

    if type_of_credit == "annuity":
        if i == 0:
            payment = s / n
        else:
            payment = s * (i * (1 + i) ** n) / ((1 + i) ** n - 1)

        payments = [payment] * n

    elif type_of_credit == "dif":
        debt_part = s / n

        for month in range(n):
            remaining_debt = s - debt_part * month
            interest = remaining_debt * i
            payments.append(debt_part + interest)

    return payments


def total_ipoteca(s, n, p, type_of_credit):
    if s <= 0 or n <= 0 or p < 0:
        raise ValueError(
            "Сумма и срок должны быть больше 0, "
            "ставка не может быть отрицательной"
        )

    i = p / 100 / 12  # месячная ставка в долях
    payments = []

    if type_of_credit == "annuity":
        if i == 0:
            payment = s / n
        else:
            payment = s * (i * (1 + i) ** n) / ((1 + i) ** n - 1)

        payments = [payment] * n

    elif type_of_credit == "dif":
        d = s / n  # погашение основного долга за месяц

        for k in range(1, n + 1):
            remaining_debt = s - d * (k - 1)
            interest = remaining_debt * i
            payments.append(d + interest)

    return payments