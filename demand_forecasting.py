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

if __name__ == "__main__":
    print("Normal sales:", moving_average([10, 15, 12, 18, 15]))

    print("Insufficient data:", moving_average([10, 15]))

    print("Zero sales:", moving_average([0, 0, 0]))

    print("Different window:", moving_average([10, 20, 30, 40], 4))

    try:
        moving_average([10, -5, 20])
    except ValueError as error:
        print("Invalid data:", error)