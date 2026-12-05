def moving_average(sales_history, window=3):
    if type(window) is not int or window <= 0:
        raise ValueError("Window must be a positive integer.")

    for quantity in sales_history:
        if type(quantity) is not int or quantity < 0:
            raise ValueError("Invalid sales quantity.")

    if len(sales_history) < window:
        return None

    recent_sales = sales_history[-window:]
    forecast = sum(recent_sales) / window

    return round(forecast, 2)
