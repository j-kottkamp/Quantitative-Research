import datetime
import numpy as np

def calc_time_delta(strike):
    '''
    Number of trading days (Mon-Fri) from today until the given date (dd.mm.yyyy).
    Callers divide by 252 to get years, so this must count trading days, not calendar days.
    '''
    now = datetime.date.today()
    strikeDate = datetime.datetime.strptime(strike, "%d.%m.%Y").date()

    return int(np.busday_count(now, strikeDate))
